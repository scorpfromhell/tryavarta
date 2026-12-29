#!/usr/bin/env python3
"""SessionStart / sessionStart hook emitting Tryāvarta dogfooding reminders."""

from __future__ import annotations

from datetime import datetime, timezone
import argparse
import json
from pathlib import Path
import re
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

_UTC_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2})?Z$")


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


def _parse_utc(ts: str) -> datetime | None:
    if not _UTC_RE.match(ts):
        return None
    fmt = "%Y-%m-%dT%H:%M:%SZ" if ts.count(":") == 2 else "%Y-%m-%dT%H:%MZ"
    try:
        return datetime.strptime(ts, fmt).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _active_handoff_banner(now: datetime | None = None) -> str:
    """Read cwd/handoff/active.jsonl and summarize non-done WIP handoffs (ADR-0022)."""
    ledger = Path.cwd() / "handoff" / "active.jsonl"
    if not ledger.is_file():
        return ""
    cur = now or datetime.now(timezone.utc)
    items: list[str] = []
    try:
        lines = ledger.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for line in lines:
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            return ""
        if not isinstance(rec, dict):
            return ""
        status = rec.get("status")
        if status == "done" or status not in ("claimable", "claimed", "blocked"):
            continue
        hid = rec.get("id") or "HND-?"
        branch = rec.get("branch") or "?"
        title = rec.get("title") or ""
        holder = rec.get("holder")
        expires_raw = rec.get("expires_utc")
        expires_dt = _parse_utc(expires_raw) if isinstance(expires_raw, str) else None
        expired = expires_dt is not None and cur > expires_dt
        if status == "claimable":
            tag = "CLAIMABLE NOW"
        elif status == "claimed" and expired:
            tag = "CLAIMABLE NOW (expired lease)"
        elif status == "claimed":
            tag = f"CLAIMED by {holder} until {expires_raw}"
        else:
            tag = "BLOCKED (expired lease)" if expired else f"BLOCKED ({holder or 'unassigned'})"
        pr_part = f" PR #{rec['pr']}" if rec.get("pr") else ""
        items.append(f"{hid} [{tag}]{pr_part} branch={branch}: {title}")
    if not items:
        return ""
    return (
        "ACTIVE WIP HANDOFFS (`handoff/active.jsonl`; run `python3 scripts/handoff.py list`): "
        + " | ".join(items)
        + " "
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("antigravity", "copilot"), required=True)
    args = parser.parse_args()

    sys.stdin.read()

    msg = MESSAGE
    handoff_banner = _active_handoff_banner()
    if handoff_banner:
        msg = handoff_banner + msg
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
