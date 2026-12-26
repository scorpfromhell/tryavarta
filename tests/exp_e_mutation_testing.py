#!/usr/bin/env python3
"""Experiment E: Deterministic Mutation Testing for Commit-Policy Guards (ADR-0018 / REQ-026).

Clean-room pattern inspired by systematic mutation harnesses: applies targeted
single-site mutations to `scripts/check_commit_msg.py` and `scripts/guard_commit.py`
in isolated module namespaces (zero mutation of working-tree files), executes an
in-process adversarial oracle suite covering every security/governance branch, and
reports exact kill rate and surviving mutants.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parent.parent
CHECK_MSG_PATH = REPO_ROOT / "scripts" / "check_commit_msg.py"
GUARD_COMMIT_PATH = REPO_ROOT / "scripts" / "guard_commit.py"


@dataclass(frozen=True)
class Mutant:
    mutant_id: str
    target_file: str
    description: str
    old: str
    new: str


MUTANTS: tuple[Mutant, ...] = (
    # check_commit_msg.py mutants
    Mutant(
        "M01_min_subject_off_by_one",
        "scripts/check_commit_msg.py",
        "Raise MIN_SUBJECT_LEN from 15 to 16 (rejects 15-char valid subject)",
        "MIN_SUBJECT_LEN = 15",
        "MIN_SUBJECT_LEN = 16",
    ),
    Mutant(
        "M02_min_subject_lt_to_lte",
        "scripts/check_commit_msg.py",
        "Swap len(subject) < MIN_SUBJECT_LEN to <=",
        "if len(subject) < MIN_SUBJECT_LEN:",
        "if len(subject) <= MIN_SUBJECT_LEN:",
    ),
    Mutant(
        "M03_min_body_lt_to_lte",
        "scripts/check_commit_msg.py",
        "Swap len(body_text) < MIN_BODY_LEN to <=",
        "if len(body_text) < MIN_BODY_LEN:",
        "if len(body_text) <= MIN_BODY_LEN:",
    ),
    Mutant(
        "M04_drop_blank_line_check",
        "scripts/check_commit_msg.py",
        "Disable blank-line separator check between subject and body",
        "if rest and rest[0].strip():",
        "if False and rest and rest[0].strip():",
    ),
    Mutant(
        "M05_ci_run_and_to_or_bypass",
        "scripts/check_commit_msg.py",
        "Invert CI_RUN check so [chore] bypasses CI run UGT requirement",
        "if CI_RUN_RE.search(full_text) and not re.search(r\"UGT-TRV-\\d{3,}\", full_text):",
        "if CI_RUN_RE.search(full_text) and not UGT_OR_WAIVER_RE.search(full_text):",
    ),
    Mutant(
        "M06_drop_ci_run_guard",
        "scripts/check_commit_msg.py",
        "Disable CI_RUN UGT citation requirement entirely",
        "if CI_RUN_RE.search(full_text) and not re.search(r\"UGT-TRV-\\d{3,}\", full_text):",
        "if False and CI_RUN_RE.search(full_text) and not re.search(r\"UGT-TRV-\\d{3,}\", full_text):",
    ),
    Mutant(
        "M07_drop_drift_ugt_guard",
        "scripts/check_commit_msg.py",
        "Disable drift/fix UGT or waiver requirement",
        "if DRIFT_OR_FIX_RE.search(subject) and not UGT_OR_WAIVER_RE.search(full_text):",
        "if False and DRIFT_OR_FIX_RE.search(subject) and not UGT_OR_WAIVER_RE.search(full_text):",
    ),
    Mutant(
        "M08_drift_regex_drop_stale",
        "scripts/check_commit_msg.py",
        "Drop 'stale' keyword from DRIFT_OR_FIX_RE",
        "gap|stale|bug",
        "gap|bug",
    ),
    Mutant(
        "M09_comment_strip_disabled",
        "scripts/check_commit_msg.py",
        "Stop ignoring leading '#' comment lines in commit messages",
        "if not line.lstrip().startswith(\"#\")",
        "if True",
    ),
    Mutant(
        "M10_min_body_off_by_one",
        "scripts/check_commit_msg.py",
        "Lower MIN_BODY_LEN from 30 to 29 (accepts 29-char body)",
        "MIN_BODY_LEN = 30",
        "MIN_BODY_LEN = 29",
    ),
    # guard_commit.py mutants
    Mutant(
        "M11_drop_no_verify_long_flag",
        "scripts/guard_commit.py",
        "Stop blocking --no-verify long flag",
        'if tok == "--no-verify":\n            return True',
        'if tok == "--no-verify":\n            return False',
    ),
    Mutant(
        "M12_drop_short_n_flag",
        "scripts/guard_commit.py",
        "Stop blocking bundled/direct -n short flag",
        'if ch == "n":\n                    return True',
        'if ch == "n":\n                    return False',
    ),
    Mutant(
        "M13_drop_double_dash_stop",
        "scripts/guard_commit.py",
        "Keep scanning flags after '--' pathspec terminator",
        'if tok == "--":\n            break',
        'if tok == "--":\n            i += 1\n            continue',
    ),
    Mutant(
        "M14_drop_env_hookspath_bypass",
        "scripts/guard_commit.py",
        "Disable environment variable hooksPath override detection",
        'if "hookspath" in tok.lower():\n                env_hooks_bypass = True',
        'if "hookspath" in tok.lower():\n                env_hooks_bypass = False',
    ),
    Mutant(
        "M15_drop_git_c_hookspath_override",
        "scripts/guard_commit.py",
        "Disable `git -c core.hooksPath=...` detection",
        'if "core.hookspath" in tokens[j + 1].lower():\n                    hooks_override = True',
        'if "core.hookspath" in tokens[j + 1].lower():\n                    hooks_override = False',
    ),
    Mutant(
        "M16_drop_attached_c_hookspath",
        "scripts/guard_commit.py",
        "Disable attached `git -ccore.hooksPath=...` detection",
        'if tok.startswith("-c") and "core.hookspath" in tok[2:].lower():\n                hooks_override = True',
        'if tok.startswith("-c") and "core.hookspath" in tok[2:].lower():\n                hooks_override = False',
    ),
    Mutant(
        "M17_drop_config_env_eq_override",
        "scripts/guard_commit.py",
        "Disable `--config-env=core.hooksPath=...` detection",
        'if tok.startswith("--config-env=") and "core.hookspath" in tok.lower():\n                hooks_override = True',
        'if tok.startswith("--config-env=") and "core.hookspath" in tok.lower():\n                hooks_override = False',
    ),
    Mutant(
        "M18_drop_semicolon_segment_split",
        "scripts/guard_commit.py",
        "Stop splitting shell commands on ';'",
        'if ch in {";", "|", "\\n", "(", ")"}:',
        'if ch in {"|", "\\n", "(", ")"}:',
    ),
    Mutant(
        "M19_drop_newline_segment_split",
        "scripts/guard_commit.py",
        "Stop splitting shell commands on '\\n'",
        'if ch in {";", "|", "\\n", "(", ")"}:',
        'if ch in {";", "|", "(", ")"}:',
    ),
    Mutant(
        "M20_drop_malformed_quote_block",
        "scripts/guard_commit.py",
        "Allow malformed shell quoting around git commit",
        'if re.search(r"(?:^|\\s)(?:\\S*/)?git\\b.*\\bcommit\\b", seg):\n            return ["git", "commit"], "Tryāvarta dogfooding rule: malformed shell quoting around git commit is blocked."',
        'if False:\n            return ["git", "commit"], "blocked"',
    ),
    Mutant(
        "M21_break_short_m_value_stop",
        "scripts/guard_commit.py",
        "Fail to break out of short-flag loop after '-m', flagging literal 'n' in -mmsg",
        'if ch in _COMMIT_SHORT_VALUE_CHARS:\n                    if idx_c == len(tok[1:]) - 1:\n                        consumed_next = True\n                    break',
        'if ch in _COMMIT_SHORT_VALUE_CHARS:\n                    if idx_c == len(tok[1:]) - 1:\n                        consumed_next = True',
    ),
    Mutant(
        "M22_drop_and_and_split",
        "scripts/guard_commit.py",
        "Stop splitting shell commands on '&&'",
        'if command.startswith(("&&", "||"), i):',
        'if command.startswith(("||",), i):',
    ),
    Mutant(
        "M23_drop_git_global_value_skip",
        "scripts/guard_commit.py",
        "Stop skipping global value flags like `-C /path` when finding git subcommand",
        "j += 2\n            continue",
        "j += 1\n            continue",
    ),
    Mutant(
        "M24_allow_no_verify_in_second_segment",
        "scripts/guard_commit.py",
        "Only inspect first invocation instead of all chained git commit invocations",
        "for ctoks, err in invocations:",
        "for ctoks, err in invocations[:1]:",
    ),
)


def _load_module_from_source(name: str, source: str, path: Path) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    code = compile(source, str(path), "exec")
    exec(code, mod.__dict__)
    return mod


def _run_oracle_suite(check_mod: types.ModuleType, guard_mod: types.ModuleType) -> list[str]:
    """Return list of failed assertion names (empty list == mutant survived!)."""
    failures: list[str] = []
    v = check_mod.validate_commit_message
    f = guard_mod._find_git_commit_tokens

    def expect(name: str, cond: bool) -> None:
        if not cond:
            failures.append(name)

    # Exact boundary tests for check_commit_msg.py
    subj_15 = "A" * 15
    subj_14 = "A" * 14
    body_30 = "B" * 30
    body_29 = "B" * 29

    expect("valid_exact_15_30", v(f"{subj_15}\n\n{body_30}") is None)
    expect("reject_14_char_subj", v(f"{subj_14}\n\n{body_30}") is not None)
    expect("reject_29_char_body", v(f"{subj_15}\n\n{body_29}") is not None)
    expect("reject_missing_blank_line", v(f"{subj_15}\n{body_30}") is not None)
    expect("ignore_leading_comment", v(f"# comment\n{subj_15}\n\n{body_30}") is None)
    expect(
        "reject_ci_run_chore_bypass",
        v("Update CI run 51368443086 [chore]\n\nAttempted chore bypass on a CI run commit.") is not None,
    )
    expect(
        "accept_ci_run_with_ugt",
        v("Update CI run 51368443086 docs\n\nDocumented verified promotion for UGT-TRV-027.") is None,
    )
    expect(
        "reject_drift_without_ugt",
        v("Fix stale link in README\n\nUpdated broken anchor without citing any gap ID.") is not None,
    )
    expect(
        "reject_stale_keyword_alone_without_ugt",
        v("Update stale link in README\n\nUpdated broken anchor without citing any gap ID.") is not None,
    )
    expect(
        "accept_drift_with_ugt",
        v("Fix stale link in README\n\nUpdated broken anchor tracked under UGT-TRV-027.") is None,
    )
    expect(
        "accept_drift_with_chore",
        v("Sync typo in comment [chore]\n\nMinor wording tweak exceeding thirty characters.") is None,
    )

    # Exact boundary tests for guard_commit.py
    def is_blocked(cmd: str, substr: str = "") -> bool:
        res = f(cmd)
        if res is None or res[1] is None:
            return False
        return substr in res[1] if substr else True

    def is_allowed(cmd: str) -> bool:
        res = f(cmd)
        return res is not None and res[1] is None

    expect("block_no_verify_long", is_blocked('git commit --no-verify -m "x"', "--no-verify"))
    expect("block_short_n", is_blocked('git commit -n -m "x"', "--no-verify"))
    expect("block_bundled_an", is_blocked('git commit -an -m "x"', "--no-verify"))
    expect("block_env_hookspath", is_blocked('GIT_CONFIG_PARAMETERS=hookspath=/dev/null git commit -m "x"', "hooksPath"))
    expect("block_git_c_hookspath", is_blocked('git -c core.hooksPath=/dev/null commit -m "x"', "hooksPath"))
    expect("block_attached_c_hookspath", is_blocked('git -ccore.hooksPath=/dev/null commit -m "x"', "hooksPath"))
    expect("block_config_env_eq_hookspath", is_blocked('git --config-env=core.hooksPath=EV commit -m "x"', "hooksPath"))
    expect("block_semicolon_chain", is_blocked('git status; git commit -n -m "x"', "--no-verify"))
    expect("block_newline_chain", is_blocked('true\ngit commit --no-verify -m "x"', "--no-verify"))
    expect("block_and_and_chain", is_blocked('echo "git commit" && git commit --no-verify -m "x"', "--no-verify"))
    expect("block_second_invocation_no_verify", is_blocked('git commit -m "ok" && git commit -n -m "bad"', "--no-verify"))
    expect("block_malformed_quoting", is_blocked('git commit -m "unterminated', "malformed"))
    expect("allow_dash_m_attached_containing_n", is_allowed('git commit -m"rename note"'))
    expect("allow_double_dash_pathspec_n", is_allowed('git commit -m "ok" -- -n'))
    expect("allow_global_C_flag", is_allowed('git -C /tmp/repo commit -m "ok"'))

    return failures


def run_mutation_suite() -> dict[str, Any]:
    check_src = CHECK_MSG_PATH.read_text(encoding="utf-8")
    guard_src = GUARD_COMMIT_PATH.read_text(encoding="utf-8")

    # Baseline sanity check: unmutated modules MUST pass every oracle assertion.
    base_check = _load_module_from_source("_base_check_msg", check_src, CHECK_MSG_PATH)
    base_guard = _load_module_from_source("_base_guard_commit", guard_src, GUARD_COMMIT_PATH)
    base_failures = _run_oracle_suite(base_check, base_guard)
    if base_failures:
        return {
            "experiment": "exp_e_mutation_testing",
            "baseline_ok": False,
            "baseline_failures": base_failures,
            "total": len(MUTANTS),
            "killed": 0,
            "survived": len(MUTANTS),
            "invalid": 0,
            "kill_rate_pct": 0.0,
            "results": [],
        }

    results: list[dict[str, Any]] = []
    killed = 0
    survived = 0
    invalid = 0

    for m in MUTANTS:
        is_check = m.target_file == "scripts/check_commit_msg.py"
        src = check_src if is_check else guard_src
        count = src.count(m.old)
        if count != 1:
            invalid += 1
            results.append({
                "id": m.mutant_id,
                "target": m.target_file,
                "description": m.description,
                "status": "INVALID",
                "detail": f"target snippet matched {count} times (expected 1)",
            })
            continue
        mut_src = src.replace(m.old, m.new, 1)
        try:
            if is_check:
                c_mod = _load_module_from_source(f"_mut_{m.mutant_id}_c", mut_src, CHECK_MSG_PATH)
                g_mod = base_guard
            else:
                c_mod = base_check
                g_mod = _load_module_from_source(f"_mut_{m.mutant_id}_g", mut_src, GUARD_COMMIT_PATH)
            fails = _run_oracle_suite(c_mod, g_mod)
        except Exception as exc:
            killed += 1
            results.append({
                "id": m.mutant_id,
                "target": m.target_file,
                "description": m.description,
                "status": "KILLED",
                "killed_by": [f"exception:{type(exc).__name__}"],
            })
            continue

        if fails:
            killed += 1
            results.append({
                "id": m.mutant_id,
                "target": m.target_file,
                "description": m.description,
                "status": "KILLED",
                "killed_by": fails[:3],
            })
        else:
            survived += 1
            results.append({
                "id": m.mutant_id,
                "target": m.target_file,
                "description": m.description,
                "status": "SURVIVED",
                "killed_by": [],
            })

    total = len(MUTANTS)
    kill_rate = (killed / max(1, total - invalid)) * 100.0
    return {
        "experiment": "exp_e_mutation_testing",
        "baseline_ok": True,
        "total": total,
        "killed": killed,
        "survived": survived,
        "invalid": invalid,
        "kill_rate_pct": round(kill_rate, 2),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment E: Mutation testing for guard_commit & check_commit_msg")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if baseline fails, invalid mutants exist, or survivors > max-survivors")
    parser.add_argument("--max-survivors", type=int, default=0, help="Maximum allowed surviving mutants in --strict mode")
    args = parser.parse_args()

    summary = run_mutation_suite()
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"=== Experiment E: Mutation Testing (ADR-0018 / REQ-026) ===")
        if not summary["baseline_ok"]:
            print(f"BASELINE FAILED: {summary['baseline_failures']}")
        else:
            print(
                f"Summary: {summary['killed']}/{summary['total']} killed "
                f"({summary['kill_rate_pct']:.1f}%), {summary['survived']} survived, "
                f"{summary['invalid']} invalid"
            )
            for r in summary["results"]:
                if r["status"] != "KILLED":
                    print(f"  [{r['status']}] {r['id']} ({r['target']}): {r['description']} {r.get('detail', '')}")

    if args.strict:
        if not summary["baseline_ok"] or summary["invalid"] > 0 or summary["survived"] > args.max_survivors:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
