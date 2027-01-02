#!/usr/bin/env python3
"""Unit test for fail-closed shallow-clone protection in scripts/build_metrics.py (UGT-TRV-006 C3)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        origin = Path(tmp) / "origin"
        shallow = Path(tmp) / "shallow"
        origin.mkdir()
        assert _run(["git", "init", "-b", "main"], origin).returncode == 0
        assert _run(["git", "config", "user.email", "test@example.com"], origin).returncode == 0
        assert _run(["git", "config", "user.name", "Test"], origin).returncode == 0
        (origin / "a.txt").write_text("1\n", encoding="utf-8")
        assert _run(["git", "add", "a.txt"], origin).returncode == 0
        assert _run(["git", "commit", "-m", "first"], origin).returncode == 0
        (origin / "b.txt").write_text("2\n", encoding="utf-8")
        assert _run(["git", "add", "b.txt"], origin).returncode == 0
        assert _run(["git", "commit", "-m", "second"], origin).returncode == 0

        assert _run(["git", "clone", "--depth", "1", f"file://{origin}", str(shallow)], Path(tmp)).returncode == 0
        # Copy build_metrics.py and a minimal ugt/ledger.jsonl into the shallow clone
        (shallow / "scripts").mkdir(parents=True)
        (shallow / "ugt").mkdir(parents=True)
        (shallow / "scripts" / "build_metrics.py").write_text(
            (REPO_ROOT / "scripts" / "build_metrics.py").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (shallow / "ugt" / "ledger.jsonl").write_text("", encoding="utf-8")

        # Must fail closed without --allow-shallow
        res_block = _run([sys.executable, "scripts/build_metrics.py", "--write"], shallow)
        assert res_block.returncode == 1, f"Expected exit 1 on shallow --write, got {res_block.returncode}"
        assert "shallow Git clone" in res_block.stderr, f"Unexpected stderr: {res_block.stderr!r}"
        assert not (shallow / "metrics" / "change-events.jsonl").exists(), "Shallow --write must not create output"

        # Must succeed with explicit --allow-shallow
        res_allow = _run([sys.executable, "scripts/build_metrics.py", "--write", "--allow-shallow"], shallow)
        assert res_allow.returncode == 0, f"Expected exit 0 with --allow-shallow, got {res_allow.returncode}: {res_allow.stderr}"
        assert (shallow / "metrics" / "change-events.jsonl").is_file()

    print("OK test_build_metrics_shallow (2/2: shallow fail-closed + explicit --allow-shallow)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
