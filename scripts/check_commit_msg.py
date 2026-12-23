#!/usr/bin/env python3
"""Validate that a commit message is detailed per Tryāvarta dogfooding rules."""

from __future__ import annotations

import re
import sys
from pathlib import Path

MIN_SUBJECT_LEN = 15
MIN_BODY_LEN = 30
DRIFT_OR_FIX_RE = re.compile(
    r"\b(fix|fixes|fixed|drift|gap|stale|bug|regress|regression|escape|escaped|omit|omitted|missed|sync)\b",
    re.IGNORECASE,
)
UGT_OR_WAIVER_RE = re.compile(r"(UGT-TRV-\d{3,}|\[(no-ugt|chore)\])", re.IGNORECASE)
CI_RUN_RE = re.compile(r"(?:\bCI\s+run\s+\d{6,}|\bactions/runs/\d+|\brun\s+\d{6,})", re.IGNORECASE)


def validate_commit_message(message: str) -> str | None:
    """Return an error reason string if invalid, or None if valid."""
    lines = [line.rstrip() for line in message.splitlines() if not line.lstrip().startswith("#")]
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return "Commit message is empty."

    subject = lines[0].strip()
    if len(subject) < MIN_SUBJECT_LEN:
        return (
            f"Commit subject too short ({len(subject)} chars; need >= {MIN_SUBJECT_LEN}). "
            "Use a clear imperative summary plus a descriptive body."
        )

    rest = lines[1:]
    if rest and rest[0].strip():
        return "Separate the commit subject from the body with a blank line."

    body_text = "\n".join(rest).strip()
    if len(body_text) < MIN_BODY_LEN:
        return (
            f"Commit message needs a detailed body (>= {MIN_BODY_LEN} chars, got {len(body_text)}). "
            "Explain what changed, why, verification run, and any UGT-TRV-XXX IDs updated."
        )

    full_text = f"{subject}\n{body_text}"
    if CI_RUN_RE.search(full_text) and not re.search(r"UGT-TRV-\d{3,}", full_text):
        return (
            "Commit references a CI run without citing a UGT-TRV-XXX ID "
            "(upsert the CI failure/promotion into ugt/ledger.jsonl first; Rule 7 / UGT-TRV-020 PA)."
        )
    if DRIFT_OR_FIX_RE.search(subject) and not UGT_OR_WAIVER_RE.search(full_text):
        return (
            "Drift/fix commit must reference a UGT-TRV-XXX ID (upsert into ugt/ledger.jsonl with CAPA first) "
            "or declare [no-ugt] / [chore] (Rule 7 / UGT-TRV-018 PA)."
        )

    return None


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: check_commit_msg.py <commit-msg-file>", file=sys.stderr)
        return 2
    msg_path = Path(sys.argv[1])
    if not msg_path.is_file():
        print(f"Commit message file not found: {msg_path}", file=sys.stderr)
        return 2
    reason = validate_commit_message(msg_path.read_text(encoding="utf-8"))
    if reason:
        print(f"Commit message rejected: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
