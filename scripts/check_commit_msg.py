#!/usr/bin/env python3
"""Validate that a commit message is detailed per Tryāvarta dogfooding rules."""

from __future__ import annotations

import sys
from pathlib import Path

MIN_SUBJECT_LEN = 15
MIN_BODY_LEN = 30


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
