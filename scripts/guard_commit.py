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

from check_commit_msg import DRIFT_OR_FIX_RE, validate_commit_message  # noqa: E402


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
    """Split shell command into unquoted segments across &&, ||, ;, |, newlines, and subshell parens."""
    segments: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    i = 0
    n = len(command)
    while i < n:
        ch = command[i]
        if ch == "\\" and not in_single and i + 1 < n:
            buf.append(ch)
            buf.append(command[i + 1])
            i += 2
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            i += 1
            continue
        if not in_single and not in_double:
            if command.startswith(("&&", "||"), i):
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf.clear()
                i += 2
                continue
            if ch in {";", "|", "\n", "(", ")"}:
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf.clear()
                i += 1
                continue
        buf.append(ch)
        i += 1
    seg = "".join(buf).strip()
    if seg:
        segments.append(seg)
    return segments


_GIT_GLOBAL_VALUE_FLAGS = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--config-env",
    "--exec-path",
}
_COMMIT_LONG_VALUE_FLAGS = {
    "--message",
    "--file",
    "--reuse-message",
    "--reedit-message",
    "--fixup",
    "--squash",
    "--author",
    "--date",
    "--cleanup",
    "--untracked-files",
    "--pathspec-from-file",
    "--trailer",
    "--template",
    "--gpg-sign",
}
_COMMIT_SHORT_VALUE_CHARS = {"m", "F", "C", "c", "S", "u", "t"}


def _parse_commit_segment(seg: str) -> tuple[list[str], str | None] | None:
    try:
        tokens = shlex.split(seg, posix=True)
    except ValueError:
        if re.search(r"(?:^|\s)(?:\S*/)?git\b.*\bcommit\b", seg):
            return ["git", "commit"], "Tryāvarta dogfooding rule: malformed shell quoting around git commit is blocked."
        return None
    if not tokens:
        return None

    env_hooks_bypass = False
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in {"env", "command", "exec", "nohup", "time"}:
            i += 1
            if tok == "env":
                while i < len(tokens) and tokens[i].startswith("-"):
                    if tokens[i] in {"-u", "-C", "--unset", "--chdir"} and i + 1 < len(tokens):
                        i += 2
                    else:
                        i += 1
            continue
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tok):
            if "hookspath" in tok.lower():
                env_hooks_bypass = True
            i += 1
            continue
        break

    if i >= len(tokens) or Path(tokens[i].lstrip("\\")).name != "git":
        return None

    hooks_override = env_hooks_bypass
    j = i + 1
    subcmd: str | None = None
    while j < len(tokens):
        tok = tokens[j]
        if tok in _GIT_GLOBAL_VALUE_FLAGS:
            if tok in {"-c", "--config-env"} and j + 1 < len(tokens):
                if "core.hookspath" in tokens[j + 1].lower():
                    hooks_override = True
            j += 2
            continue
        if tok.startswith(("-C", "-c")) and len(tok) > 2:
            if tok.startswith("-c") and "core.hookspath" in tok[2:].lower():
                hooks_override = True
            j += 1
            continue
        if tok.startswith("--") and "=" in tok:
            if tok.startswith("--config-env=") and "core.hookspath" in tok.lower():
                hooks_override = True
            j += 1
            continue
        if tok.startswith("-"):
            j += 1
            continue
        subcmd = tok
        j += 1
        break

    if subcmd != "commit":
        return None

    commit_tokens = tokens[j:]
    if hooks_override:
        return commit_tokens, (
            "Tryāvarta dogfooding rule: overriding core.hooksPath on git commit is blocked. "
            "Fix the underlying check or upsert the gap into ugt/ledger.jsonl."
        )
    return commit_tokens, None


def _has_no_verify_flag(commit_tokens: list[str]) -> bool:
    i = 0
    while i < len(commit_tokens):
        tok = commit_tokens[i]
        if tok == "--":
            break
        if tok == "--no-verify":
            return True
        if tok in _COMMIT_LONG_VALUE_FLAGS:
            i += 2
            continue
        if tok.startswith("--") and "=" in tok:
            i += 1
            continue
        if tok.startswith("-") and not tok.startswith("--") and len(tok) > 1:
            consumed_next = False
            for idx_c, ch in enumerate(tok[1:]):
                if ch == "n":
                    return True
                if ch in _COMMIT_SHORT_VALUE_CHARS:
                    if idx_c == len(tok[1:]) - 1:
                        consumed_next = True
                    break
            i += 2 if consumed_next else 1
            continue
        i += 1
    return False


