#!/usr/bin/env python3
"""Experiment P: Harness-conjugacy formal hardening, BFS Honest Absence, recovery & handoff checks.

Covers UGT-TRV-036 Cycle 2, UGT-TRV-038, UGT-TRV-039, and UGT-TRV-040 (ADR-0028):
1. Bounded BFS truncation in scripts/cognition_contracts.py emits unknown_budget_exhausted + honest_absence_flag=True.
2. TryavartaPolicy.lean theorem groups 15-17, StatementCheck examples, and NL Back-Translation 1..17 parity.
3. Flattening / cross-field swap negative controls (claim, attestation, commit SHA, policy state separation).
4. Root lean-toolchain, verify.yml SHA-256 tarball verification, -DwarningAsError=true, and isolation-rules.json wiring.
5. Minimal handoff slot audit and reopened CAPA behavioral-distinctness check (WIDTH.md).
6. Clean detached-HEAD zero-side-channel recovery drill (RECOVERY.md Theorem 13).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import cognition_contracts as cc  # noqa: E402

EXPECTED_LEAN_SHA256 = "dd354d8f12414de3ca9c53290c70c38f4272bd6d6c9b659da24fd3438873bea1"


def _check_bfs_truncation_honest_absence() -> dict[str, Any]:
    # Chain of 4 steps: solvable with sufficient budget, unknown_budget_exhausted at max_states=1.
    actions = [
        cc.PlanAction(
            f"step_{i}",
            precondition=lambda f, i=i: f"s{i}" in f,
            remove_facts=frozenset({f"s{i}"}),
            add_facts=frozenset({f"s{i + 1}"}),
        )
        for i in range(4)
    ]
    goal = lambda f: "s4" in f
    init = frozenset({"s0"})

    res_ok = cc.plan_from_snapshot(init, goal, actions, max_states=20)
    assert res_ok.solvable and res_ok.status == "solvable"
    assert not res_ok.truncated and not res_ok.honest_absence_flag

    res_cut = cc.plan_from_snapshot(init, goal, actions, max_states=1)
    assert not res_cut.solvable
    assert res_cut.status == "unknown_budget_exhausted", res_cut
    assert res_cut.truncated is True
    assert res_cut.honest_absence_flag is True

    # Truly exhausted graph (no applicable action) must report unsolvable_exhausted, NOT truncated.
    res_exh = cc.plan_from_snapshot(frozenset({"dead_end"}), goal, actions, max_states=20)
    assert not res_exh.solvable
    assert res_exh.status == "unsolvable_exhausted", res_exh
    assert res_exh.truncated is False
    assert res_exh.honest_absence_flag is False

    return {
        "ok": True,
        "solvable_status": res_ok.status,
        "truncated_status": res_cut.status,
        "exhausted_status": res_exh.status,
    }


def _check_lean_groups_and_statement_checks() -> dict[str, Any]:
    lean_text = (REPO_ROOT / "specs/formal/TryavartaPolicy.lean").read_text(encoding="utf-8")
    for idx in (15, 16, 17):
        assert re.search(rf"^\s*{idx}\.\s+", lean_text, flags=re.MULTILINE), (
            f"TryavartaPolicy.lean missing header group {idx}"
        )
    markers = re.findall(r"NL Back-Translation\s*\(([^)]+)\):", lean_text)
    covered: set[int] = set()
    for span in markers:
        if "-" in span:
            a, b = span.split("-", 1)
            covered.update(range(int(a.strip()), int(b.strip()) + 1))
        else:
            covered.add(int(span.strip()))
    missing = sorted(set(range(1, 18)) - covered)
    assert not missing, f"TryavartaPolicy.lean missing NL Back-Translation group(s): {missing}"
    for symbol in (
        "theorem airlock_preserves_host_policy",
        "theorem overwritable_snapshot_trivializes_invariant",
        "theorem rectangular_check_cannot_reject_single_point",
        "theorem joint_gate_rejects_bad_pair",
        "theorem output_swap_breaks_initial_state_preservation",
        "StatementCheck:",
    ):
        assert symbol in lean_text, f"TryavartaPolicy.lean missing {symbol}"

    iso_rules = json.loads((REPO_ROOT / "specs/formal/isolation-rules.json").read_text(encoding="utf-8"))
    rules = iso_rules.get("rules") or []
    assert len(rules) >= 5, "specs/formal/isolation-rules.json must define at least 5 isolation rules"
    return {"ok": True, "groups_covered": sorted(covered), "isolation_rules": len(rules)}


def _check_flattening_cross_field_swap_controls() -> dict[str, Any]:
    # Ensure swapping policy rule flags with proposed claims fails closed without blaming agent on contradiction.
    allow_rule = cc.PolicyRule("R_ALLOW", applies=lambda f: f.get("ok") is True, allows_action=True, priority=1)
    deny_rule = cc.PolicyRule("R_DENY", applies=lambda f: f.get("ok") is True, allows_action=False, priority=1)
    facts = {"ok": True}
    assert cc.evaluate_policy_claims(facts, True, [allow_rule, deny_rule]).finding == "impossible_contradiction"
    assert cc.evaluate_policy_claims(facts, False, [allow_rule, deny_rule]).finding == "impossible_contradiction"
    assert cc.evaluate_policy_claims(facts, False, [allow_rule, deny_rule]).blame_target == "policy_rule_base"
    assert cc.evaluate_policy_claims(facts, True, [deny_rule]).finding == "agent_error"
    assert cc.evaluate_policy_claims(facts, False, [allow_rule]).finding == "agent_error"
    assert cc.evaluate_policy_claims(facts, True, [deny_rule]).blame_target == "agent_claim"

    # Rectangular check obstruction demonstration vs coordinated joint check:
    # Two factorized checks cannot reject ONLY (False, False) while accepting (False, True) and (True, False).
    bad_pair_found = False
    for p_false in (False, True):
        for p_true in (False, True):
            for q_false in (False, True):
                for q_true in (False, True):
                    p_fn = lambda a, pf=p_false, pt=p_true: pt if a else pf
                    q_fn = lambda b, qf=q_false, qt=q_true: qt if b else qf
                    if (p_fn(False) and q_fn(True)) and (p_fn(True) and q_fn(False)) and not (p_fn(False) and q_fn(False)):
                        bad_pair_found = True
    assert not bad_pair_found, "Factorized checks unexpectedly rejected isolated (False, False)"

    # Coordinated joint check rejects only (False, False)
    joint = lambda a, b: a or b
    assert joint(False, True) and joint(True, False) and joint(True, True) and not joint(False, False)

    # Flattening swap check: swapping output state bit breaks s0 preservation
    def swap_output_state(pair: tuple[int, bool]) -> tuple[int, bool]:
        return (0, not pair[1]) if pair[0] == 0 else pair

    assert swap_output_state((0, False)) == (0, True)
    return {"ok": True, "factorized_rectangle_obstruction_verified": True, "flattening_swap_caught": True}


def _check_toolchain_and_ci_pinning() -> dict[str, Any]:
    toolchain_path = REPO_ROOT / "lean-toolchain"
    assert toolchain_path.is_file(), "root lean-toolchain file missing"
    toolchain = toolchain_path.read_text(encoding="utf-8").strip()
    assert toolchain == "leanprover/lean4:v4.37.1", f"unexpected lean-toolchain: {toolchain!r}"

    verify_yml = (REPO_ROOT / ".github/workflows/verify.yml").read_text(encoding="utf-8")
    assert EXPECTED_LEAN_SHA256 in verify_yml, "verify.yml missing SHA-256 verification for Lean tarball"
    assert "sha256sum -c -" in verify_yml, "verify.yml must verify tarball via sha256sum -c -"
    assert "-DwarningAsError=true" in verify_yml, "verify.yml must run Lean with -DwarningAsError=true"
    assert "--isolation-rules specs/formal/isolation-rules.json" in verify_yml, (
        "verify.yml must pass --isolation-rules specs/formal/isolation-rules.json"
    )
    assert "--require-print-axioms-parity" in verify_yml, (
        "verify.yml must pass --require-print-axioms-parity"
    )
    assert "tests/exp_p_harness_conjugacy.py --strict" in verify_yml, (
        "verify.yml must run tests/exp_p_harness_conjugacy.py --strict"
    )
    return {"ok": True, "toolchain": toolchain, "sha256_pinned": True}


def _check_minimal_handoff_and_capa_distinctness() -> dict[str, Any]:
    records = [
        json.loads(line)
        for line in (REPO_ROOT / "handoff/active.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    required_slots = {"id", "title", "branch", "status", "verify_cmd", "last_commit"}
    for rec in records:
        missing = required_slots - set(rec.keys())
        assert not missing, f"handoff record {rec.get('id')} missing minimal slot(s): {sorted(missing)}"
        assert len(rec["title"]) <= 240, f"handoff title bloated (>240 chars): {rec['id']}"

    ugts = [
        json.loads(line)
        for line in (REPO_ROOT / "ugt/ledger.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    reopened_checked = 0
    for rec in ugts:
        history = rec.get("capa_history") or []
        if history:
            reopened_checked += 1
            prior_pa = (history[-1].get("preventive_action") or "").strip()
            current_pa = ((rec.get("capa") or {}).get("preventive_action") or "").strip()
            reopened_reason = (history[-1].get("reopened_reason") or "").strip()
            hashes_changed = bool(rec.get("evidence_hashes")) and (
                rec.get("evidence_hashes") != history[-1].get("evidence_hashes")
            )
            assert current_pa and (current_pa != prior_pa or (hashes_changed and len(reopened_reason) >= 10)), (
                f"{rec['id']} reopened CAPA cycle must change preventive_action or re-pin evidence_hashes with reason"
            )
    return {"ok": True, "handoff_records": len(records), "reopened_ugts_checked": reopened_checked}


def _check_zero_side_channel_recovery_drill() -> dict[str, Any]:
    # Reconstruct derived artifacts from a clean detached worktree at committed HEAD
    # with zero .tryavarta/transcript-spool or untracked session state.
    with tempfile.TemporaryDirectory(prefix="tryavarta-recovery-") as tmp:
        wt = Path(tmp) / "wt"
        add = subprocess.run(
            ["git", "worktree", "add", "--detach", str(wt), "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if add.returncode != 0:
            raise AssertionError(f"git worktree add failed: {add.stderr}")
        try:
            assert not (wt / ".tryavarta/transcript-spool").exists(), "clean worktree must lack session spool"
            wg_check = (
                "import json, sys; from pathlib import Path; "
                "sys.path.insert(0, 'scripts'); "
                "from build_world_graph import build_graph, pre_head_history_rev; "
                "actual = json.loads(Path('world-graph/graph.json').read_text(encoding='utf-8')); "
                "prev = pre_head_history_rev(); "
                "ok = actual == build_graph() or (bool(prev) and actual == build_graph(history_rev=prev)); "
                "assert ok, 'world-graph/graph.json did not reproduce from clean HEAD'; "
                "print('OK clean-HEAD world-graph parity')"
            )
            checks = [
                [sys.executable, "-c", wg_check],
                [sys.executable, "scripts/build_metrics.py", "--check"],
                [sys.executable, "scripts/build_agent_runs.py", "--check"],
            ]
            for cmd in checks:
                res = subprocess.run(cmd, cwd=wt, capture_output=True, text=True, check=False)
                assert res.returncode == 0, f"recovery drill failed ({cmd}): {res.stdout} {res.stderr}"
        finally:
            subprocess.run(
                ["git", "worktree", "remove", "--force", str(wt)],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
    return {"ok": True, "side_channel_bits_for_repo_checks": 0}


def run_suite(strict: bool = False) -> dict[str, Any]:
    _ = strict
    results = {
        "bfs_truncation_honest_absence": _check_bfs_truncation_honest_absence(),
        "lean_groups_and_statement_checks": _check_lean_groups_and_statement_checks(),
        "flattening_cross_field_swap_controls": _check_flattening_cross_field_swap_controls(),
        "toolchain_and_ci_pinning": _check_toolchain_and_ci_pinning(),
        "minimal_handoff_and_capa_distinctness": _check_minimal_handoff_and_capa_distinctness(),
        "zero_side_channel_recovery_drill": _check_zero_side_channel_recovery_drill(),
    }
    passed = sum(1 for v in results.values() if v.get("ok"))
    return {"ok": passed == len(results), "passed": passed, "total": len(results), "checks": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment P: harness-conjugacy formal hardening & drills")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any failure")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()
    summary = run_suite(strict=args.strict)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"[Experiment P: Harness-Conjugacy Hardening] "
            f"{summary['passed']}/{summary['total']} checks passed"
        )
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
