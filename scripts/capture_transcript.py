#!/usr/bin/env python3
"""Capture and verify verbatim agent chat transcripts for Tryāvarta.

Supports:
1. Automated lifecycle hooks (`Stop`, `agentStop`, `preCompact`, `sessionEnd`)
   for Antigravity and GitHub Copilot (or any runtime passing `transcriptPath`).
2. Manual/CLI verbatim capture (`--import-file` or `--init-session` / `--append-turn`)
   for remote sandboxes or agents without a mounted `transcriptPath`.

Enforces fail-closed secret scanning before spooling or writing to
`transcripts/`. Automated lifecycle hooks spool verbatim captures under the
gitignored `.tryavarta/transcript-spool/` directory so active chat turns never
dirty tracked files (`UGT-TRV-019` Cycle 5). Run `--flush-spool` to promote
spooled captures atomically into `transcripts/` and rebuild derived artifacts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = REPO_ROOT / "transcripts" / "index.jsonl"
SESSIONS_DIR = REPO_ROOT / "transcripts" / "sessions"
SPOOL_DIR = REPO_ROOT / ".tryavarta" / "transcript-spool"

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("github_classic_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{30,}\b")),
    ("github_fine_grained_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai_like_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("basic_auth_header", re.compile(r"authorization:\s*basic\s+[A-Za-z0-9+/=]{12,}", re.I)),
    ("bearer_token", re.compile(r"\bbearer\s+[A-Za-z0-9._~+/=-]{24,}", re.I)),
)


def scan_for_secrets(text: str) -> list[str]:
    """Return names of any secret patterns found in text."""
    hits: list[str] = []
    for name, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            hits.append(name)
    return hits


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _load_index() -> list[dict[str, Any]]:
    if not INDEX_PATH.is_file():
        return []
    lines = [line for line in INDEX_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [json.loads(line) for line in lines]


def _save_index(records: list[dict[str, Any]]) -> None:
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with INDEX_PATH.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _next_session_id(records: list[dict[str, Any]], date_str: str) -> str:
    prefix = f"TRN-{date_str}-"
    max_seq = 0
    for rec in records:
        sid = rec.get("session_id", "")
        if sid.startswith(prefix):
            tail = sid[len(prefix) :]
            if tail.isdigit():
                max_seq = max(max_seq, int(tail))
    return f"{prefix}{max_seq + 1:03d}"


def _rebuild_world_graph() -> None:
    builder = REPO_ROOT / "scripts" / "build_world_graph.py"
    if builder.is_file():
        subprocess.run(
            [sys.executable, str(builder), "--write"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )


def _rebuild_agent_runs() -> None:
    builder = REPO_ROOT / "scripts" / "build_agent_runs.py"
    if builder.is_file():
        subprocess.run(
            [sys.executable, str(builder), "--write"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )


def _spool_key(conversation_id: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", conversation_id).strip(".-")[:48] or "session"
    digest = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()[:16]
    return f"{slug}-{digest}"


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _atomic_write_text(target: Path, text: str) -> None:
    _atomic_write_bytes(target, text.encode("utf-8"))


def spool_native_transcript(
    *,
    source_path: Path,
    agent_kind: str,
    runtime_surface: str,
    conversation_id: str,
    status: str = "completed",
    notes: str | None = None,
    event: str | None = None,
) -> dict[str, Any]:
    """Secret-scan and stage a native transcript in the gitignored spool directory."""
    raw_bytes = source_path.read_bytes()
    raw_text = raw_bytes.decode("utf-8", errors="replace")
    secret_hits = scan_for_secrets(raw_text)
    if secret_hits:
        raise ValueError(
            f"Refusing to archive transcript {source_path}: detected secret pattern(s): {', '.join(secret_hits)}"
        )

    digest = hashlib.sha256(raw_bytes).hexdigest()
    key = _spool_key(conversation_id)
    spool_jsonl = SPOOL_DIR / f"{key}.jsonl"
    spool_meta = SPOOL_DIR / f"{key}.meta.json"

    if spool_meta.is_file() and spool_jsonl.is_file():
        try:
            existing_meta = json.loads(spool_meta.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing_meta = None
        if isinstance(existing_meta, dict) and existing_meta.get("transcript_sha256") == digest:
            return existing_meta

    meta: dict[str, Any] = {
        "conversation_id": conversation_id,
        "agent_kind": agent_kind,
        "runtime_surface": runtime_surface,
        "status": status,
        "notes": notes,
        "event": event,
        "captured_at": _utc_now(),
        "transcript_sha256": digest,
        "spool_file": spool_jsonl.name,
    }
    _atomic_write_bytes(spool_jsonl, raw_bytes)
    _atomic_write_text(spool_meta, json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    return meta


def list_spool() -> list[dict[str, Any]]:
    if not SPOOL_DIR.is_dir():
        return []
    items: list[dict[str, Any]] = []
    for meta_path in sorted(SPOOL_DIR.glob("*.meta.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(meta, dict):
            items.append(meta)
    return items


def spool_has_conversation(conversation_id: str) -> bool:
    return any(item.get("conversation_id") == conversation_id for item in list_spool())


def upsert_native_transcript(
    *,
    source_path: Path,
    agent_kind: str,
    runtime_surface: str,
    conversation_id: str,
    status: str = "completed",
    notes: str | None = None,
    rebuild_graph: bool = True,
) -> dict[str, Any]:
    raw_bytes = source_path.read_bytes()
    raw_text = raw_bytes.decode("utf-8", errors="replace")
    secret_hits = scan_for_secrets(raw_text)
    if secret_hits:
        raise ValueError(
            f"Refusing to archive transcript {source_path}: detected secret pattern(s): {', '.join(secret_hits)}"
        )

    records = _load_index()
    now = _utc_now()
    existing = next((r for r in records if r.get("conversation_id") == conversation_id), None)
    if existing:
        session_id = existing["session_id"]
        rel_path = existing["transcript_path"]
        started_at = existing["started_at"]
        related_adrs = existing.get("related_adrs", [])
        related_ugt_ids = existing.get("related_ugt_ids", [])
        related_commits = existing.get("related_commits", [])
    else:
        date_str = now[:10]
        session_id = _next_session_id(records, date_str)
        rel_path = f"transcripts/sessions/{session_id}.jsonl"
        started_at = now
        related_adrs = []
        related_ugt_ids = []
        related_commits = []

    target_path = REPO_ROOT / rel_path
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(raw_bytes)
    digest = hashlib.sha256(raw_bytes).hexdigest()

    entry: dict[str, Any] = {
        "session_id": session_id,
        "agent_kind": agent_kind,
        "runtime_surface": runtime_surface,
        "conversation_id": conversation_id,
        "started_at": started_at,
        "updated_at": now,
        "capture_mode": "native_runtime_jsonl",
        "verbatim_scope": "full_runtime_events",
        "native_transcript_available": True,
        "transcript_path": rel_path,
        "transcript_sha256": digest,
        "status": status,
        "related_adrs": related_adrs,
        "related_ugt_ids": related_ugt_ids,
        "related_commits": related_commits,
    }
    if notes:
        entry["notes"] = notes

    if existing:
        records = [entry if r.get("session_id") == session_id else r for r in records]
    else:
        records.append(entry)
    _save_index(records)
    if rebuild_graph:
        _rebuild_world_graph()
    return entry


def flush_spool(*, rebuild_artifacts: bool = True) -> list[dict[str, Any]]:
    """Promote all spooled native transcripts into tracked transcripts/ atomically."""
    if not SPOOL_DIR.is_dir():
        return []

    records = _load_index()
    existing_by_conv = {r.get("conversation_id"): r for r in records}
    flushed: list[dict[str, Any]] = []
    mutated = False

    for meta_path in sorted(SPOOL_DIR.glob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        spool_file = meta.get("spool_file")
        if not isinstance(spool_file, str) or Path(spool_file).name != spool_file:
            raise ValueError(f"Invalid spool_file in {meta_path}: {spool_file!r}")
        jsonl_path = SPOOL_DIR / spool_file
        if not jsonl_path.is_file():
            raise ValueError(f"Spooled transcript missing for {meta_path}: {jsonl_path}")

        conv_id = str(meta["conversation_id"])
        actual_sha = sha256_file(jsonl_path)
        existing = existing_by_conv.get(conv_id)
        if existing and existing.get("transcript_sha256") == actual_sha:
            # Already persisted identically; drop redundant spool entry without churning index/graph.
            hits = scan_for_secrets(jsonl_path.read_text(encoding="utf-8", errors="replace"))
            if hits:
                raise ValueError(
                    f"Refusing to flush transcript {jsonl_path}: detected secret pattern(s): {', '.join(hits)}"
                )
            meta_path.unlink(missing_ok=True)
            jsonl_path.unlink(missing_ok=True)
            continue

        entry = upsert_native_transcript(
            source_path=jsonl_path,
            agent_kind=str(meta["agent_kind"]),
            runtime_surface=str(meta["runtime_surface"]),
            conversation_id=conv_id,
            status=str(meta.get("status") or "completed"),
            notes=meta.get("notes"),
            rebuild_graph=False,
        )
        existing_by_conv[conv_id] = entry
        flushed.append(entry)
        mutated = True
        meta_path.unlink(missing_ok=True)
        jsonl_path.unlink(missing_ok=True)

    if mutated and rebuild_artifacts:
        _rebuild_agent_runs()
        _rebuild_world_graph()
    return flushed


def _handle_hook(agent: str, event: str) -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        print("{}")
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print("{}")
        return 0

    transcript_raw = payload.get("transcriptPath") or payload.get("transcript_path")
    conversation_id = str(
        payload.get("conversationId")
        or payload.get("sessionId")
        or payload.get("session_id")
        or "unknown-session"
    )
    continuation_active = bool(payload.get("continuationActive") or payload.get("stop_hook_active"))
    termination_reason = str(payload.get("terminationReason") or "")

    # 1. If the runtime provides a readable transcript file on disk, secret-scan and spool it
    #    in the gitignored spool directory so active turns never dirty tracked files (UGT-TRV-019 C5).
    if isinstance(transcript_raw, str) and transcript_raw.strip():
        src = Path(transcript_raw)
        if src.is_file():
            runtime_surface = (
                "antigravity-local"
                if agent == "antigravity"
                else ("copilot-local-or-cloud" if agent == "copilot" else f"{agent}-runtime")
            )
            agent_kind = "github-copilot" if agent == "copilot" else agent
            try:
                spool_native_transcript(
                    source_path=src,
                    agent_kind=agent_kind,
                    runtime_surface=runtime_surface,
                    conversation_id=conversation_id,
                    status="completed",
                    notes=f"Auto-captured verbatim via {agent} {event} hook.",
                    event=event,
                )
            except ValueError as exc:
                # Secret detected: refuse archival and surface reason on Stop without crashing silently.
                if event in {"Stop", "agentStop"} and not continuation_active:
                    if agent == "antigravity":
                        print(json.dumps({"decision": "continue", "reason": str(exc)}))
                    else:
                        print(json.dumps({"decision": "block", "reason": str(exc)}))
                    return 0
            print("{}")
            return 0

    # 2. If native transcriptPath is absent (e.g., remote sandbox), check once on Stop/agentStop
    #    only when the working tree has dirty repo edits and the session isn't logged or spooled yet.
    if event in {"Stop", "agentStop"} and not continuation_active and termination_reason not in {"USER_CANCELED", "ERROR"}:
        git_dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        has_dirty = bool(git_dirty.stdout.strip())
        records = _load_index()
        session_logged = any(r.get("conversation_id") == conversation_id for r in records) or spool_has_conversation(
            conversation_id
        )
        if has_dirty and not session_logged:
            msg = (
                "Tryāvarta transcript gate: native transcriptPath is not mounted in this sandbox and "
                f"conversation '{conversation_id}' is not yet recorded in transcripts/index.jsonl. "
                "Record user messages verbatim under transcripts/sessions/ using honest "
                "in_session_summary (verbatim: false on summarized assistant replies) or "
                "in_session_verbatim only if assistant replies are copied word-for-word, update "
                "ADRs/UGT if applicable, and rebuild metrics/agent-runs.jsonl and world-graph/graph.json."
            )
            if agent == "antigravity":
                print(json.dumps({"decision": "continue", "reason": msg}))
            else:
                print(json.dumps({"decision": "block", "reason": msg}))
            return 0

    print("{}")
    return 0


def _handle_rehash(session_id: str) -> int:
    records = _load_index()
    updated = False
    for rec in records:
        if rec.get("session_id") == session_id:
            fpath = REPO_ROOT / rec["transcript_path"]
            if not fpath.is_file():
                raise SystemExit(f"Transcript file not found: {fpath}")
            hits = scan_for_secrets(fpath.read_text(encoding="utf-8", errors="replace"))
            if hits:
                raise SystemExit(f"Refusing rehash; secret pattern(s) detected: {', '.join(hits)}")
            rec["transcript_sha256"] = sha256_file(fpath)
            rec["updated_at"] = _utc_now()
            updated = True
            print(f"Updated {session_id} sha256={rec['transcript_sha256']}")
    if not updated:
        raise SystemExit(f"Session ID not found in {INDEX_PATH}: {session_id}")
    _save_index(records)
    _rebuild_world_graph()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture and verify verbatim agent chat transcripts.")
    parser.add_argument("--agent", choices=("antigravity", "copilot", "other"), help="Hook runtime agent.")
    parser.add_argument("--event", default="Stop", help="Lifecycle hook event name.")
    parser.add_argument("--import-file", type=Path, help="Import a raw transcript JSONL file manually.")
    parser.add_argument(
        "--agent-kind",
        choices=("antigravity", "github-copilot", "claude-code", "codex", "gemini-cli", "cursor", "other"),
        default="other",
    )
    parser.add_argument("--runtime-surface", default="cli")
    parser.add_argument("--conversation-id", default="")
    parser.add_argument("--rehash", metavar="SESSION_ID", help="Recompute transcript_sha256 for an existing session.")
    parser.add_argument(
        "--flush-spool",
        action="store_true",
        help="Promote spooled hook captures from .tryavarta/transcript-spool/ into tracked transcripts/ and rebuild derived artifacts.",
    )
    parser.add_argument(
        "--spool-status",
        action="store_true",
        help="Print pending spooled hook captures without modifying tracked files.",
    )
    args = parser.parse_args()

    if args.spool_status:
        print(json.dumps(list_spool(), indent=2))
        return 0

    if args.flush_spool:
        flushed = flush_spool(rebuild_artifacts=True)
        print(json.dumps({"flushed": len(flushed), "sessions": [e["session_id"] for e in flushed]}, indent=2))
        return 0

    if args.rehash:
        return _handle_rehash(args.rehash)

    if args.import_file:
        if not args.conversation_id:
            raise SystemExit("--conversation-id is required with --import-file")
        entry = upsert_native_transcript(
            source_path=args.import_file,
            agent_kind=args.agent_kind,
            runtime_surface=args.runtime_surface,
            conversation_id=args.conversation_id,
            notes="Imported via scripts/capture_transcript.py CLI.",
        )
        print(json.dumps(entry, indent=2))
        return 0

    if args.agent:
        return _handle_hook(args.agent, args.event)

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