def _find_git_commit_tokens(command: str) -> tuple[list[str], str | None] | None:
    invocations: list[tuple[list[str], str | None]] = []
    for seg in _split_shell_segments(command):
        parsed = _parse_commit_segment(seg)
        if parsed is not None:
            invocations.append(parsed)
    if not invocations:
        return None
    for ctoks, err in invocations:
        if err is not None:
            return ctoks, err
        if _has_no_verify_flag(ctoks):
            return ctoks, (
                "Tryāvarta dogfooding rule: --no-verify (-n) is blocked. "
                "Fix the underlying check or upsert the gap into ugt/ledger.jsonl."
            )
    merged: list[str] = []
    for ctoks, _ in invocations:
        merged.extend(ctoks)
    return merged, None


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
        if tok.startswith("-") and not tok.startswith("--") and "m" in tok[1:] and not tok.startswith("-F"):
            m_pos = tok.index("m")
            if m_pos < len(tok) - 1:
                messages.append(tok[m_pos + 1 :])
                i += 1
                continue
            if i + 1 < len(tokens):
                messages.append(tokens[i + 1])
                i += 2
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

    found = _find_git_commit_tokens(command)
    if found is None:
        return _emit(args.agent, None)
    tokens, bypass_err = found
    if bypass_err is not None:
        return _emit(args.agent, bypass_err)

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
        ledger_dirty = st.returncode == 0 and bool(st.stdout.strip())
        if ledger_dirty and not re.search(r"UGT-TRV-\d{3,}", msg):
            return _emit(
                args.agent,
                "Tryāvarta Rule 7: ugt/ledger.jsonl is modified; cite the updated UGT-TRV-XXX ID(s) in the commit message.",
            )
        capa_touched = _ledger_diff_touches_capa() if ledger_dirty else False
        drift_err = _check_drift_commit_updates_ledger(msg, ledger_dirty=ledger_dirty, capa_touched=capa_touched)
        if drift_err:
            return _emit(args.agent, drift_err)

    for script_name in ("scripts/build_metrics.py", "scripts/build_agent_runs.py"):
        mres = subprocess.run(
            [sys.executable, str(REPO_ROOT / script_name), "--check", "--strict-exact"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if mres.returncode != 0:
            mdetail = (mres.stderr or mres.stdout).strip().splitlines()[-1:] or ["exact metrics drift"]
            return _emit(
                args.agent,
                f"Tryāvarta UGT-TRV-019 PA: {mdetail[0]}. "
                "Run `python3 scripts/build_metrics.py --write && python3 scripts/build_agent_runs.py --write && python3 scripts/build_world_graph.py --write` "
                "and stage all derived artifacts atomically before committing.",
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

    hist_err = _check_reopen_preserves_capa_history()
    if hist_err:
        return _emit(args.agent, hist_err)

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
    head_show = subprocess.run(
        ["git", "show", "HEAD:ugt/ledger.jsonl"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    head_ids = (
        {json.loads(l)["id"] for l in head_show.stdout.splitlines() if l.strip()}
        if head_show.returncode == 0
        else set()
    )
    added_records: list[dict[str, Any]] = []
    for line in diff.stdout.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            try:
                rec = json.loads(line[1:])
                if rec["id"] not in head_ids:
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
    for new_rec in added_records:
        new_toks = set(new_rec.get("sub_type", "").lower().split("_")) - {"", "and", "or", "the", "of", "in", "to"}
        if not new_toks:
            continue
        for old_rec in existing:
            if old_rec["id"] == new_rec["id"]:
                continue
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


def _ledger_diff_touches_capa() -> bool:
    """Return True iff ugt/ledger.jsonl diff adds a new defect/CAPA record or mutates capa/capa_history."""
    head_show = subprocess.run(
        ["git", "show", "HEAD:ugt/ledger.jsonl"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if head_show.returncode != 0:
        return True
    head_by_id = {
        rec["id"]: rec
        for line in head_show.stdout.splitlines()
        if line.strip()
        for rec in (json.loads(line),)
    }
    cur_path = REPO_ROOT / "ugt/ledger.jsonl"
    if not cur_path.is_file():
        return False
    for line in cur_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        cur = json.loads(line)
        rid = cur.get("id")
        old = head_by_id.get(rid)
        if old is None:
            if cur.get("capa"):
                return True
            continue
        if cur.get("capa") != old.get("capa"):
            return True
        if (cur.get("capa_history") or []) != (old.get("capa_history") or []):
            return True
    return False


def _check_drift_commit_updates_ledger(
    commit_msg: str,
    *,
    ledger_dirty: bool,
    capa_touched: bool | None = None,
) -> str | None:
    """UGT-TRV-018 Cycle 3 PA: a drift/fix/sync commit without [no-ugt]/[chore] must mutate capa/capa_history."""
    effective_capa = ledger_dirty if capa_touched is None else capa_touched
    lines = [line.rstrip() for line in commit_msg.splitlines() if not line.lstrip().startswith("#")]
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return None
    subject = lines[0].strip()
    if not DRIFT_OR_FIX_RE.search(subject):
        return None
    if re.search(r"\[(no-ugt|chore)\]", commit_msg, re.IGNORECASE):
        return None
    if not ledger_dirty:
        return (
            "Tryāvarta Rule 7 / UGT-TRV-018 PA: drift/fix/sync commit cites no waiver ([no-ugt]/[chore]) "
            "and does not modify ugt/ledger.jsonl. Reopen the matching UGT record in place with CAPA "
            "(do not merely cite an unrelated/closed UGT-TRV-XXX ID in the commit body)."
        )
    if not effective_capa:
        return (
            "Tryāvarta Rule 7 / UGT-TRV-018 PA: drift/fix/sync commit modified ugt/ledger.jsonl without "
            "updating `capa` or `capa_history` (editing `remaining_assumptions` on an unrelated/external_inspiration "
            "record does not trigger CAPA). Reopen the matching defect UGT in place with CAPA + `capa_history`."
        )
    return None


def _check_reopen_preserves_capa_history() -> str | None:
    """Prevent overwriting a promoted UGT record's prior CAPA cycle without appending it to capa_history."""
    head_show = subprocess.run(
        ["git", "show", "HEAD:ugt/ledger.jsonl"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if head_show.returncode != 0:
        return None
    head_by_id = {
        rec["id"]: rec
        for line in head_show.stdout.splitlines()
        if line.strip()
        for rec in (json.loads(line),)
    }
    cur_path = REPO_ROOT / "ugt/ledger.jsonl"
    if not cur_path.is_file():
        return None
    for line in cur_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        cur = json.loads(line)
        rid = cur.get("id")
        old = head_by_id.get(rid)
        if not old or old.get("status") != "promoted":
            continue
        old_trig = ((old.get("capa") or {}).get("rca") or {}).get("proximate_trigger")
        cur_trig = ((cur.get("capa") or {}).get("rca") or {}).get("proximate_trigger")
        old_hashes = old.get("evidence_hashes") or {}
        cur_hashes = cur.get("evidence_hashes") or {}
        reopened = cur.get("status") != "promoted"
        trigger_replaced = old_trig is not None and cur_trig != old_trig
        hashes_changed = bool(old_hashes) and cur_hashes != old_hashes
        if reopened or trigger_replaced or hashes_changed:
            old_hist = old.get("capa_history") or []
            cur_hist = cur.get("capa_history") or []
            if len(cur_hist) <= len(old_hist):
                reason = (
                    "mutated `evidence_hashes`"
                    if hashes_changed and not (reopened or trigger_replaced)
                    else "was reopened or had its CAPA RCA replaced"
                )
                return (
                    f"Tryāvarta capa_history PA: promoted {rid} {reason} "
                    f"without appending the prior cycle to `capa_history` (was {len(old_hist)}, got {len(cur_hist)}). "
                    "Preserve the previous RCA/CA/PA/VoE/attestation_ref in `capa_history` before overwriting `capa` or re-pinning hashes."
                )
    return None


if __name__ == "__main__":
    sys.exit(main())
