#!/usr/bin/env python3
"""Unit & CLI tests for scripts/reconcile_pr_checks.py (UGT-TRV-037 Cycle 2 / REQ-061 / TC-061)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import reconcile_pr_checks as rpc  # noqa: E402

HEAD_SHA = "f8240eee5f9bd195c9f4ce51d93a4c34d868583c1caf8d5075d95094caf5fc47"
STALE_SHA = "0" * 64
REQ_CHECK = rpc.DEFAULT_REQUIRED_CHECK


def _make_pr(
    *,
    state: str = "OPEN",
    head_sha: str = HEAD_SHA,
    merge_state: str = "CLEAN",
    rollup: list[dict] | None = None,
    number: int = 48,
) -> dict:
    return {
        "number": number,
        "state": state,
        "headRefOid": head_sha,
        "mergeStateStatus": merge_state,
        "statusCheckRollup": rollup if rollup is not None else [],
    }


def _green_rollup() -> list[dict]:
    return [{"name": REQ_CHECK, "status": "COMPLETED", "conclusion": "SUCCESS"}]


def test_historical_pr48_action_required_triggers_rerun() -> None:
    pr = _make_pr(number=48, merge_state="BLOCKED", rollup=[])
    runs = [
        {
            "databaseId": 53018159946,
            "headSha": HEAD_SHA,
            "status": "completed",
            "conclusion": "action_required",
            "name": "Verify Contracts, World Graph & Explainer",
            "workflowName": "Verify Contracts, World Graph & Explainer",
        }
    ]
    res = rpc.evaluate_pr_readiness(pr, runs)
    assert res["verdict"] == "RERUN_REQUIRED", res
    assert res["exit_code"] == 2, res
    assert res["rerun_run_ids"] == [53018159946], res


def test_superseded_action_required_passes_when_rerun_succeeds() -> None:
    pr = _make_pr(number=48, merge_state="CLEAN", rollup=_green_rollup())
    runs = [
        {
            "databaseId": 53018159946,
            "headSha": HEAD_SHA,
            "status": "completed",
            "conclusion": "action_required",
            "workflowName": "Verify Contracts, World Graph & Explainer",
        },
        {
            "databaseId": 53018999999,
            "headSha": HEAD_SHA,
            "status": "completed",
            "conclusion": "success",
            "workflowName": "Verify Contracts, World Graph & Explainer",
        },
    ]
    res = rpc.evaluate_pr_readiness(pr, runs, expected_head_sha=HEAD_SHA)
    assert res["verdict"] == "READY_TO_MERGE", res
    assert res["exit_code"] == 0, res


def test_pending_and_missing_while_running_wait() -> None:
    pr_pending = _make_pr(
        merge_state="BLOCKED",
        rollup=[{"name": REQ_CHECK, "status": "IN_PROGRESS", "conclusion": ""}],
    )
    res1 = rpc.evaluate_pr_readiness(pr_pending, [])
    assert res1["verdict"] == "WAIT_CHECK_PENDING" and res1["exit_code"] == 2, res1

    pr_missing = _make_pr(merge_state="BLOCKED", rollup=[])
    runs_running = [
        {
            "databaseId": 1001,
            "headSha": HEAD_SHA,
            "status": "in_progress",
            "conclusion": "",
            "workflowName": "Verify Contracts, World Graph & Explainer",
        }
    ]
    res2 = rpc.evaluate_pr_readiness(pr_missing, runs_running)
    assert res2["verdict"] == "WAIT_CHECK_PENDING" and res2["exit_code"] == 2, res2


def test_failed_missing_stale_dirty_and_closed_stop() -> None:
    res_fail = rpc.evaluate_pr_readiness(
        _make_pr(rollup=[{"name": REQ_CHECK, "status": "COMPLETED", "conclusion": "FAILURE"}]),
        [],
    )
    assert res_fail["verdict"] == "STOP_CHECK_NOT_GREEN" and res_fail["exit_code"] == 1, res_fail

    res_missing = rpc.evaluate_pr_readiness(_make_pr(merge_state="CLEAN", rollup=[]), [])
    assert res_missing["verdict"] == "STOP_CHECK_NOT_GREEN" and res_missing["exit_code"] == 1, res_missing

    res_stale = rpc.evaluate_pr_readiness(
        _make_pr(merge_state="CLEAN", rollup=_green_rollup()),
        [],
        expected_head_sha=STALE_SHA,
    )
    assert res_stale["verdict"] == "STOP_STALE_HEAD" and res_stale["exit_code"] == 1, res_stale

    for bad_state in ("BLOCKED", "BEHIND", "DIRTY", "UNSTABLE", "UNKNOWN"):
        res_not_clean = rpc.evaluate_pr_readiness(
            _make_pr(merge_state=bad_state, rollup=_green_rollup()),
            [],
        )
        assert res_not_clean["verdict"] == "STOP_NOT_CLEAN" and res_not_clean["exit_code"] == 1, res_not_clean

    res_closed = rpc.evaluate_pr_readiness(_make_pr(state="MERGED", rollup=_green_rollup()), [])
    assert res_closed["verdict"] == "STOP_NOT_OPEN" and res_closed["exit_code"] == 1, res_closed


def test_status_context_supported() -> None:
    pr = _make_pr(
        merge_state="CLEAN",
        rollup=[{"context": "ci/custom", "state": "SUCCESS"}],
    )
    res = rpc.evaluate_pr_readiness(pr, [], required_checks=["ci/custom"])
    assert res["verdict"] == "READY_TO_MERGE" and res["exit_code"] == 0, res


def test_rerun_triggers_only_stuck_run_ids_without_merging() -> None:
    calls: list[list[str]] = []

    def fake_runner(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        if cmd[:3] == ["gh", "pr", "view"]:
            return subprocess.CompletedProcess(
                cmd,
                0,
                stdout=json.dumps(_make_pr(number=48, merge_state="BLOCKED", rollup=[])),
                stderr="",
            )
        if cmd[:3] == ["gh", "run", "list"]:
            return subprocess.CompletedProcess(
                cmd,
                0,
                stdout=json.dumps(
                    [
                        {
                            "databaseId": 53018159946,
                            "headSha": HEAD_SHA,
                            "status": "completed",
                            "conclusion": "action_required",
                            "workflowName": "Verify Contracts, World Graph & Explainer",
                        }
                    ]
                ),
                stderr="",
            )
        if cmd[:3] == ["gh", "run", "rerun"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        raise AssertionError(f"Unexpected command: {cmd}")

    res = rpc.run_reconciliation(pr_number=48, rerun=True, runner=fake_runner)
    assert res["verdict"] == "RERUN_TRIGGERED" and res["exit_code"] == 2, res
    assert res["rerun_triggered_ids"] == [53018159946], res
    assert calls[-1] == ["gh", "run", "rerun", "53018159946"], calls
    assert all("merge" not in c and "--admin" not in c and "--no-verify" not in c for c in calls), calls


def test_cli_fixture_exit_codes_and_no_bypass_flags() -> None:
    script_src = (REPO_ROOT / "scripts" / "reconcile_pr_checks.py").read_text(encoding="utf-8")
    assert '"--admin"' not in script_src and '"--no-verify"' not in script_src

    with tempfile.TemporaryDirectory() as tmp:
        ready_path = Path(tmp) / "ready.json"
        ready_path.write_text(
            json.dumps({"pr": _make_pr(rollup=_green_rollup()), "runs": []}),
            encoding="utf-8",
        )
        proc_ok = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/reconcile_pr_checks.py"), "--fixture-json", str(ready_path), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc_ok.returncode == 0, proc_ok.stdout + proc_ok.stderr
        assert json.loads(proc_ok.stdout)["verdict"] == "READY_TO_MERGE"

        rerun_path = Path(tmp) / "rerun.json"
        rerun_path.write_text(
            json.dumps(
                {
                    "pr": _make_pr(merge_state="BLOCKED", rollup=[]),
                    "runs": [
                        {
                            "databaseId": 53018159946,
                            "headSha": HEAD_SHA,
                            "status": "completed",
                            "conclusion": "action_required",
                            "workflowName": "Verify Contracts, World Graph & Explainer",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        proc_rerun = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/reconcile_pr_checks.py"), "--fixture-json", str(rerun_path), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc_rerun.returncode == 2, proc_rerun.stdout + proc_rerun.stderr
        assert json.loads(proc_rerun.stdout)["verdict"] == "RERUN_REQUIRED"


def main() -> int:
    tests = [
        test_historical_pr48_action_required_triggers_rerun,
        test_superseded_action_required_passes_when_rerun_succeeds,
        test_pending_and_missing_while_running_wait,
        test_failed_missing_stale_dirty_and_closed_stop,
        test_status_context_supported,
        test_rerun_triggers_only_stuck_run_ids_without_merging,
        test_cli_fixture_exit_codes_and_no_bypass_flags,
    ]
    for fn in tests:
        fn()
    print(f"OK reconcile_pr_checks tests ({len(tests)}/{len(tests)} passed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
