#!/usr/bin/env python3
"""SessionStart / sessionStart hook emitting Tryāvarta dogfooding reminders."""

from __future__ import annotations

import argparse
import json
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
    "(6) Run `git fetch --tags origin` (or `verify_repo.py --check-remote-tags`) before reading latest `v*` tag or proposing any release bump (UGT-TRV-014)."
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("antigravity", "copilot"), required=True)
    args = parser.parse_args()

    sys.stdin.read()

    if args.agent == "antigravity":
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": MESSAGE}}]}))
    else:
        print(json.dumps({"additionalContext": MESSAGE}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
