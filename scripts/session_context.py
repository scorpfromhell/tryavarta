#!/usr/bin/env python3
"""SessionStart / sessionStart hook emitting Tryāvarta dogfooding reminders."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

MESSAGE = (
    "Tryāvarta dogfooding rules active (see agents.md): "
    "(1) Store EVERY chat session verbatim in `transcripts/sessions/` + `transcripts/index.jsonl` "
    "(via `scripts/capture_transcript.py` on hook/CLI or in-session verbatim JSONL when native log is unmounted); "
    "never commit secrets. "
    "(2) Record architectural/governance decisions as ADRs in `adrs/ADR-XXXX-*.md` + `adrs/index.jsonl`. "
    "(3) Upsert every discovered gap into `ugt/ledger.jsonl` (never fabricate SCITT receipts — use "
    "honest_absence_flag=true + attestation_ref=null when unverified). "
    "(4) Update `world-graph/rtm.jsonl` and run `python3 scripts/build_world_graph.py --write` + "
    "`python3 scripts/verify_repo.py` before committing. "
    "(5) Never use `--no-verify`; write detailed commit messages; use SHA-256-capable Node 24 Actions (checkout@v7). "
    "(6) Run `git fetch --unshallow --tags origin` (if shallow) or `git fetch --tags origin` "
    "(and `verify_repo.py --check-remote-tags`) before checking drift or reading latest `v*` tag (UGT-TRV-006, UGT-TRV-014)."
)


def _is_shallow_repo() -> bool:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--is-shallow-repository"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out == "true"
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("antigravity", "copilot"), required=True)
    args = parser.parse_args()

    sys.stdin.read()

    msg = MESSAGE
    if _is_shallow_repo():
        msg = (
            "WARNING: Shallow Git repository detected (`git rev-parse --is-shallow-repository` = true). "
            "Run `git fetch --unshallow --tags origin` before trusting metrics/world-graph drift checks (UGT-TRV-006). "
            + msg
        )

    if args.agent == "antigravity":
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}))
    else:
        print(json.dumps({"additionalContext": msg}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
