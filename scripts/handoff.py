#!/usr/bin/env python3
"""Machine-readable multi-agent WIP handoff & lease ledger CLI (ADR-0022 / REQ-042).

Zero external dependencies; zero imports from sibling repo scripts (C == 0).
Subcommands:
  list    List handoff entries and highlight expired leases as CLAIMABLE NOW.
  claim   Acquire or renew a UTC-expiring lease (fails closed on active lease).
  release Release a lease to claimable, done, or blocked.
  verify  Validate schema invariants, unique IDs, UTC timestamps, and secret hygiene.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

DEFAULT_LEDGER = Path("handoff/active.jsonl")
VALID_STATUSES = ("claimable", "claimed", "blocked", "done")
REQUIRED_KEYS = (
    "id",
    "title",
    "branch",
    "status",
    "holder",
    "expires_utc",
    "completed_steps",
    "next_steps",
    "verify_cmd",
    "updated_at",
)
ALLOWED_KEYS = set(REQUIRED_KEYS) | {
    "pr",
    "open_ugts",
    "open_adrs",
    "open_reqs",
    "last_ci_run",
    "last_commit",
    "session_ids",
    "resources",
    "notes",
}

ID_RE = re.compile(r"^HND-[0-9]{3,}$")
UTC_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2})?Z$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
UGT_RE = re.compile(r"^UGT-TRV-[0-9]{3,}$")
ADR_RE = re.compile(r"^ADR-[0-9]{4,}$")
REQ_RE = re.compile(r"^REQ-[0-9]{3,}$")
TRN_RE = re.compile(r"^TRN-[0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{3,}$")
RESOURCE_RE = re.compile(r"^[a-z][a-z0-9._:/-]*$")


def canonicalize_resources(resources: list[str]) -> list[str]:
    """Return deduplicated resources in canonical lexicographic order (breaks circular wait)."""
    cleaned = sorted({r.strip() for r in resources if isinstance(r, str) and r.strip()})
    for item in cleaned:
        if not RESOURCE_RE.match(item):
            raise ValueError(f"Invalid resource lock identifier: {item!r}")
    return cleaned

SECRET_PATTERNS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
)


def _parse_utc(ts: str) -> datetime:
    if not UTC_RE.match(ts):
        raise ValueError(f"Invalid UTC ISO-8601 timestamp: {ts!r}")
    fmt = "%Y-%m-%dT%H:%M:%SZ" if ts.count(":") == 2 else "%Y-%m-%dT%H:%MZ"
    return datetime.strptime(ts, fmt).replace(tzinfo=timezone.utc)


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _resolve_now(raw: str | None) -> datetime:
    if raw is None:
        return datetime.now(timezone.utc)
    return _parse_utc(raw)


def _load_records(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Handoff ledger not found: {path}")
    records: list[dict[str, Any]] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{lineno}: invalid JSON: {exc}") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"{path}:{lineno}: expected JSON object")
        records.append(obj)
    return records


def _save_records(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    path.write_text(text, encoding="utf-8")


def _validate_str_list(val: Any, label: str, pattern: re.Pattern[str] | None = None) -> None:
    if not isinstance(val, list):
        raise ValueError(f"{label}: expected array")
    for idx, item in enumerate(val):
        if not isinstance(item, str) or not item:
            raise ValueError(f"{label}[{idx}]: expected non-empty string")
        if pattern is not None and not pattern.match(item):
            raise ValueError(f"{label}[{idx}]: {item!r} does not match {pattern.pattern}")


def validate_records(records: list[dict[str, Any]], source: str = "handoff/active.jsonl") -> None:
    seen_ids: set[str] = set()
    for idx, rec in enumerate(records, start=1):
        label = f"{source}:{idx}"
        missing = sorted(set(REQUIRED_KEYS) - set(rec.keys()))
        if missing:
            raise ValueError(f"{label}: missing required keys {missing}")
        extra = sorted(set(rec.keys()) - ALLOWED_KEYS)
        if extra:
            raise ValueError(f"{label}: unexpected keys {extra}")

        hid = rec["id"]
        if not isinstance(hid, str) or not ID_RE.match(hid):
            raise ValueError(f"{label}.id: invalid handoff ID {hid!r}")
        if hid in seen_ids:
            raise ValueError(f"{label}.id: duplicate handoff ID {hid!r}")
        seen_ids.add(hid)

        if not isinstance(rec["title"], str) or len(rec["title"]) < 5:
            raise ValueError(f"{label}.title: expected string with length >= 5")
        if not isinstance(rec["branch"], str) or not rec["branch"]:
            raise ValueError(f"{label}.branch: expected non-empty string")
        if not isinstance(rec["verify_cmd"], str) or not rec["verify_cmd"]:
            raise ValueError(f"{label}.verify_cmd: expected non-empty string")

        status = rec["status"]
        if status not in VALID_STATUSES:
            raise ValueError(f"{label}.status: {status!r} not in {VALID_STATUSES}")

        holder = rec["holder"]
        if holder is not None and (not isinstance(holder, str) or not holder.strip()):
            raise ValueError(f"{label}.holder: expected non-empty string or null")

        expires = rec["expires_utc"]
        if expires is not None:
            if not isinstance(expires, str):
                raise ValueError(f"{label}.expires_utc: expected UTC string or null")
            _parse_utc(expires)

        if not isinstance(rec["updated_at"], str):
            raise ValueError(f"{label}.updated_at: expected UTC string")
        _parse_utc(rec["updated_at"])

        if status == "claimed":
            if not isinstance(holder, str) or not holder.strip():
                raise ValueError(f"{label}: status='claimed' requires non-empty holder")
            if not isinstance(expires, str):
                raise ValueError(f"{label}: status='claimed' requires expires_utc")
        elif status == "claimable":
            if holder is not None or expires is not None:
                raise ValueError(f"{label}: status='claimable' requires holder=null and expires_utc=null")

        _validate_str_list(rec["completed_steps"], f"{label}.completed_steps")
        _validate_str_list(rec["next_steps"], f"{label}.next_steps")

        if "pr" in rec and rec["pr"] is not None:
            if isinstance(rec["pr"], bool) or not isinstance(rec["pr"], int) or rec["pr"] < 1:
                raise ValueError(f"{label}.pr: expected positive integer or null")
        if "last_ci_run" in rec and rec["last_ci_run"] is not None:
            if not isinstance(rec["last_ci_run"], str) or not rec["last_ci_run"]:
                raise ValueError(f"{label}.last_ci_run: expected non-empty string or null")
        if "last_commit" in rec and rec["last_commit"] is not None:
            if not isinstance(rec["last_commit"], str) or not HEX64_RE.match(rec["last_commit"]):
                raise ValueError(f"{label}.last_commit: expected 64-hex SHA-256 or null")
        if "notes" in rec and not isinstance(rec["notes"], str):
            raise ValueError(f"{label}.notes: expected string")
        if "open_ugts" in rec:
            _validate_str_list(rec["open_ugts"], f"{label}.open_ugts", UGT_RE)
        if "open_adrs" in rec:
            _validate_str_list(rec["open_adrs"], f"{label}.open_adrs", ADR_RE)
        if "open_reqs" in rec:
            _validate_str_list(rec["open_reqs"], f"{label}.open_reqs", REQ_RE)
        if "session_ids" in rec:
            _validate_str_list(rec["session_ids"], f"{label}.session_ids", TRN_RE)
        if "resources" in rec:
            _validate_str_list(rec["resources"], f"{label}.resources", RESOURCE_RE)
            res_list = rec["resources"]
            if len(res_list) != len(set(res_list)):
                raise ValueError(f"{label}.resources: duplicate resource lock identifier(s)")
            if res_list != sorted(res_list):
                raise ValueError(
                    f"{label}.resources: must be in canonical ascending order to prevent circular wait "
                    f"(expected {sorted(res_list)}, got {res_list})"
                )

        raw = json.dumps(rec, ensure_ascii=False)
        for pat in SECRET_PATTERNS:
            if pat.search(raw):
                raise ValueError(f"{label}: potential secret detected matching {pat.pattern}")


def _is_expired(rec: dict[str, Any], now: datetime) -> bool:
    exp = rec.get("expires_utc")
    if not isinstance(exp, str):
        return False
    return now > _parse_utc(exp)


def _effective_state(rec: dict[str, Any], now: datetime) -> str:
    status = rec["status"]
    if status == "claimed" and _is_expired(rec, now):
        return "CLAIMABLE NOW (expired lease)"
    if status == "claimable":
        return "CLAIMABLE NOW"
    if status == "claimed":
        return f"CLAIMED by {rec['holder']} until {rec['expires_utc']}"
    if status == "blocked":
        if rec.get("expires_utc") and _is_expired(rec, now):
            return "BLOCKED (expired lease - review takeover)"
        return f"BLOCKED ({rec.get('holder') or 'unassigned'}, expires {rec.get('expires_utc') or 'none'})"
    return "DONE"


def cmd_list(args: argparse.Namespace) -> int:
    path = Path(args.file)
    now = _resolve_now(args.now)
    records = _load_records(path)
    validate_records(records, str(path))

    if args.json:
        out = []
        for rec in records:
            item = dict(rec)
            item["expired"] = _is_expired(rec, now)
            item["effective_state"] = _effective_state(rec, now)
            out.append(item)
        print(json.dumps(out))
        return 0

    if not records:
        print("No handoff records.")
        return 0

    for rec in records:
        pr_str = f" (PR #{rec['pr']})" if rec.get("pr") else ""
        print(f"{rec['id']} [{_effective_state(rec, now)}] {rec['title']}{pr_str}")
        print(f"  branch: {rec['branch']}")
        if rec.get("resources"):
            print(f"  locks:  {', '.join(rec['resources'])}")
        if rec.get("next_steps"):
            print(f"  next:   {rec['next_steps'][0]}")
        print(f"  verify: {rec['verify_cmd']}")
    return 0


def cmd_claim(args: argparse.Namespace) -> int:
    if not args.holder or not args.holder.strip():
        print("ERROR: --holder must be a non-empty string", file=sys.stderr)
        return 1
    if args.hours <= 0:
        print("ERROR: --hours must be positive", file=sys.stderr)
        return 1

    path = Path(args.file)
    now = _resolve_now(args.now)
    records = _load_records(path)
    validate_records(records, str(path))

    target = next((r for r in records if r["id"] == args.id), None)
    if target is None:
        print(f"ERROR: handoff record not found: {args.id}", file=sys.stderr)
        return 1

    status = target["status"]
    if status == "done":
        print(f"ERROR: cannot claim completed handoff {args.id}", file=sys.stderr)
        return 1

    cur_holder = target.get("holder")
    expired = _is_expired(target, now)
    if status in ("claimed", "blocked") and cur_holder and cur_holder != args.holder and not expired:
        print(
            f"ERROR: {args.id} is actively held by {cur_holder!r} until {target['expires_utc']} "
            "(cannot overwrite unexpired lease; Rule 11).",
            file=sys.stderr,
        )
        return 1

    target["status"] = "claimed"
    target["holder"] = args.holder.strip()
    target["expires_utc"] = _format_utc(now + timedelta(hours=args.hours))
    target["updated_at"] = _format_utc(now)
    validate_records(records, str(path))
    _save_records(path, records)
    print(f"OK claimed {args.id} for {target['holder']} until {target['expires_utc']}")
    return 0


def cmd_release(args: argparse.Namespace) -> int:
    path = Path(args.file)
    now = _resolve_now(args.now)
    records = _load_records(path)
    validate_records(records, str(path))

    target = next((r for r in records if r["id"] == args.id), None)
    if target is None:
        print(f"ERROR: handoff record not found: {args.id}", file=sys.stderr)
        return 1

    cur_holder = target.get("holder")
    expired = _is_expired(target, now)
    new_status = args.status

    if new_status in ("claimable", "done"):
        if (
            target["status"] == "claimed"
            and cur_holder
            and not expired
            and args.holder
            and args.holder != cur_holder
        ):
            print(
                f"ERROR: {args.id} is actively held by {cur_holder!r} until {target['expires_utc']} "
                f"(cannot release as {args.holder!r}).",
                file=sys.stderr,
            )
            return 1
        target["status"] = new_status
        target["holder"] = None
        target["expires_utc"] = None
    else:  # blocked
        if target["status"] == "claimed" and cur_holder and not expired and args.holder and args.holder != cur_holder:
            print(
                f"ERROR: {args.id} is actively held by {cur_holder!r} until {target['expires_utc']}.",
                file=sys.stderr,
            )
            return 1
        holder = args.holder.strip() if args.holder else cur_holder
        target["status"] = "blocked"
        target["holder"] = holder or None
        if holder and args.hours > 0:
            target["expires_utc"] = _format_utc(now + timedelta(hours=args.hours))
        else:
            target["expires_utc"] = None

    target["updated_at"] = _format_utc(now)
    validate_records(records, str(path))
    _save_records(path, records)
    print(f"OK released {args.id} -> status={target['status']} holder={target['holder']} expires_utc={target['expires_utc']}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    path = Path(args.file)
    try:
        records = _load_records(path)
        validate_records(records, str(path))
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"OK {path} ({len(records)} handoff record(s), invariants valid)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Tryavarta WIP handoff & lease ledger CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List active handoffs and expired leases")
    p_list.add_argument("--file", default=str(DEFAULT_LEDGER))
    p_list.add_argument("--now", default=None, help="Override current UTC time (ISO-8601 Z)")
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=cmd_list)

    p_claim = sub.add_parser("claim", help="Claim or renew a handoff lease")
    p_claim.add_argument("--id", required=True)
    p_claim.add_argument("--holder", required=True)
    p_claim.add_argument("--hours", type=float, default=4.0)
    p_claim.add_argument("--file", default=str(DEFAULT_LEDGER))
    p_claim.add_argument("--now", default=None, help="Override current UTC time (ISO-8601 Z)")
    p_claim.set_defaults(func=cmd_claim)

    p_rel = sub.add_parser("release", help="Release or update a handoff lease status")
    p_rel.add_argument("--id", required=True)
    p_rel.add_argument("--status", choices=("claimable", "done", "blocked"), default="claimable")
    p_rel.add_argument("--holder", default=None)
    p_rel.add_argument("--hours", type=float, default=4.0)
    p_rel.add_argument("--file", default=str(DEFAULT_LEDGER))
    p_rel.add_argument("--now", default=None, help="Override current UTC time (ISO-8601 Z)")
    p_rel.set_defaults(func=cmd_release)

    p_ver = sub.add_parser("verify", help="Validate handoff ledger invariants")
    p_ver.add_argument("--file", default=str(DEFAULT_LEDGER))
    p_ver.set_defaults(func=cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
