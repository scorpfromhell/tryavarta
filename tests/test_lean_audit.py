#!/usr/bin/env python3
"""Positive and fail-closed fixture tests for the Lean formal auditor."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDITOR = REPO_ROOT / "scripts" / "audit_lean_formal.py"


class LeanFormalAuditTests(unittest.TestCase):
    def _run_fixture(
        self,
        source: str,
        *,
        extra_sources: dict[str, str] | None = None,
        extra_args: list[str] | None = None,
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, object]]:
        with tempfile.TemporaryDirectory(prefix=".tryavarta-lean-fixture-", dir=REPO_ROOT) as temp_root:
            formal_dir = Path(temp_root) / "specs" / "formal"
            formal_dir.mkdir(parents=True)
            (formal_dir / "TryavartaPolicy.lean").write_text(source, encoding="utf-8")
            for relative_path, contents in (extra_sources or {}).items():
                target = formal_dir / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(contents, encoding="utf-8")
            command = [
                sys.executable,
                str(AUDITOR),
                "--strict",
                "--formal-dir",
                str(formal_dir),
                "--min-theorems",
                "0",
                "--min-axiom-free",
                "0",
                "--expected-backtranslations",
                "0",
                *(extra_args or []),
            ]
            result = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True, check=False)
            return result, json.loads(result.stdout)

    def test_current_policy_passes_strict_audit(self) -> None:
        result = subprocess.run(
            [sys.executable, str(AUDITOR), "--strict"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["status"], "PASS")
        self.assertGreaterEqual(receipt["theorem_count"], 25)
        self.assertGreaterEqual(receipt["axiom_free_count"], 2)
        self.assertEqual(receipt["back_translation_coverage"]["covered"], 14)

    def test_unused_private_sorry_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "namespace TryavartaPolicy\nprivate lemma hidden : True := by sorry\nend TryavartaPolicy\n"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sorry", " ".join(receipt["findings"]))

    def test_admit_tactic_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "namespace TryavartaPolicy\nlemma hidden : True := by admit\nend TryavartaPolicy\n"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("admit", " ".join(receipt["findings"]))

    def test_custom_axiom_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "namespace TryavartaPolicy\naxiom cheat : False\nend TryavartaPolicy\n"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("axiom", " ".join(receipt["findings"]))

    def test_unimported_source_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "namespace TryavartaPolicy\ndef root_value : Nat := 1\nend TryavartaPolicy\n",
            extra_sources={"Orphan.lean": "def orphan_value : Nat := 2\n"},
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(receipt["orphan_files"], ["Orphan"])

    def test_public_theorem_without_translation_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "namespace TryavartaPolicy\ntheorem unannotated : True := by trivial\nend TryavartaPolicy\n"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("without a preceding NL Back-Translation", " ".join(receipt["findings"]))

    def test_forbidden_transitive_dependency_is_rejected(self) -> None:
        source = """namespace TryavartaPolicy
def secret_helper : Nat := 1
def bridge : Nat := secret_helper
-- NL Back-Translation (1): The target proposition is true.
theorem target : bridge = 1 := by rfl
end TryavartaPolicy
"""
        result, receipt = self._run_fixture(
            source,
            extra_args=["--expected-backtranslations", "1", "--isolation-rule", "TryavartaPolicy.target=TryavartaPolicy.secret_helper"],
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("transitively depends on forbidden declaration", " ".join(receipt["findings"]))
        self.assertEqual(
            receipt["dependency_violations"],
            [{"declaration": "TryavartaPolicy.target", "forbidden_dependency": "TryavartaPolicy.secret_helper"}],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
