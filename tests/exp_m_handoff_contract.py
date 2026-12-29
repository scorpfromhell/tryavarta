#!/usr/bin/env python3
"""Contract & red-team suite for multi-agent WIP handoff ledger (ADR-0022 / UGT-TRV-031 / REQ-042).

Usage:
  python3 tests/exp_m_handoff_contract.py [--strict]
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas/handoff-record.schema.json"
LIVE_LEDGER = REPO_ROOT / "handoff/active.jsonl"
HANDOFF_CLI = REPO_ROOT / "scripts/handoff.py"
SESSION_HOOK = REPO_ROOT / "scripts/session_context.py"


def _base_record(**overrides: Any) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "id": "HND-901",
        "title": "Sample handoff item for contract testing",
        "branch": "feat/sample-handoff",
        "pr": 99,
        "status": "claimable",
        "holder": None,
        "expires_utc": None,
        "completed_steps": ["Checkpointed ADR and REQ"],
        "next_steps": ["Implement and verify"],
        "verify_cmd": "python3 scripts/verify_repo.py",
        "open_ugts": [],
        "open_adrs": [],
        "open_reqs": [],
        "last_ci_run": None,
        "last_commit": None,
        "session_ids": [],
        "notes": "Synthetic test fixture.",
        "updated_at": "2026-12-29T06:00:00Z",
    }
    rec.update(overrides)
    return rec


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HANDOFF_CLI), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )


def _run_hook(agent: str, cwd: Path, extra_env: dict[str, str] | None = None) -> tuple[dict[str, Any], str]:
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    env["PYTHONIOENCODING"] = "ascii"
    if extra_env:
        env.update(extra_env)
    res = subprocess.run(
        [sys.executable, str(SESSION_HOOK), "--agent", agent],
        cwd=cwd,
        input="{}",
        capture_output=True,
        text=True,
        env=env,
    )
    assert res.returncode == 0, f"session_context.py exited {res.returncode}: {res.stderr}"
    payload = json.loads(res.stdout)
    if agent == "antigravity":
        assert list(payload.keys()) == ["injectSteps"]
        msg = payload["injectSteps"][0]["systemMessage"]["systemMessage"]
    else:
        assert list(payload.keys()) == ["additionalContext"]
        msg = payload["additionalContext"]
    # Verify stdout itself is pure ASCII (ensure_ascii=True contract).
    res.stdout.encode("ascii")
    return payload, msg


def run_suite(strict: bool = False) -> tuple[int, int]:
    checks: list[tuple[str, Any]] = []
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    validator = None
    try:
        from jsonschema import Draft202012Validator

        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
    except ImportError:
        if strict:
            raise AssertionError("jsonschema is required under --strict")

    def schema_rejects(rec: dict[str, Any]) -> bool:
        if validator is None:
            return True
        try:
            validator.validate(rec)
            return False
        except Exception:
            return True

    def check_live_ledger() -> None:
        assert LIVE_LEDGER.is_file(), "handoff/active.jsonl missing"
        rows = [json.loads(line) for line in LIVE_LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(rows) >= 1, "handoff/active.jsonl must contain at least HND-001"
        if validator is not None:
            for r in rows:
                validator.validate(r)
        res = _run_cli(["verify", "--file", str(LIVE_LEDGER)])
        assert res.returncode == 0, res.stderr

    checks.append(("live_ledger_valid", check_live_ledger))

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)

        def check_schema_and_verify_negatives() -> None:
            bad_cases = {
                "ownerless_claimed": _base_record(status="claimed", holder=None, expires_utc="2026-12-30T00:00:00Z"),
                "unbounded_claimed": _base_record(status="claimed", holder="agent-a", expires_utc=None),
                "claimable_with_holder": _base_record(status="claimable", holder="agent-a", expires_utc=None),
                "claimable_with_expiry": _base_record(status="claimable", holder=None, expires_utc="2026-12-30T00:00:00Z"),
                "bad_utc_missing_z": _base_record(updated_at="2026-12-29T06:00:00"),
                "short_commit_hash": _base_record(last_commit="deadbeef"),
            }
            for name, rec in bad_cases.items():
                if name != "bad_utc_missing_z":
                    assert schema_rejects(rec), f"Schema failed to reject {name}"
                else:
                    assert schema_rejects(rec), f"Schema failed to reject {name}"
                p = td / f"{name}.jsonl"
                _write_jsonl(p, [rec])
                res = _run_cli(["verify", "--file", str(p)])
                assert res.returncode != 0, f"handoff.py verify failed to reject {name}"

            dup = td / "dup.jsonl"
            _write_jsonl(dup, [_base_record(id="HND-901"), _base_record(id="HND-901")])
            assert _run_cli(["verify", "--file", str(dup)]).returncode != 0, "Duplicate ID not rejected"

            bad_month = td / "bad_month.jsonl"
            _write_jsonl(bad_month, [_base_record(updated_at="2026-13-01T00:00Z")])
            assert _run_cli(["verify", "--file", str(bad_month)]).returncode != 0, "Invalid month not rejected"

            secret = td / "secret.jsonl"
            fake_tok = "ghp_" + "A" * 24
            _write_jsonl(secret, [_base_record(notes=f"leaked {fake_tok}")])
            assert _run_cli(["verify", "--file", str(secret)]).returncode != 0, "Secret token not rejected"

        checks.append(("schema_and_verify_negatives", check_schema_and_verify_negatives))

        def check_cli_lease_lifecycle() -> None:
            ledger = td / "lease.jsonl"
            _write_jsonl(
                ledger,
                [
                    _base_record(id="HND-101", status="claimable", holder=None, expires_utc=None),
                    _base_record(id="HND-102", status="done", holder=None, expires_utc=None),
                ],
            )
            # Claim claimable
            r = _run_cli(["claim", "--id", "HND-101", "--holder", "claude", "--hours", "4", "--file", str(ledger), "--now", "2026-12-29T06:00:00Z"])
            assert r.returncode == 0, r.stderr

            # Block active unexpired lease takeover
            r = _run_cli(["claim", "--id", "HND-101", "--holder", "copilot", "--hours", "4", "--file", str(ledger), "--now", "2026-12-29T08:00:00Z"])
            assert r.returncode != 0, "Active lease should block takeover"

            # Same holder renewal succeeds
            r = _run_cli(["claim", "--id", "HND-101", "--holder", "claude", "--hours", "2", "--file", str(ledger), "--now", "2026-12-29T08:00:00Z"])
            assert r.returncode == 0, r.stderr

            # Wrong holder release blocked while active
            r = _run_cli(["release", "--id", "HND-101", "--holder", "copilot", "--status", "claimable", "--file", str(ledger), "--now", "2026-12-29T09:00:00Z"])
            assert r.returncode != 0, "Wrong holder should not release active lease"

            # Expired lease listed as CLAIMABLE NOW
            r = _run_cli(["list", "--file", str(ledger), "--now", "2026-12-29T10:01:00Z"])
            assert r.returncode == 0 and "CLAIMABLE NOW (expired lease)" in r.stdout, r.stdout

            # Expired lease takeover allowed
            r = _run_cli(["claim", "--id", "HND-101", "--holder", "copilot", "--hours", "3", "--file", str(ledger), "--now", "2026-12-29T10:01:00Z"])
            assert r.returncode == 0, r.stderr

            # Release as blocked, then done
            r = _run_cli(["release", "--id", "HND-101", "--holder", "copilot", "--status", "blocked", "--hours", "6", "--file", str(ledger), "--now", "2026-12-29T10:30:00Z"])
            assert r.returncode == 0, r.stderr
            row = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            assert row["status"] == "blocked" and row["holder"] == "copilot" and row["expires_utc"] == "2026-12-29T16:30:00Z"

            r = _run_cli(["release", "--id", "HND-101", "--holder", "copilot", "--status", "done", "--file", str(ledger), "--now", "2026-12-29T11:00:00Z"])
            assert r.returncode == 0, r.stderr
            row = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            assert row["status"] == "done" and row["holder"] is None and row["expires_utc"] is None

            # Cannot claim completed item
            r = _run_cli(["claim", "--id", "HND-102", "--holder", "codex", "--file", str(ledger), "--now", "2026-12-29T11:00:00Z"])
            assert r.returncode != 0, "Completed handoff should not be claimable"

        checks.append(("cli_lease_lifecycle", check_cli_lease_lifecycle))

        def check_session_context_surfacing() -> None:
            # Missing handoff file -> no banner
            empty_dir = td / "no_handoff"
            empty_dir.mkdir()
            _, msg = _run_hook("antigravity", empty_dir)
            assert "ACTIVE WIP HANDOFFS" not in msg, f"Unexpected banner without handoff file: {msg}"

            # Done-only -> no banner
            done_dir = td / "done_only"
            _write_jsonl(done_dir / "handoff/active.jsonl", [_base_record(id="HND-201", status="done")])
            _, msg = _run_hook("copilot", done_dir)
            assert "ACTIVE WIP HANDOFFS" not in msg

            # Malformed JSONL -> safe fallback, no banner
            bad_dir = td / "malformed"
            (bad_dir / "handoff").mkdir(parents=True)
            (bad_dir / "handoff/active.jsonl").write_text("{not valid json\n", encoding="utf-8")
            _, msg = _run_hook("antigravity", bad_dir)
            assert "ACTIVE WIP HANDOFFS" not in msg and "Tryāvarta" in msg

            # Mixed states: claimable, expired claimed, unexpired claimed, blocked, done
            mix_dir = td / "mixed"
            _write_jsonl(
                mix_dir / "handoff/active.jsonl",
                [
                    _base_record(id="HND-301", status="claimable", holder=None, expires_utc=None),
                    _base_record(id="HND-302", status="claimed", holder="old-agent", expires_utc="2020-01-01T00:00:00Z"),
                    _base_record(id="HND-303", status="claimed", holder="active-agent", expires_utc="2099-01-01T00:00:00Z"),
                    _base_record(id="HND-304", status="blocked", holder="maintainer", expires_utc="2099-01-01T00:00:00Z"),
                    _base_record(id="HND-305", status="done", holder=None, expires_utc=None),
                ],
            )
            _, msg = _run_hook("antigravity", mix_dir)
            assert "HND-301 [CLAIMABLE NOW]" in msg, msg
            assert "HND-302 [CLAIMABLE NOW (expired lease)]" in msg, msg
            assert "HND-303 [CLAIMED by active-agent until 2099-01-01T00:00:00Z]" in msg, msg
            assert "HND-304 [BLOCKED (maintainer)]" in msg, msg
            assert "HND-305" not in msg, msg
            assert msg.index("ACTIVE WIP HANDOFFS") < msg.index("Tryāvarta"), msg

            # Shallow warning must precede ACTIVE WIP HANDOFFS
            bin_dir = td / "fakebin"
            bin_dir.mkdir()
            fake_git = bin_dir / "git"
            fake_git.write_text("#!/bin/sh\necho true\n", encoding="utf-8")
            fake_git.chmod(0o755)
            _, msg_shallow = _run_hook("copilot", mix_dir, {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"})
            assert msg_shallow.index("WARNING:") < msg_shallow.index("ACTIVE WIP HANDOFFS") < msg_shallow.index("Tryāvarta"), msg_shallow
            assert shutil.which("python3") is not None

        checks.append(("session_context_surfacing", check_session_context_surfacing))

    passed = 0
    for name, fn in checks:
        fn()
        print(f"PASS {name}")
        passed += 1
    print(f"exp_m_handoff_contract: {passed}/{len(checks)} passed (strict={strict})")
    return passed, len(checks)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    run_suite(strict=args.strict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
