#!/usr/bin/env python3
"""SessionStart / sessionStart hook emitting Tryāvarta dogfooding reminders."""

from __future__ import annotations

import argparse
import json
import sys

MESSAGE = (
    "Tryāvarta dogfooding rules active (see agents.md): "
    "(1) Run `python3 scripts/verify_repo.py` before committing and never use `--no-verify`. "
    "(2) Write detailed commit messages (imperative subject >= 15 chars + explanatory body). "
    "(3) Upsert every discovered gap into `ugt/ledger.jsonl` (unique UGT-TRV-NNN IDs; "
    "never fabricate SCITT/COSE receipts — use honest_absence_flag=true + attestation_ref=null when unverified). "
    "(4) This repo uses Git SHA-256 object format: use Node 24 / SHA-256-capable GitHub Actions (e.g., checkout@v7)."
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("antigravity", "copilot"), required=True)
    args = parser.parse_args()

    # Drain stdin cleanly.
    sys.stdin.read()

    if args.agent == "antigravity":
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": MESSAGE}}]}))
    else:
        print(json.dumps({"additionalContext": MESSAGE}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
