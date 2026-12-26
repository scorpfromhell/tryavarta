#!/usr/bin/env python3
"""Contract & subprocess CLI oracle for scripts/session_context.py (UGT-TRV-029 / ADR-0020).

Usage:
  python3 tests/exp_k_session_context_contract.py [--target <path>] [--json] [--strict]
"""

from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TARGET = REPO_ROOT / "scripts" / "session_context.py"

REQUIRED_MARKERS = (
    "transcripts/sessions/",
    "transcripts/index.jsonl",
    "capture_transcript.py",
    "adrs/ADR-XXXX",
    "ugt/ledger.jsonl",
    "honest_absence_flag",
    "attestation_ref",
    "build_world_graph.py --write",
    "verify_repo.py",
    "--no-verify",
    "checkout@v7",
    "git fetch --unshallow --tags origin",
    "git fetch --tags origin",
    "--check-remote-tags",
    "UGT-TRV-006",
    "UGT-TRV-014",
)


def _make_git_shim(bin_dir: Path, body: str) -> None:
    shim = bin_dir / "git"
    shim.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    shim.chmod(shim.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def _run_hook(
    target: Path,
    args: list[str],
    *,
    stdin_text: str = "",
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    run_env = os.environ.copy() if env is None else env.copy()
    return subprocess.run(
        [sys.executable, str(target), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd) if cwd is not None else None,
        env=run_env,
        timeout=10,
        check=False,
    )


def _extract_antigravity_message(payload: Any) -> str:
    assert isinstance(payload, dict), f"expected JSON object, got {type(payload).__name__}"
    assert set(payload.keys()) == {"injectSteps"}, (
        f"unexpected antigravity top-level keys: {sorted(payload.keys())}"
    )
    steps = payload["injectSteps"]
    assert isinstance(steps, list) and len(steps) == 1, "injectSteps must be a 1-item list"
    step = steps[0]
    assert isinstance(step, dict) and set(step.keys()) == {"systemMessage"}, (
        f"unexpected step keys: {step!r}"
    )
    inner = step["systemMessage"]
    assert isinstance(inner, dict) and set(inner.keys()) == {"systemMessage"}, (
        f"unexpected systemMessage keys: {inner!r}"
    )
    msg = inner["systemMessage"]
    assert isinstance(msg, str) and msg.strip(), "systemMessage text must be a non-empty string"
    return msg


def _extract_copilot_message(payload: Any) -> str:
    assert isinstance(payload, dict), f"expected JSON object, got {type(payload).__name__}"
    assert set(payload.keys()) == {"additionalContext"}, (
        f"unexpected copilot top-level keys: {sorted(payload.keys())}"
    )
    msg = payload["additionalContext"]
    assert isinstance(msg, str) and msg.strip(), "additionalContext must be a non-empty string"
    return msg


def _check_markers(msg: str) -> None:
    missing = [m for m in REQUIRED_MARKERS if m not in msg]
    assert not missing, f"missing required reminder marker(s): {missing}"


def _has_shallow_warning(msg: str) -> bool:
    return "shallow" in msg.lower() and "warning" in msg.lower()


def _shallow_warning_precedes_rules(msg: str) -> bool:
    low = msg.lower()
    w_idx = low.find("warning")
    t_idx = low.find("tryāvarta")
    return w_idx != -1 and (t_idx == -1 or w_idx < t_idx)


def run_suite(target: Path) -> dict[str, Any]:
    results: list[dict[str, Any]] = []

    def record(name: str, fn) -> None:
        try:
            fn()
            results.append({"name": name, "passed": True, "error": None})
        except Exception as exc:
            results.append({"name": name, "passed": False, "error": f"{type(exc).__name__}: {exc}"})

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo_dir = tmp_path / "repo"
        repo_dir.mkdir()

        shallow_bin = tmp_path / "bin_shallow"
        shallow_bin.mkdir()
        _make_git_shim(
            shallow_bin,
            f'if [ "$(pwd -P)" = "{repo_dir.resolve()}" ]; then echo true; else echo false; fi',
        )

        full_bin = tmp_path / "bin_full"
        full_bin.mkdir()
        _make_git_shim(full_bin, "echo false")

        err_bin = tmp_path / "bin_err"
        err_bin.mkdir()
        _make_git_shim(err_bin, "exit 128")

        base_env = os.environ.copy()
        full_env = {**base_env, "PATH": f"{full_bin}:{base_env.get('PATH', '')}"}
        shallow_env = {**base_env, "PATH": f"{shallow_bin}:{base_env.get('PATH', '')}"}
        err_env = {**base_env, "PATH": f"{err_bin}:{base_env.get('PATH', '')}"}
        no_git_env = {k: v for k, v in base_env.items() if k != "PATH"}
        no_git_env["PATH"] = ""
        ascii_env = {**full_env, "LC_ALL": "C", "LANG": "C", "PYTHONIOENCODING": "ascii"}

        def t_antigravity_envelope() -> None:
            cp = _run_hook(target, ["--agent", "antigravity"], cwd=repo_dir, env=full_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _extract_antigravity_message(json.loads(cp.stdout))

        def t_copilot_envelope() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=full_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _extract_copilot_message(json.loads(cp.stdout))

        def t_missing_agent_exits_2() -> None:
            cp = _run_hook(target, [], cwd=repo_dir, env=full_env)
            assert cp.returncode == 2, f"expected rc=2, got {cp.returncode}"

        def t_invalid_agent_exits_2() -> None:
            cp = _run_hook(target, ["--agent", "claude"], cwd=repo_dir, env=full_env)
            assert cp.returncode == 2, f"expected rc=2, got {cp.returncode}"

        def t_non_json_stdin() -> None:
            cp = _run_hook(
                target,
                ["--agent", "copilot"],
                stdin_text="not-json-payload\n",
                cwd=repo_dir,
                env=full_env,
            )
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _extract_copilot_message(json.loads(cp.stdout))

        def t_json_object_stdin() -> None:
            cp = _run_hook(
                target,
                ["--agent", "antigravity"],
                stdin_text='{"event": "SessionStart", "sessionId": "abc"}',
                cwd=repo_dir,
                env=full_env,
            )
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _extract_antigravity_message(json.loads(cp.stdout))

        def t_reminder_markers_antigravity() -> None:
            cp = _run_hook(target, ["--agent", "antigravity"], cwd=repo_dir, env=full_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _check_markers(_extract_antigravity_message(json.loads(cp.stdout)))

        def t_reminder_markers_copilot() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=full_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _check_markers(_extract_copilot_message(json.loads(cp.stdout)))

        def t_shallow_repo_warns_prefix() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=shallow_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            msg = _extract_copilot_message(json.loads(cp.stdout))
            assert _has_shallow_warning(msg), f"expected shallow warning in: {msg!r}"
            assert "git fetch --unshallow --tags origin" in msg, "missing unshallow command"
            assert _shallow_warning_precedes_rules(msg), (
                f"expected shallow warning before main rules message: {msg!r}"
            )

        def t_non_shallow_no_warning() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=full_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            msg = _extract_copilot_message(json.loads(cp.stdout))
            assert not _has_shallow_warning(msg), f"unexpected shallow warning: {msg!r}"

        def t_git_error_fails_gracefully() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=err_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            msg = _extract_copilot_message(json.loads(cp.stdout))
            assert not _has_shallow_warning(msg), f"unexpected shallow warning on git error: {msg!r}"

        def t_git_missing_fails_gracefully() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=no_git_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            msg = _extract_copilot_message(json.loads(cp.stdout))
            assert not _has_shallow_warning(msg), f"unexpected shallow warning without git: {msg!r}"

        def t_ascii_locale_safe() -> None:
            cp = _run_hook(target, ["--agent", "copilot"], cwd=repo_dir, env=ascii_env)
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            msg = _extract_copilot_message(json.loads(cp.stdout))
            assert "Tryāvarta" in msg, f"expected Tryāvarta branding after JSON decode: {msg!r}"

        def t_invalid_payload_cwd_ignored() -> None:
            cp = _run_hook(
                target,
                ["--agent", "copilot"],
                stdin_text='{"cwd": "/nonexistent/tryavarta-missing-dir"}',
                cwd=repo_dir,
                env=full_env,
            )
            assert cp.returncode == 0, f"rc={cp.returncode}, stderr={cp.stderr!r}"
            _extract_copilot_message(json.loads(cp.stdout))

        record("antigravity_envelope", t_antigravity_envelope)
        record("copilot_envelope", t_copilot_envelope)
        record("missing_agent_exits_2", t_missing_agent_exits_2)
        record("invalid_agent_exits_2", t_invalid_agent_exits_2)
        record("non_json_stdin", t_non_json_stdin)
        record("json_object_stdin", t_json_object_stdin)
        record("reminder_markers_antigravity", t_reminder_markers_antigravity)
        record("reminder_markers_copilot", t_reminder_markers_copilot)
        record("shallow_repo_warns_prefix", t_shallow_repo_warns_prefix)
        record("non_shallow_no_warning", t_non_shallow_no_warning)
        record("git_error_fails_gracefully", t_git_error_fails_gracefully)
        record("git_missing_fails_gracefully", t_git_missing_fails_gracefully)
        record("ascii_locale_safe", t_ascii_locale_safe)
        record("invalid_payload_cwd_ignored", t_invalid_payload_cwd_ignored)

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    return {
        "target": str(target),
        "passed": passed,
        "total": total,
        "all_passed": passed == total,
        "checks": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    report = run_suite(args.target.resolve())
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"exp_k_session_context_contract: {report['passed']}/{report['total']} passed "
            f"(target={report['target']})"
        )
        for c in report["checks"]:
            status = "PASS" if c["passed"] else "FAIL"
            detail = f" — {c['error']}" if c["error"] else ""
            print(f"  [{status}] {c['name']}{detail}")

    if args.strict and not report["all_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
