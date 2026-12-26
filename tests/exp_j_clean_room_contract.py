#!/usr/bin/env python3
"""Clean-room contract verifier for regen_tier='clean_room_ready' scripts/check_commit_msg.py.

Runs 35 behavioral/vocabulary/CI-boundary probes plus 4 subprocess CLI exit-code checks
(0 valid, 1 invalid, 2 usage/missing file) on Python 3.12+ without coupling to internal
variable names, error phrasing, or source formatting (ADR-0019 / REQ-035 / UGT-TRV-028).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TARGET_MODULE = REPO_ROOT / "scripts" / "check_commit_msg.py"

PROBES: tuple[tuple[str, str, bool], ...] = (
    ("empty_string", "", False),
    ("comments_only", "# Please enter the commit message\n# Lines starting with '#' will be ignored\n", False),
    ("leading_blanks_and_comments", "\n# c\n\nAdd new feature\n\n" + "b" * 35, True),
    ("subject_14_chars", "a" * 14 + "\n\n" + "b" * 35, False),
    ("subject_15_chars", "Add new feature\n\n" + "b" * 35, True),
    ("body_29_chars", "Add new feature here\n\n" + "b" * 29, False),
    ("body_30_chars", "Add new feature here\n\n" + "b" * 30, True),
    ("ci_run_chore_bypass", "CI run 1234567 [chore]\n\nInvestigated flaky workflow and adjusted retry window cleanly.", False),
    ("ci_run_with_ugt", "Resolve CI run 1234567\n\nTracked remediation and preventive action under UGT-TRV-020.", True),
    ("actions_runs_no_ugt_bypass", "Update workflow [no-ugt]\n\nLinked https://github.com/org/repo/actions/runs/99999 in details.", False),
    ("actions_runs_no_digits", "Document actions/runs URL\n\nExplains link format in developer documentation clearly.", True),
    ("run_12345_below_threshold", "Investigate run 12345\n\nSummarized diagnostic findings from local benchmark execution.", True),
    ("run_123456_at_threshold", "Investigate run 123456\n\nSummarized diagnostic findings from CI workflow execution.", False),
    ("dry_run_12345", "Document dry-run 12345 mode\n\nExplains simulated execution mode in docs with zero CI runs referenced.", True),
    ("run_12_tests", "Update runner to run 12 tests\n\nDocuments local test execution count for developers running offline.", True),
    ("update_stale_doc_no_ugt", "Update stale doc\n\nRefreshed outdated section counts to match current repository state.", False),
    ("update_stale_doc_with_ugt", "Update stale doc\n\nRefreshed outdated section counts per UGT-TRV-017 and verified locally.", True),
    ("resolve_gap_no_ugt", "Resolve ledger gap\n\nClosed an issue discovered during local verification checks.", False),
    ("patch_bug_no_ugt", "Patch parser bug\n\nCorrected edge case in handling quoted arguments cleanly.", False),
    ("close_escape_no_ugt", "Close gate escape\n\nPrevented unguarded bypass vector identified in review.", False),
    ("handle_omitted_no_ugt", "Handle omitted check\n\nEnsured omitted validation step now executes properly.", False),
    ("add_missed_no_ugt", "Add missed rule check\n\nAdded missing check discovered during repository audit.", False),
    ("regress_no_ugt", "Check regress behavior\n\nAdded verification coverage for reported edge behavior.", False),
    ("missing_blank_line", "Add new feature here\n" + "b" * 35, False),
    ("crlf_valid", "Add new feature here\r\n\r\n" + "b" * 35 + "\r\n", True),
    ("crlf_missing_blank", "Add new feature here\r\n" + "b" * 35 + "\r\n", False),
    ("fix_with_chore", "Fix minor typo [chore]\n\nCorrected punctuation in prose paragraph with zero contract changes.", True),
    ("drift_with_no_ugt", "Fix doc drift [no-ugt]\n\nAdjusted formatting whitespace only without behavioral changes.", True),
    ("merge_commit_short", "Merge branch 'feature/foo' into main", False),
    ("revert_commit_short", 'Revert "Add feature"', False),
    ("fix_in_body_only", "Add clean parser module\n\nThis change avoids stale state and helps fix edge-case parsing cleanly.", True),
    ("sync_subject_no_ugt", "Sync docs and schemas\n\nUpdated cross-references across README and specification documents.", False),
    ("ugt_placeholder_rejected", "Fix stale docs now\n\nSee UGT-TRV-XXX for details on how this drift was detected and closed.", False),
    ("ci_run_lowercase_ugt_rejected", "Check CI run 1234567\n\nReferenced ugt-trv-020 in lowercase without uppercase UGT citation.", False),
    ("subject_only_15_chars", "Add new feature", False),
)


def run_contract_suite(target_path: Path = TARGET_MODULE) -> dict[str, Any]:
    spec = importlib.util.spec_from_file_location("clean_room_check_commit_msg", target_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    probe_results: list[dict[str, Any]] = []
    for name, msg, expected_valid in PROBES:
        err = mod.validate_commit_message(msg)
        actual_valid = err is None
        probe_results.append({
            "case": name,
            "kind": "probe",
            "expected": "accept" if expected_valid else "reject",
            "actual": "accept" if actual_valid else "reject",
            "status": "PASS" if actual_valid == expected_valid else "FAIL",
            "detail": err or "accepted",
        })

    cli_results: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="tryavarta_cli_contract_") as td:
        valid_f = Path(td) / "valid.txt"
        invalid_f = Path(td) / "invalid.txt"
        valid_f.write_text("Add clean feature\n\nDetailed explanation of changes and local verification run.\n", encoding="utf-8")
        invalid_f.write_text("short", encoding="utf-8")
        cli_cases = (
            ("cli_valid_exit_0", [sys.executable, str(target_path), str(valid_f)], 0),
            ("cli_invalid_exit_1", [sys.executable, str(target_path), str(invalid_f)], 1),
            ("cli_no_args_exit_2", [sys.executable, str(target_path)], 2),
            ("cli_missing_file_exit_2", [sys.executable, str(target_path), str(Path(td) / "missing.txt")], 2),
        )
        for name, cmd, expected_rc in cli_cases:
            proc = subprocess.run(cmd, capture_output=True, text=True)
            cli_results.append({
                "case": name,
                "kind": "cli",
                "expected": str(expected_rc),
                "actual": str(proc.returncode),
                "status": "PASS" if proc.returncode == expected_rc else "FAIL",
                "detail": (proc.stderr or proc.stdout).strip()[:160],
            })

    all_results = probe_results + cli_results
    failures = [r for r in all_results if r["status"] == "FAIL"]
    return {
        "experiment": "exp_j_clean_room_contract",
        "target": str(target_path),
        "python": sys.version.split()[0],
        "total": len(all_results),
        "passed": len(all_results) - len(failures),
        "failed": len(failures),
        "results": all_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean-room contract verifier for scripts/check_commit_msg.py")
    parser.add_argument("--target", type=Path, default=TARGET_MODULE, help="Path to check_commit_msg.py candidate")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any failure")
    args = parser.parse_args()

    summary = run_contract_suite(args.target)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"[Clean-Room Contract: check_commit_msg] python={summary['python']} "
            f"total={summary['total']} passed={summary['passed']} failed={summary['failed']}"
        )
        for r in summary["results"]:
            if r["status"] == "FAIL":
                print(f"  - [FAIL] ({r['kind']}) {r['case']}: expected={r['expected']} actual={r['actual']} | {r['detail']}")

    if args.strict and summary["failed"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
