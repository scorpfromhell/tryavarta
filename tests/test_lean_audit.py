#!/usr/bin/env python3
"""Positive and fail-closed fixture tests for the Lean formal auditor (UGT-TRV-036 Cycle 2)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDITOR = REPO_ROOT / "scripts" / "audit_lean_formal.py"
ISOLATION_RULES = REPO_ROOT / "specs" / "formal" / "isolation-rules.json"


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
            [
                sys.executable,
                str(AUDITOR),
                "--strict",
                "--isolation-rules",
                str(ISOLATION_RULES),
                "--require-print-axioms-parity",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["status"], "PASS")
        self.assertGreaterEqual(receipt["theorem_count"], 39)
        self.assertGreaterEqual(receipt["axiom_free_count"], 6)
        self.assertEqual(receipt["back_translation_coverage"]["covered"], 17)
        self.assertEqual(receipt["ast_forbidden_hits"], [])
        self.assertEqual(receipt["external_import_violations"], [])
        self.assertEqual(receipt["print_axioms_missing"], [])
        self.assertEqual(receipt["print_axioms_extra"], [])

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

    def test_unannotated_theorem_in_new_section_after_marker_is_rejected(self) -> None:
        source = """namespace TryavartaPolicy
-- 1. First section
-- NL Back-Translation (1): First theorem is true.
theorem first_ok : True := by trivial

-- 2. New section missing NL Back-Translation
theorem sneaky_unannotated : True := by trivial
end TryavartaPolicy
"""
        result, receipt = self._run_fixture(source, extra_args=["--expected-backtranslations", "1"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sneaky_unannotated", " ".join(receipt["findings"]))

    def test_disallowed_external_import_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "import BogusExternalLib\nnamespace TryavartaPolicy\ndef x : Nat := 1\nend TryavartaPolicy\n"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(receipt["external_import_violations"])
        self.assertIn("BogusExternalLib", " ".join(receipt["findings"]))

    def test_example_block_with_sorry_is_rejected(self) -> None:
        result, receipt = self._run_fixture(
            "namespace TryavartaPolicy\nexample : True := by sorry\nend TryavartaPolicy\n"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sorry", " ".join(receipt["findings"]))

    def test_compiler_warning_is_rejected_as_error(self) -> None:
        source = """namespace TryavartaPolicy
-- NL Back-Translation (1): Simple warning theorem.
theorem unused_arg (n : Nat) : True := by trivial
end TryavartaPolicy
"""
        result, receipt = self._run_fixture(source, extra_args=["--expected-backtranslations", "1"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("compilation failed", " ".join(receipt["findings"]).lower())

    def test_missing_print_axioms_parity_is_rejected(self) -> None:
        source = """namespace TryavartaPolicy
-- NL Back-Translation (1): Parity test theorem.
theorem missing_pa : True := by trivial
end TryavartaPolicy
"""
        result, receipt = self._run_fixture(
            source,
            extra_args=["--expected-backtranslations", "1", "--require-print-axioms-parity"],
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(receipt["print_axioms_missing"], ["TryavartaPolicy.missing_pa"])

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
            extra_args=[
                "--expected-backtranslations",
                "1",
                "--isolation-rule",
                "TryavartaPolicy.target=TryavartaPolicy.secret_helper",
            ],
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("transitively depends on forbidden declaration", " ".join(receipt["findings"]))
        self.assertEqual(
            receipt["dependency_violations"],
            [{"declaration": "TryavartaPolicy.target", "forbidden_dependency": "TryavartaPolicy.secret_helper"}],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
