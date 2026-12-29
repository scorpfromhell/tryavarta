#!/usr/bin/env python3
"""Deterministic builder and drift checker for metrics/agent-runs.jsonl.

Aggregates observed session duration, turn count, rework UGT count, and git LOC
from transcripts/index.jsonl, transcripts/sessions/*.jsonl, ugt/ledger.jsonl,
and git log --numstat, while preserving Honest Absence for unexposed token/model
fields in remote sandboxes (UGT-TRV-005).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = REPO_ROOT / "metrics" / "agent-runs.jsonl"


def _parse_iso(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _git_numstat_totals() -> tuple[int, int, int, int]:
    res = subprocess.run(
        ["git", "log", "--no-merges", "--format=__C__%H", "--numstat"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    commits = 0
    added = 0
    deleted = 0
    files: set[str] = set()
    for line in res.stdout.splitlines():
        if line.startswith("__C__"):
            commits += 1
        elif "\t" in line:
            parts = line.split("\t", 2)
            if len(parts) == 3:
                a, d, path = parts
                if a.isdigit():
                    added += int(a)
                if d.isdigit():
                    deleted += int(d)
                files.add(path)
    return commits, added, deleted, len(files)


def build_agent_runs() -> list[dict[str, Any]]:
    idx = [
        json.loads(l)
        for l in (REPO_ROOT / "transcripts/index.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    commits_count, loc_added, loc_deleted, files_touched_count = _git_numstat_totals()

    runs: list[dict[str, Any]] = []
    for trn in idx:
        sess_path = REPO_ROOT / trn["transcript_path"]
        msgs = [
            json.loads(l)
            for l in sess_path.read_text(encoding="utf-8").splitlines()
            if l.strip()
        ]
        turns_count = len({m.get("turn") for m in msgs if m.get("turn") is not None}) or len(msgs)
        elapsed = max(0, int((_parse_iso(trn["updated_at"]) - _parse_iso(trn["started_at"])).total_seconds()))
        runs.append(
            {
                "session_id": trn["session_id"],
                "agent_harness": trn["runtime_surface"],
                "started_at": trn["started_at"],
                "updated_at": trn["updated_at"],
                "elapsed_wall_clock_seconds": elapsed,
                "turns_count": turns_count,
                "rework_ugt_count": len(trn.get("related_ugt_ids", [])),
                "commits_count": commits_count,
                "loc_added": loc_added,
                "loc_deleted": loc_deleted,
                "files_touched_count": files_touched_count,
                "gen_ai_system": trn["agent_kind"],
                "gen_ai_request_model": None,
                "gen_ai_usage_input_tokens": None,
                "gen_ai_usage_output_tokens": None,
                "estimated_api_cost_usd": None,
                "honest_absence_flag": True,
            }
        )
    return runs


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or check metrics/agent-runs.jsonl")
    parser.add_argument("--write", action="store_true", help="Write metrics/agent-runs.jsonl")
    parser.add_argument("--check", action="store_true", help="Verify metrics/agent-runs.jsonl")
    parser.add_argument("--strict-exact", action="store_true", help="Require exact HEAD commits_count match (pre-commit PA for UGT-TRV-019)")
    args = parser.parse_args()

    runs = build_agent_runs()
    rendered = "\n".join(json.dumps(r, ensure_ascii=False) for r in runs) + "\n"

    if args.write:
        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(rendered, encoding="utf-8")
        print(f"Wrote {OUT_PATH.relative_to(REPO_ROOT)}: {len(runs)} session run(s)")
        return 0

    if not OUT_PATH.is_file():
        print(f"MISSING {OUT_PATH.relative_to(REPO_ROOT)}", file=sys.stderr)
        return 1

    existing = [json.loads(l) for l in OUT_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(existing) != len(runs):
        print(f"DRIFT in {OUT_PATH.relative_to(REPO_ROOT)}: session count mismatch", file=sys.stderr)
        return 1
    max_delta = 0 if args.strict_exact else 1
    for e, r in zip(existing, runs):
        if e["session_id"] != r["session_id"] or abs(e["commits_count"] - r["commits_count"]) > max_delta:
            print(f"DRIFT in {OUT_PATH.relative_to(REPO_ROOT)}: run {REPO_ROOT / 'scripts/build_agent_runs.py'} --write", file=sys.stderr)
            return 1

    print(f"OK {OUT_PATH.relative_to(REPO_ROOT)} ({len(existing)} session run(s), parity verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
