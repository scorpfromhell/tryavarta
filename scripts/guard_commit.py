#!/usr/bin/env python3
"""PreToolUse / preToolUse guard hook for Antigravity and GitHub Copilot.

Enforces Tryāvarta dogfooding controls deterministically before `git commit`:
1. Blocks `--no-verify` bypass attempts.
2. Validates inline `-m` / `-F` commit messages are detailed.
3. Runs `scripts/verify_repo.py` so broken schemas, UGT ledger duplicates,
   or explainer drift are caught before a commit is created.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from check_commit_msg import validate_commit_message  # noqa: E402


def _emit(agent: str, deny_reason: str | None) -> int:
    if deny_reason is None:
        if agent == "antigravity":
            print(json.dumps({"decision": "allow"}))
        else:
            print(json.dumps({"permissionDecision": "allow"}))
        return 0

    if agent == "antigravity":
        print(json.dumps({"decision": "deny", "reason": deny_reason}))
    else:
        print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": deny_reason}))
    return 0


def _extract_command(payload: dict[str, Any], agent: str) -> str | None:
    if agent == "antigravity":
        tool_call = payload.get("toolCall") or {}
        if tool_call.get("name") != "run_command":
            return None
        args = tool_call.get("args") or {}
        cmd = args.get("CommandLine")
        return cmd if isinstance(cmd, str) else None

    # GitHub Copilot supports camelCase (toolName/toolArgs) and VS Code snake_case (tool_name/tool_input).
    tool_name = str(payload.get("toolName") or payload.get("tool_name") or "").lower()
    if tool_name not in {"bash", "powershell", "shell", "run_command"}:
        return None
    raw_args = payload.get("toolArgs") if "toolArgs" in payload else payload.get("tool_input")
    if isinstance(raw_args, str):
        try:
            raw_args = json.loads(raw_args)
        except json.JSONDecodeError:
            return raw_args
    if isinstance(raw_args, dict):
        for key in ("command", "cmd", "CommandLine"):
            val = raw_args.get(key)
            if isinstance(val, str):
                return val
    return None


def _split_shell_segments(command: str) -> list[str]:
    # Split on &&, ||, ;, or newlines outside quotes (simple best-effort guard).
    return [seg.strip() for seg in re.split(r"(?:&&|\|\||;|\n)", command) if seg.strip()]


def _find_git_commit_tokens(command: str) -> list[str] | None:
    # Handle quoted multiline -m messages cleanly by checking the command segment starting with git.
    heredoc_match = re.search(r"\bgit\b(?:\s+-C\s+\S+)?\s+commit\b", command)
    if not heredoc_match:
        return None
    # Try segment-level parsing first to avoid matching `echo "git commit"`.
    for seg in _split_shell_segments(command):
        if seg.startswith(("git ", "git\t")) or re.match(r"^git\s+-C\s+", seg):
            if re.search(r"\bcommit\b", seg):
                break
    else:
        return None

    # Parse full command from the `git` commit invocation if it spans newlines inside quotes.
    sub = command[heredoc_match.start() :]
    try:
        tokens = shlex.split(sub, posix=True)
    except ValueError:
        return ["git", "commit"]
    # Stop at the next shell chaining operator token if shlex kept it separate.
    out: list[str] = []
    for tok in tokens:
        if tok in {"&&", "||", ";", "|"}:
            break
        out.append(tok)
    return out


def _extract_commit_message(tokens: list[str]) -> str | None:
    messages: list[str] = []
    msg_file: str | None = None
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in {"-m", "--message"} and i + 1 < len(tokens):
            messages.append(tokens[i + 1])
            i += 2
            continue
        if tok.startswith("--message="):
            messages.append(tok.split("=", 1)[1])
            i += 1
            continue
        if tok.startswith("-m") and len(tok) > 2:
            messages.append(tok[2:])
            i += 1
            continue
        if tok in {"-F", "--file"} and i + 1 < len(tokens):
            msg_file = tokens[i + 1]
            i += 2
            continue
        if tok.startswith("--file="):
            msg_file = tok.split("=", 1)[1]
            i += 1
            continue
        i += 1

    if msg_file and msg_file != "-":
        p = Path(msg_file)
        if not p.is_absolute():
            p = REPO_ROOT / p
        if p.is_file():
            return p.read_text(encoding="utf-8")
    if messages:
        return "\n\n".join(messages)
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("antigravity", "copilot"), required=True)
    args = parser.parse_args()

    raw = sys.stdin.read().strip()
    if not raw:
        return _emit(args.agent, None)

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return _emit(args.agent, None)

    command = _extract_command(payload, args.agent)
    if not command:
        return _emit(args.agent, None)

    # Ignore heredoc/command-substitution ambiguity after checking commit tokens.
    tokens = _find_git_commit_tokens(command)
    if tokens is None:
        return _emit(args.agent, None)

    if "--no-verify" in tokens or re.search(r"(^|\s)-n(\s|$)", " ".join(tokens)):
        return _emit(
            args.agent,
            "Tryāvarta dogfooding rule: --no-verify (-n) is blocked. "
            "Fix the underlying check or upsert the gap into ugt/ledger.jsonl.",
        )

    msg = _extract_commit_message(tokens)
    if msg is not None and "$(" not in msg:
        msg_err = validate_commit_message(msg)
        if msg_err:
            return _emit(args.agent, f"Tryāvarta commit rule: {msg_err}")
        st = subprocess.run(
            ["git", "status", "--porcelain", "ugt/ledger.jsonl"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        if st.returncode == 0 and st.stdout.strip() and not re.search(r"UGT-TRV-\d{3,}", msg):
            return _emit(
                args.agent,
                "Tryāvarta Rule 7: ugt/ledger.jsonl is modified; cite the updated UGT-TRV-XXX ID(s) in the commit message.",
            )

    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/verify_repo.py")],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()[-1:] or ["verification failed"]
        return _emit(
            args.agent,
            f"Tryāvarta verification gate failed before commit: {detail[0]}. "
            "Run `python3 scripts/build_world_graph.py --write && python3 scripts/verify_repo.py`, "
            "verify transcripts/ADRs/UGT links, and upsert any recurring gap into ugt/ledger.jsonl.",
        )

    unstaged = subprocess.run(
        [
            "git",
            "diff",
            "--name-only",
            "--",
            "world-graph/graph.json",
            "metrics/change-events.jsonl",
            "metrics/agent-runs.jsonl",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if unstaged.returncode == 0 and unstaged.stdout.strip():
        dirty = ", ".join(unstaged.stdout.strip().splitlines())
        return _emit(
            args.agent,
            f"Tryāvarta UGT-TRV-019 PA: derived artifact(s) have unstaged changes ({dirty}). "
            "Stage them together with your commit so CI does not see partial drift.",
        )

    sib_err = _check_sibling_ugt_upsert(msg or "")
    if sib_err:
        return _emit(args.agent, sib_err)

    return _emit(args.agent, None)


def _check_sibling_ugt_upsert(commit_msg: str) -> str | None:
    """UGT-TRV-021 PA: warn/block if a newly appended UGT sub_type closely overlaps an existing UGT."""
    if "[new-ugt-distinct]" in commit_msg.lower():
        return None
    diff = subprocess.run(
        ["git", "diff", "-U0", "HEAD", "--", "ugt/ledger.jsonl"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if diff.returncode != 0 or not diff.stdout.strip():
        return None
    added_ids: set[str] = set()
    added_records: list[dict[str, Any]] = []
    for line in diff.stdout.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            try:
                rec = json.loads(line[1:])
                added_ids.add(rec["id"])
                added_records.append(rec)
            except (json.JSONDecodeError, KeyError):
                continue
    if not added_records:
        return None
    existing = [
        json.loads(l)
        for l in (REPO_ROOT / "ugt/ledger.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    prior = [r for r in existing if r["id"] not in added_ids]
    for new_rec in added_records:
        new_toks = set(new_rec.get("sub_type", "").lower().split("_")) - {"", "and", "or", "the", "of", "in", "to"}
        if not new_toks:
            continue
        for old_rec in prior:
            old_toks = set(old_rec.get("sub_type", "").lower().split("_")) - {"", "and", "or", "the", "of", "in", "to"}
            if not old_toks:
                continue
            jaccard = len(new_toks & old_toks) / len(new_toks | old_toks)
            if jaccard >= 0.5:
                return (
                    f"Tryāvarta UGT-TRV-021 PA: new {new_rec['id']} ({new_rec.get('sub_type')}) closely overlaps "
                    f"existing {old_rec['id']} ({old_rec.get('sub_type')}, Jaccard={jaccard:.2f}). "
                    "Update the existing UGT record in place instead, or add [new-ugt-distinct] to the commit message."
                )
    return None


if __name__ == "__main__":
    sys.exit(main())
