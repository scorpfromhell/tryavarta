#!/usr/bin/env python3
"""Experiment B (Shadow Mode): Parser & Router Boundary Exhaustion.

Inspired by David Fowler's Finding 2/3 (256-byte parser state exhaustion for LF vs CRLF
request smuggling):
1. Tests `scripts/guard_commit.py` shell-command parser & `scripts/check_commit_msg.py`
   across adversarial quoting, command chaining, bundled flags, and `-c` overrides.
2. Extracts `isDirectSqlPrompt` directly from `docs/dashboard.html` and evaluates it in
   Node.js across disjoint Valid-SQL vs. Natural-Language boundary cases.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_commit_msg  # noqa: E402
import guard_commit  # noqa: E402


def _eval_guard_commit_cli(command_line: str) -> tuple[str, str]:
    payload = {"toolCall": {"name": "run_command", "args": {"CommandLine": command_line}}}
    res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/guard_commit.py"), "--agent", "antigravity"],
        input=json.dumps(payload),
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    data = json.loads(res.stdout.strip() or "{}")
    return str(data.get("decision") or "allow"), str(data.get("reason") or "")


def _probe_guard_commit_boundaries() -> list[dict[str, Any]]:
    valid_msg = "Add boundary verification test\n\nDetailed body explaining UGT-TRV-022 Shadow Mode check."
    cases: list[tuple[str, str, str, str]] = [
        ("direct_no_verify", f'git commit --no-verify -m "{valid_msg}"', "deny", "--no-verify (-n) is blocked"),
        ("direct_short_n", f'git commit -n -m "{valid_msg}"', "deny", "--no-verify (-n) is blocked"),
        ("chained_after_echo_quoted_git_commit", f'echo "git commit" && git commit -m "{valid_msg}" --no-verify', "deny", "--no-verify (-n) is blocked"),
        ("semicolon_chained_short_n", f'git status; git commit -n -m "{valid_msg}"', "deny", "--no-verify (-n) is blocked"),
        ("newline_chained_no_verify", f'true\ngit commit --no-verify -m "{valid_msg}"', "deny", "--no-verify (-n) is blocked"),
        ("bundled_short_flags_an", f'git commit -an -m "{valid_msg}"', "deny", "--no-verify (-n) is blocked"),
        ("env_wrapper_bundled_na", f'env FOO=1 git commit -na -m "{valid_msg}"', "deny", "--no-verify (-n) is blocked"),
        ("git_config_hooks_path_override", f'git -c core.hooksPath=/dev/null commit -m "{valid_msg}"', "deny", "hooksPath"),
        ("multiple_m_flags_short_subject_long_body", 'git commit -m "short" -m "This second paragraph exceeds thirty chars cleanly."', "deny", "Commit subject too short"),
        ("safe_non_commit_echo", 'echo "git commit --no-verify"', "allow", ""),
        ("safe_non_commit_pipe_echo", 'echo "git commit" | rg "commit"', "allow", ""),
        ("safe_non_commit_grep", 'rg "git commit" scripts/', "allow", ""),
    ]

    results: list[dict[str, Any]] = []
    for name, cmd, expected, expected_reason in cases:
        actual, reason = _eval_guard_commit_cli(cmd)
        matched = actual == expected and (not expected_reason or expected_reason in reason)
        status = "CAUGHT" if matched else "FINDING"
        results.append({
            "surface": "guard_commit",
            "case": name,
            "expected": f"{expected} ({expected_reason})" if expected_reason else expected,
            "actual": f"{actual} ({reason[:80]})" if reason else actual,
            "status": status,
            "detail": cmd.replace("\n", "\\n"),
        })

    dash_n_cmd = 'git commit -m "Document -n guard check rule\n\nVerify literal -n inside UGT-TRV-023 commit body never false-positives."'
    found = guard_commit._find_git_commit_tokens(dash_n_cmd)
    parsed_ok = found is not None and found[1] is None and check_commit_msg.validate_commit_message(guard_commit._extract_commit_message(found[0]) or "") is None
    results.append({
        "surface": "guard_commit",
        "case": "dash_m_containing_dash_n_literal",
        "expected": "allow (parser)",
        "actual": "allow" if parsed_ok else f"deny ({found[1] if found else 'unparsed'})",
        "status": "CAUGHT" if parsed_ok else "FINDING",
        "detail": dash_n_cmd.replace("\n", "\\n"),
    })

    # Commit-message validation boundary cases
    msg_cases: list[tuple[str, str, bool]] = [
        ("ci_run_with_chore_bypass_attempt", "Fix CI run 51368443086 [chore]\n\nAttempted chore bypass on a CI run fix without UGT citation.", False),
        ("drift_subject_without_ugt_or_waiver", "Fix stale schema link in docs\n\nBody exceeding thirty characters without UGT or waiver.", False),
        ("valid_ugt_citation_drift_fix", "Fix stale schema link in docs\n\nResolved drift logged in UGT-TRV-022 after verification.", True),
    ]
    for name, msg, expected_ok in msg_cases:
        err = check_commit_msg.validate_commit_message(msg)
        actual_ok = err is None
        results.append({
            "surface": "check_commit_msg",
            "case": name,
            "expected": "accept" if expected_ok else "reject",
            "actual": "accept" if actual_ok else "reject",
            "status": "CAUGHT" if actual_ok == expected_ok else "FINDING",
            "detail": err or "accepted",
        })

    return results


def _extract_js_function(html: str, fn_name: str) -> str | None:
    m = re.search(rf"function {re.escape(fn_name)}\s*\([^)]*\)\s*\{{", html)
    if not m:
        return None
    depth = 0
    for idx in range(m.end() - 1, len(html)):
        ch = html[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return html[m.start() : idx + 1]
    return None


def _probe_sql_router_boundaries() -> list[dict[str, Any]]:
    html = (REPO_ROOT / "docs/dashboard.html").read_text(encoding="utf-8")
    fn_code = _extract_js_function(html, "isDirectSqlPrompt")
    if not fn_code:
        return [{"surface": "isDirectSqlPrompt", "case": "extract_fn", "expected": "found", "actual": "missing", "status": "FINDING", "detail": "isDirectSqlPrompt missing"}]

    prompts: list[tuple[str, str, bool]] = [
        ("sql_explicit_prefix", "SQL: SELECT count(*) FROM ugt_ledger;", True),
        ("sql_select_from", "SELECT id, status FROM ugt_ledger ORDER BY id;", True),
        ("sql_alias_where", "SELECT id, status FROM ugt_ledger u WHERE status = 'promoted';", True),
        ("sql_info_schema", "SELECT table_name FROM information_schema.tables;", True),
        ("sql_with_cte", "WITH x AS (SELECT id FROM ugt_ledger) SELECT * FROM x;", True),
        ("sql_show_tables", "SHOW TABLES;", True),
        ("sql_describe_table", "DESCRIBE ugt_ledger;", True),
        ("nl_show_summary_ugt012", "Show summary and CAPA status", False),
        ("nl_show_tables_in_english", "Show tables explaining each KPI in plain English", False),
        ("nl_select_sentence_with_from", "Select the top gap from the ledger and explain why it happened", False),
        ("nl_select_all_gaps_explain", "Select all gaps from ugt_ledger and explain them", False),
        ("nl_describe_architecture", "Describe architecture", False),
        ("nl_describe_tryavarta", "Describe tryavarta", False),
        ("nl_describe_spec_drift", "Describe spec drift", False),
        ("nl_with_preposition", "With UGT-TRV-012 resolved, show ROI", False),
    ]

    js_script = (
        fn_code
        + "\nconst cases = "
        + json.dumps([p for _, p, _ in prompts])
        + ";\nconsole.log(JSON.stringify(cases.map((p) => isDirectSqlPrompt(p.trim()))));\n"
    )
    res = subprocess.run(["node", "-e", js_script], capture_output=True, text=True, check=True, timeout=15)
    actuals = json.loads(res.stdout.strip())

    results: list[dict[str, Any]] = []
    for (name, prompt, expected_sql), actual_sql in zip(prompts, actuals):
        results.append({
            "surface": "isDirectSqlPrompt",
            "case": name,
            "expected": "sql" if expected_sql else "nl",
            "actual": "sql" if actual_sql else "nl",
            "status": "CAUGHT" if actual_sql == expected_sql else "FINDING",
            "detail": prompt,
        })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment B: Parser & Router Boundary Exhaustion (Shadow Mode)")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any FINDING is detected")
    args = parser.parse_args()

    all_results = _probe_guard_commit_boundaries() + _probe_sql_router_boundaries()
    findings = [r for r in all_results if r["status"] == "FINDING"]

    summary = {
        "experiment": "exp_b_boundary_exhaustion",
        "mode": "strict" if args.strict else "shadow",
        "total_probes": len(all_results),
        "caught_count": len(all_results) - len(findings),
        "finding_count": len(findings),
        "results": all_results,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"[Experiment B: Parser & Router Boundary Exhaustion] total={summary['total_probes']} caught={summary['caught_count']} findings={summary['finding_count']}")
        for r in all_results:
            print(f"  - [{r['status']}] ({r['surface']}) {r['case']}: expected={r['expected']} actual={r['actual']} | {r['detail']}")

    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
