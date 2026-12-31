#!/usr/bin/env python3
"""Machine-enforced PR required-check reconciliation & merge-readiness stop-line (UGT-TRV-037 / REQ-061).

Prevents merging PRs from a stale snapshot or when GitHub Actions workflow runs enter
`action_required` with zero jobs (leaving required status checks absent or pending).
Zero external dependencies beyond Python stdlib and `gh` when running live.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

DEFAULT_REQUIRED_CHECK = "Schema, Transcripts, ADRs, Ledger, World Graph & Explainer"
NON_TERMINAL_STATUSES = {"QUEUED", "IN_PROGRESS", "WAITING", "REQUESTED", "PENDING"}
PENDING_RUN_STATUSES = {"queued", "in_progress", "waiting", "requested", "pending"}
ACTION_REQUIRED_CONCLUSIONS = {"action_required"}
ACTION_REQUIRED_STATUSES = {"action_required", "waiting"}
PASSING_CONCLUSIONS = {"SUCCESS"}
PASSING_CONTEXT_STATES = {"SUCCESS"}

CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


def _default_runner(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def _normalize_rollup_entry(entry: dict[str, Any]) -> dict[str, str]:
    """Normalize both GitHub CheckRun and StatusContext rollup objects."""
    if "name" in entry:
        return {
            "kind": "check_run",
            "name": str(entry.get("name") or ""),
            "status": str(entry.get("status") or "").upper(),
            "conclusion": str(entry.get("conclusion") or "").upper(),
        }
    state = str(entry.get("state") or "").upper()
    return {
        "kind": "status_context",
        "name": str(entry.get("context") or ""),
        "status": "PENDING" if state in {"PENDING", "EXPECTED"} else "COMPLETED",
        "conclusion": state,
    }


def _find_action_required_runs(runs: list[dict[str, Any]], head_sha: str) -> list[dict[str, Any]]:
    """Return `action_required` runs at `head_sha` not superseded by a newer successful run of the same workflow."""
    at_head = [r for r in runs if str(r.get("headSha") or "") == head_sha]

    latest_success_id_by_wf: dict[str, int] = {}
    for run in at_head:
        wf = str(run.get("workflowName") or run.get("name") or "")
        status = str(run.get("status") or "").lower()
        conclusion = str(run.get("conclusion") or "").lower()
        run_id = int(run.get("databaseId") or 0)
        if status == "completed" and conclusion == "success":
            if run_id > latest_success_id_by_wf.get(wf, -1):
                latest_success_id_by_wf[wf] = run_id

    stuck: list[dict[str, Any]] = []
    for run in at_head:
        wf = str(run.get("workflowName") or run.get("name") or "")
        status = str(run.get("status") or "").lower()
        conclusion = str(run.get("conclusion") or "").lower()
        run_id = int(run.get("databaseId") or 0)
        is_action_req = conclusion in ACTION_REQUIRED_CONCLUSIONS or status in ACTION_REQUIRED_STATUSES
        if is_action_req and latest_success_id_by_wf.get(wf, -1) <= run_id:
            stuck.append(run)

    return sorted(stuck, key=lambda r: int(r.get("databaseId") or 0))


def evaluate_pr_readiness(
    pr: dict[str, Any],
    runs: list[dict[str, Any]],
    *,
    required_checks: list[str] | None = None,
    expected_head_sha: str | None = None,
) -> dict[str, Any]:
    """Deterministically evaluate whether a PR satisfies the UGT-TRV-037 merge stop-line."""
    checks_to_require = list(required_checks) if required_checks else [DEFAULT_REQUIRED_CHECK]
    pr_number = pr.get("number")
    pr_state = str(pr.get("state") or "").upper()
    head_sha = str(pr.get("headRefOid") or "")
    merge_state = str(pr.get("mergeStateStatus") or "").upper()
    rollup = [_normalize_rollup_entry(item) for item in (pr.get("statusCheckRollup") or [])]

    base: dict[str, Any] = {
        "pr_number": pr_number,
        "head_sha": head_sha,
        "expected_head_sha": expected_head_sha,
        "state": pr_state,
        "merge_state_status": merge_state,
        "required_checks": checks_to_require,
        "rerun_run_ids": [],
        "missing_checks": [],
        "pending_checks": [],
        "failed_checks": [],
        "reasons": [],
    }

    if pr_state != "OPEN":
        base["verdict"] = "STOP_NOT_OPEN"
        base["exit_code"] = 1
        base["reasons"].append(f"PR #{pr_number} state is {pr_state!r}, expected 'OPEN'.")
        return base

    if not head_sha:
        base["verdict"] = "STOP_STALE_HEAD"
        base["exit_code"] = 1
        base["reasons"].append("PR is missing headRefOid.")
        return base

    if expected_head_sha and head_sha != expected_head_sha:
        base["verdict"] = "STOP_STALE_HEAD"
        base["exit_code"] = 1
        base["reasons"].append(
            f"PR headRefOid {head_sha} does not match expected head SHA {expected_head_sha}."
        )
        return base

    stuck_runs = _find_action_required_runs(runs, head_sha)
    if stuck_runs:
        ids = [int(r.get("databaseId") or 0) for r in stuck_runs]
        base["rerun_run_ids"] = ids
        base["verdict"] = "RERUN_REQUIRED"
        base["exit_code"] = 2
        for r in stuck_runs:
            wf = r.get("workflowName") or r.get("name") or "unknown"
            base["reasons"].append(
                f"Workflow run {r.get('databaseId')} ({wf}) at {head_sha[:12]} requires action/rerun."
            )
        return base

    # Check if any workflow run at head SHA is still pending/in_progress
    pending_runs = [
        r
        for r in runs
        if str(r.get("headSha") or "") == head_sha
        and str(r.get("status") or "").lower() in PENDING_RUN_STATUSES
    ]

    latest_by_name: dict[str, dict[str, str]] = {}
    for entry in rollup:
        # Later entries supersede earlier entries of the same name if duplicates exist
        latest_by_name[entry["name"]] = entry

    missing: list[str] = []
    pending: list[str] = []
    failed: list[str] = []
    for req in checks_to_require:
        matched = latest_by_name.get(req)
        if matched is None:
            missing.append(req)
        elif matched["status"] in NON_TERMINAL_STATUSES:
            pending.append(req)
        elif matched["kind"] == "check_run" and matched["conclusion"] not in PASSING_CONCLUSIONS:
            failed.append(f"{req} ({matched['conclusion'] or matched['status']})")
        elif matched["kind"] == "status_context" and matched["conclusion"] not in PASSING_CONTEXT_STATES:
            failed.append(f"{req} ({matched['conclusion']})")

    base["missing_checks"] = missing
    base["pending_checks"] = pending
    base["failed_checks"] = failed

    if failed:
        base["verdict"] = "STOP_CHECK_NOT_GREEN"
        base["exit_code"] = 1
        base["reasons"].append(f"Required check(s) failed or non-success: {', '.join(failed)}.")
        return base

    if pending or (missing and pending_runs):
        base["verdict"] = "WAIT_CHECK_PENDING"
        base["exit_code"] = 2
        if pending:
            base["reasons"].append(f"Required check(s) still pending: {', '.join(pending)}.")
        if missing and pending_runs:
            run_ids = ", ".join(str(r.get("databaseId")) for r in pending_runs)
            base["reasons"].append(
                f"Required check(s) not yet reported ({', '.join(missing)}) while run(s) [{run_ids}] are running."
            )
        return base

    if missing:
        base["verdict"] = "STOP_CHECK_NOT_GREEN"
        base["exit_code"] = 1
        base["reasons"].append(f"Required check(s) missing from rollup at {head_sha[:12]}: {', '.join(missing)}.")
        return base

    if merge_state != "CLEAN":
        base["verdict"] = "STOP_NOT_CLEAN"
        base["exit_code"] = 1
        base["reasons"].append(f"PR mergeStateStatus is {merge_state!r}, expected 'CLEAN'.")
        return base

    base["verdict"] = "READY_TO_MERGE"
    base["exit_code"] = 0
    base["reasons"].append(
        f"PR #{pr_number} at {head_sha[:12]} has all required checks green, zero action_required runs, and mergeStateStatus=CLEAN."
    )
    return base


def _fetch_live_pr_and_runs(
    pr_number: int,
    repo: str | None,
    runner: CommandRunner,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    pr_cmd = [
        "gh",
        "pr",
        "view",
        str(pr_number),
        "--json",
        "number,state,headRefOid,mergeStateStatus,statusCheckRollup",
    ]
    if repo:
        pr_cmd.extend(["-R", repo])
    pr_res = runner(pr_cmd)
    if pr_res.returncode != 0:
        raise RuntimeError(f"gh pr view failed: {pr_res.stderr.strip() or pr_res.stdout.strip()}")
    pr = json.loads(pr_res.stdout)
    head_sha = str(pr.get("headRefOid") or "")

    run_cmd = [
        "gh",
        "run",
        "list",
        "--commit",
        head_sha,
        "--limit",
        "50",
        "--json",
        "databaseId,headSha,status,conclusion,name,workflowName,url",
    ]
    if repo:
        run_cmd.extend(["-R", repo])
    run_res = runner(run_cmd)
    if run_res.returncode != 0:
        raise RuntimeError(f"gh run list failed: {run_res.stderr.strip() or run_res.stdout.strip()}")
    runs = json.loads(run_res.stdout)
    return pr, runs


def _trigger_reruns(
    run_ids: list[int],
    repo: str | None,
    runner: CommandRunner,
) -> list[int]:
    triggered: list[int] = []
    for run_id in run_ids:
        cmd = ["gh", "run", "rerun", str(run_id)]
        if repo:
            cmd.extend(["-R", repo])
        res = runner(cmd)
        if res.returncode != 0:
            raise RuntimeError(f"gh run rerun {run_id} failed: {res.stderr.strip() or res.stdout.strip()}")
        triggered.append(run_id)
    return triggered


def run_reconciliation(
    *,
    pr_number: int | None = None,
    repo: str | None = None,
    fixture_json: Path | None = None,
    required_checks: list[str] | None = None,
    expected_head_sha: str | None = None,
    rerun: bool = False,
    runner: CommandRunner = _default_runner,
) -> dict[str, Any]:
    if fixture_json is not None:
        payload = json.loads(fixture_json.read_text(encoding="utf-8"))
        pr = payload["pr"]
        runs = payload.get("runs", [])
    elif pr_number is not None:
        pr, runs = _fetch_live_pr_and_runs(pr_number, repo, runner)
    else:
        raise ValueError("Provide either --pr <N> or --fixture-json <path>.")

    result = evaluate_pr_readiness(
        pr,
        runs,
        required_checks=required_checks,
        expected_head_sha=expected_head_sha,
    )
    if rerun and result["verdict"] == "RERUN_REQUIRED":
        triggered = _trigger_reruns(result["rerun_run_ids"], repo, runner)
        result["rerun_triggered_ids"] = triggered
        result["verdict"] = "RERUN_TRIGGERED"
        result["exit_code"] = 2
        result["reasons"].append(
            f"Triggered rerun for workflow run(s) {triggered}; re-poll until checks complete and mergeStateStatus is CLEAN."
        )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile PR required checks, action_required runs, and mergeStateStatus (UGT-TRV-037)."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pr", type=int, help="Pull request number to inspect via gh CLI.")
    source.add_argument("--fixture-json", type=Path, help="Offline JSON fixture containing {pr, runs}.")
    parser.add_argument("--repo", help="Optional owner/repo for gh CLI.")
    parser.add_argument(
        "--required-check",
        action="append",
        dest="required_checks",
        help=f"Required check name (repeatable; default: {DEFAULT_REQUIRED_CHECK!r}).",
    )
    parser.add_argument("--expected-head-sha", help="Fail closed if PR headRefOid does not match.")
    parser.add_argument(
        "--rerun",
        action="store_true",
        help="When action_required runs are found, trigger `gh run rerun` (never merges directly).",
    )
    parser.add_argument("--json", action="store_true", help="Print structured JSON result.")
    args = parser.parse_args(argv)

    try:
        result = run_reconciliation(
            pr_number=args.pr,
            repo=args.repo,
            fixture_json=args.fixture_json,
            required_checks=args.required_checks,
            expected_head_sha=args.expected_head_sha,
            rerun=args.rerun,
        )
    except Exception as exc:  # fail closed on gh/network/parse errors
        err_result = {
            "verdict": "STOP_ERROR",
            "exit_code": 1,
            "reasons": [str(exc)],
        }
        if args.json:
            print(json.dumps(err_result, indent=2))
        else:
            print(f"STOP_ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{result['verdict']} (PR #{result['pr_number']} @ {result['head_sha'][:12]})")
        for reason in result["reasons"]:
            print(f"  - {reason}")
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
