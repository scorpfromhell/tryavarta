#!/usr/bin/env python3
"""Deterministic builder and drift checker for metrics/change-events.jsonl.

Extracts per-commit surface exposure from git history and cross-references
ugt/ledger.jsonl to compute DRE, leakage, and counterfactual PA exposure.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = REPO_ROOT / "metrics" / "change-events.jsonl"


def classify_path(path: str) -> str:
    if path.startswith("docs/"):
        return "docs_ui"
    if path.startswith(".github/workflows/"):
        return "ci_workflows"
    if path.startswith("schemas/"):
        return "schemas"
    if path.startswith("scripts/") or path.startswith("tests/"):
        return "verifier_and_tests"
    if (
        path.startswith("ugt/")
        or path.startswith("adrs/")
        or path.startswith("transcripts/")
        or path.startswith("world-graph/")
    ):
        return "ledgers_and_graph"
    if (
        path.startswith(".agents/")
        or path.startswith(".github/")
        or path.startswith(".githooks/")
        or path == "agents.md"
    ):
        return "agent_hooks_and_rules"
    if path.startswith("specs/"):
        return "specs"
    return "repo_docs"


def build_change_events() -> list[dict[str, Any]]:
    ledger_path = REPO_ROOT / "ugt" / "ledger.jsonl"
    ugts = [
        json.loads(line)
        for line in ledger_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    discovered_by_commit: dict[str, list[str]] = {}
    resolved_by_commit: dict[str, list[str]] = {}
    for u in ugts:
        m = u.get("metrics") or {}
        d_sha = m.get("discovered_at_commit")
        if d_sha:
            discovered_by_commit.setdefault(d_sha, []).append(u["id"])
        r_sha = m.get("resolved_at_commit")
        if not r_sha:
            att = u.get("attestation_ref") or ""
            if att.startswith("git:commit:sha256:"):
                r_sha = att.split(":")[-1]
        if r_sha:
            resolved_by_commit.setdefault(r_sha, []).append(u["id"])

    res = subprocess.run(
        ["git", "log", "--no-merges", "--reverse", "--format=__COMMIT__%H|%cI|%s", "--name-only"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    events: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    cur_files: list[str] = []
    active_pa = 0

    def flush() -> None:
        nonlocal active_pa
        if cur is None:
            return
        sha = cur["commit_sha"]
        resolved = sorted(set(resolved_by_commit.get(sha, [])))
        active_pa += len(resolved)
        surfaces = sorted({classify_path(p) for p in cur_files})
        events.append(
            {
                "commit_sha": sha,
                "timestamp": cur["timestamp"],
                "subject": cur["subject"],
                "files_changed_count": len(cur_files),
                "surfaces": surfaces,
                "ugts_discovered": sorted(set(discovered_by_commit.get(sha, []))),
                "ugts_resolved": resolved,
                "active_pa_count": active_pa,
            }
        )

    for line in res.stdout.splitlines():
        if line.startswith("__COMMIT__"):
            flush()
            payload = line[len("__COMMIT__") :]
            sha, ts, subj = payload.split("|", 2)
            cur = {"commit_sha": sha, "timestamp": ts, "subject": subj}
            cur_files = []
        elif line.strip():
            cur_files.append(line.strip())
    flush()
    return events


def _is_shallow_repo(repo_root: Path = REPO_ROOT) -> bool:
    res = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    return res.returncode == 0 and res.stdout.strip().lower() == "true"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or check metrics/change-events.jsonl")
    parser.add_argument("--write", action="store_true", help="Write metrics/change-events.jsonl")
    parser.add_argument("--allow-shallow", action="store_true", help="Permit --write inside a shallow Git clone (not for CI/PR commits)")
    parser.add_argument("--check", action="store_true", help="Fail if metrics/change-events.jsonl has drift")
    parser.add_argument("--strict-exact", action="store_true", help="Require exact HEAD event count match (pre-commit PA for UGT-TRV-019)")
    args = parser.parse_args()

    if args.write and not args.allow_shallow and _is_shallow_repo():
        print(
            "ERROR Refusing to overwrite metrics/change-events.jsonl from a shallow Git clone (UGT-TRV-006). "
            "Run `git fetch --unshallow --tags origin` first, or pass --allow-shallow for isolated testing.",
            file=sys.stderr,
        )
        return 1

    events = build_change_events()
    rendered = "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n"

    if args.write:
        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(rendered, encoding="utf-8")
        print(f"Wrote {OUT_PATH.relative_to(REPO_ROOT)}: {len(events)} commit event(s)")
        return 0

    if not OUT_PATH.is_file():
        print(f"MISSING {OUT_PATH.relative_to(REPO_ROOT)} (run scripts/build_metrics.py --write)", file=sys.stderr)
        return 1

    existing_lines = [l for l in OUT_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    existing_events = [json.loads(l) for l in existing_lines]
    min_allowed = len(events) if args.strict_exact else max(0, len(events) - 1)
    if len(existing_events) < min_allowed or len(existing_events) > len(events):
        print(
            f"DRIFT DETECTED in {OUT_PATH.relative_to(REPO_ROOT)}: expected {min_allowed}..{len(events)} events, found {len(existing_events)}",
            file=sys.stderr,
        )
        return 1
    if existing_events != events[: len(existing_events)]:
        print(
            f"DRIFT DETECTED in {OUT_PATH.relative_to(REPO_ROOT)}: prefix mismatch against git log; run `python3 scripts/build_metrics.py --write`",
            file=sys.stderr,
        )
        return 1

    print(f"OK {OUT_PATH.relative_to(REPO_ROOT)} ({len(existing_events)}/{len(events)} commit event(s), prefix parity verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
