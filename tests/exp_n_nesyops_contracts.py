#!/usr/bin/env python3
"""Experiment N: NeSyOps Dogfooding Contract Suite (ADR-0025 / UGT-TRV-034 / REQ-049..051).

Validates with zero external Python dependencies (except optional jsonschema under --strict):
1. Exhaustive 3-agent ring lock-acquisition BFS model (AG not Deadlock):
   - Unordered mutant (left-then-right) MUST reach the silent circular-wait deadlock
     A0 -> A1 -> A2 -> A0 (zero crashes, zero exceptions, all 3 agents stuck).
   - Guarded protocol (canonical lower-ID-first resource hierarchy) MUST explore all
     reachable states with 0 deadlocks and preserve mutual exclusion.
2. Handoff canonical resource-ordering validation (`scripts/handoff.py` + `schemas/handoff-record.schema.json`).
3. Policy contradiction (`Impossible`) triad in `scripts/cognition_contracts.py`
   (entailed, uncovered, impossible_contradiction, agent_error) — proving contradictory
   rules blame `policy_rule_base`, never `agent_claim`, and `capa.rca.policy_finding`
   is orthogonal to the pinned `capa.rca.error_layer` enum.
4. Stage 4 NL Back-Translation marker coverage across all 14 theorem groups in
   `specs/formal/TryavartaPolicy.lean` (plus header entries 12, 13, and 14).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import cognition_contracts as cc  # noqa: E402
import handoff  # noqa: E402

# 3-agent ring: agent i needs locks (left=i, right=(i+1)%3).
# Agent state: 0=idle, 1=holds_first, 2=holds_both (merging).
RingState = tuple[int, int, int, int, int, int]
# Tuple layout: (a0, a1, a2, lock0_owner, lock1_owner, lock2_owner); owner -1 = free.


def _lock_pair(agent: int, enforce_hierarchy: bool) -> tuple[int, int]:
    left = agent
    right = (agent + 1) % 3
    if enforce_hierarchy:
        return (min(left, right), max(left, right))
    return (left, right)


def _explore_ring_deadlock(*, enforce_hierarchy: bool) -> dict[str, Any]:
    init: RingState = (0, 0, 0, -1, -1, -1)
    queue: deque[tuple[RingState, list[str]]] = deque([(init, [])])
    visited: set[RingState] = {init}
    deadlocks: list[dict[str, Any]] = []
    mutex_violations = 0

    while queue:
        s, trace = queue.popleft()
        agents = s[:3]
        locks = list(s[3:])

        # Mutual exclusion check: count lock ownership matches agent states.
        expected_held = sum(agents)
        actual_held = sum(1 for owner in locks if owner != -1)
        if expected_held != actual_held:
            mutex_violations += 1

        nexts: list[tuple[str, RingState]] = []
        for i in range(3):
            first, second = _lock_pair(i, enforce_hierarchy)
            st = agents[i]
            if st == 0 and locks[first] == -1:
                na = list(agents)
                nl = list(locks)
                na[i] = 1
                nl[first] = i
                nexts.append((f"A{i}_acq_L{first}", (na[0], na[1], na[2], nl[0], nl[1], nl[2])))
            elif st == 1 and locks[second] == -1:
                na = list(agents)
                nl = list(locks)
                na[i] = 2
                nl[second] = i
                nexts.append((f"A{i}_acq_L{second}", (na[0], na[1], na[2], nl[0], nl[1], nl[2])))
            elif st == 2:
                na = list(agents)
                nl = list(locks)
                na[i] = 0
                nl[first] = -1
                nl[second] = -1
                nexts.append((f"A{i}_release", (na[0], na[1], na[2], nl[0], nl[1], nl[2])))

        if not nexts:
            deadlocks.append({"state": s, "trace": trace})
            continue

        for label, ns in nexts:
            if ns not in visited:
                visited.add(ns)
                queue.append((ns, trace + [label]))

    return {
        "enforce_hierarchy": enforce_hierarchy,
        "states_explored": len(visited),
        "deadlocks": deadlocks,
        "mutex_violations": mutex_violations,
        "ok": len(deadlocks) == 0 and mutex_violations == 0,
    }


def _check_deadlock_model() -> dict[str, Any]:
    unordered = _explore_ring_deadlock(enforce_hierarchy=False)
    ordered = _explore_ring_deadlock(enforce_hierarchy=True)
    assert not unordered["ok"] and len(unordered["deadlocks"]) >= 1, (
        "Unordered ring mutant must reach a circular-wait deadlock"
    )
    assert ordered["ok"] and ordered["mutex_violations"] == 0, (
        f"Canonical resource-hierarchy protocol must have 0 deadlocks and 0 mutex violations: {ordered}"
    )
    # Sample deadlock trace must show every agent holding 1 lock (state == 1) and blocked.
    sample = unordered["deadlocks"][0]
    assert sample["state"][:3] == (1, 1, 1), f"Unexpected deadlock agent states: {sample}"
    return {
        "ok": True,
        "unordered_states": unordered["states_explored"],
        "unordered_deadlocks": len(unordered["deadlocks"]),
        "unordered_sample_trace": sample["trace"],
        "ordered_states": ordered["states_explored"],
        "ordered_deadlocks": len(ordered["deadlocks"]),
    }


def _check_handoff_resources(strict: bool) -> dict[str, Any]:
    canon = handoff.canonicalize_resources(["ugt/ledger.jsonl", "handoff/active.jsonl", "ugt/ledger.jsonl"])
    assert canon == ["handoff/active.jsonl", "ugt/ledger.jsonl"], f"Unexpected canonical resources: {canon}"

    base_rec = {
        "id": "HND-990",
        "title": "Test canonical resource lock ordering",
        "branch": "feat/test-locks",
        "status": "claimable",
        "holder": None,
        "expires_utc": None,
        "completed_steps": ["Checkpointed"],
        "next_steps": ["Implement"],
        "verify_cmd": "python3 scripts/verify_repo.py",
        "updated_at": "2026-12-31T12:00:00Z",
    }
    good = dict(base_rec, resources=["handoff/active.jsonl", "ugt/ledger.jsonl"])
    unsorted = dict(base_rec, resources=["ugt/ledger.jsonl", "handoff/active.jsonl"])
    dup = dict(base_rec, resources=["handoff/active.jsonl", "handoff/active.jsonl"])

    handoff.validate_records([good], "fixture:good")
    for label, rec in (("unsorted", unsorted), ("dup", dup)):
        try:
            handoff.validate_records([rec], f"fixture:{label}")
            raise AssertionError(f"handoff.validate_records failed to reject {label} resources")
        except ValueError:
            pass

    schema = json.loads((REPO_ROOT / "schemas/handoff-record.schema.json").read_text(encoding="utf-8"))
    assert "resources" in schema["properties"]
    if strict:
        from jsonschema import Draft202012Validator

        val = Draft202012Validator(schema)
        val.validate(good)
        try:
            val.validate(dup)
            raise AssertionError("handoff schema failed to reject duplicate resources")
        except Exception:
            pass
    return {"ok": True, "canonical_example": canon}


def _check_policy_contradiction_triad(strict: bool) -> dict[str, Any]:
    # Airline-refund-style analogue (AWS ARc / NeSyOps Stage 5):
    # Rule 1: flight operated & did not travel -> deny
    # Rule 2: denied boarding -> allow (contradicts Rule 1!)
    # Rule 3: voucher accepted -> deny (sound rule; agent saying "allow" is agent_error)
    rules = [
        cc.PolicyRule("R1_operated_no_travel", lambda f: bool(f.get("operated") and not f.get("traveled")), False),
        cc.PolicyRule("R2_denied_boarding", lambda f: bool(f.get("denied_boarding")), True),
        cc.PolicyRule("R3_voucher_accepted", lambda f: bool(f.get("voucher_accepted")), False),
    ]

    # 1. Policy contradiction -> blames policy_rule_base regardless of proposed_allow
    for proposed in (True, False):
        res = cc.evaluate_policy_claims(
            {"operated": True, "traveled": False, "denied_boarding": True},
            proposed_allow=proposed,
            rules=rules,
        )
        assert res.finding == "impossible_contradiction" and res.blame_target == "policy_rule_base", res
        assert set(res.matched_rules) == {"R1_operated_no_travel", "R2_denied_boarding"}

    # raise_on_contradiction fails closed with PolicyContradictionError
    try:
        cc.evaluate_policy_claims(
            {"operated": True, "traveled": False, "denied_boarding": True},
            proposed_allow=True,
            rules=rules,
            raise_on_contradiction=True,
        )
        raise AssertionError("Expected PolicyContradictionError")
    except cc.PolicyContradictionError as exc:
        assert "R1_operated_no_travel" in exc.rule_ids and "R2_denied_boarding" in exc.rule_ids

    # 2. Sound policy, wrong agent claim -> agent_error
    err_res = cc.evaluate_policy_claims({"voucher_accepted": True}, proposed_allow=True, rules=rules)
    assert err_res.finding == "agent_error" and err_res.blame_target == "agent_claim", err_res

    # 3. Sound policy, matching agent claim -> entailed
    ok_res = cc.evaluate_policy_claims({"voucher_accepted": True}, proposed_allow=False, rules=rules)
    assert ok_res.finding == "entailed" and ok_res.blame_target == "none", ok_res

    # 4. Uncovered case -> uncovered
    unc_res = cc.evaluate_policy_claims({"weather_delay": True}, proposed_allow=True, rules=rules)
    assert unc_res.finding == "uncovered" and unc_res.blame_target == "policy_rule_base", unc_res

    # 5. Schema orthogonality: policy_finding exists without modifying pinned error_layer enum
    schema = json.loads((REPO_ROOT / "schemas/ugt-record.schema.json").read_text(encoding="utf-8"))
    rca_props = schema["properties"]["capa"]["properties"]["rca"]["properties"]
    hist_props = schema["properties"]["capa_history"]["items"]["properties"]["rca"]["properties"]
    expected_findings = {"sound", "uncovered", "ambiguous_tie", "impossible_contradiction", "agent_error"}
    expected_layers = {"transduction", "world_graph_linking", "symbolic_rule", "oracle", "infra_env", "process_governance"}
    assert set(rca_props["policy_finding"]["enum"]) == expected_findings
    assert set(hist_props["policy_finding"]["enum"]) == expected_findings
    assert set(rca_props["error_layer"]["enum"]) == expected_layers
    assert set(hist_props["error_layer"]["enum"]) == expected_layers
    if strict:
        from jsonschema import Draft202012Validator

        Draft202012Validator.check_schema(schema)
    return {"ok": True, "policy_findings": len(expected_findings), "error_layers_preserved": len(expected_layers)}


def _check_lean_nl_backtranslations() -> dict[str, Any]:
    lean_text = (REPO_ROOT / "specs/formal/TryavartaPolicy.lean").read_text(encoding="utf-8")
    for idx in (12, 13, 14):
        assert re.search(rf"^\s*{idx}\.\s+", lean_text, flags=re.MULTILINE), (
            f"TryavartaPolicy.lean header missing theorem group {idx}"
        )
    markers = re.findall(r"NL Back-Translation\s*\(([^)]+)\):", lean_text)
    covered: set[int] = set()
    for span in markers:
        if "-" in span:
            a, b = span.split("-", 1)
            covered.update(range(int(a.strip()), int(b.strip()) + 1))
        else:
            covered.add(int(span.strip()))
    missing = sorted(set(range(1, 15)) - covered)
    assert not missing, f"TryavartaPolicy.lean missing NL Back-Translation markers for group(s): {missing}"
    assert "theorem ring_hierarchy_no_3_cycle" in lean_text
    assert "theorem contradiction_not_agent_error" in lean_text
    assert "theorem agent_error_requires_sound_policy" in lean_text
    return {"ok": True, "groups_covered": sorted(covered), "marker_count": len(markers)}


def run_suite(strict: bool = False) -> dict[str, Any]:
    results = {
        "deadlock_model": _check_deadlock_model(),
        "handoff_resources": _check_handoff_resources(strict=strict),
        "policy_contradiction_triad": _check_policy_contradiction_triad(strict=strict),
        "lean_nl_backtranslations": _check_lean_nl_backtranslations(),
    }
    passed = sum(1 for v in results.values() if v.get("ok"))
    return {
        "experiment": "exp_n_nesyops_contracts",
        "passed": passed,
        "total": len(results),
        "ok": passed == len(results),
        "checks": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment N: NeSyOps dogfooding contract suite")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Require jsonschema and exit non-zero on failure")
    args = parser.parse_args()

    res = run_suite(strict=args.strict)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print("=== Experiment N: NeSyOps Contracts (ADR-0025 / REQ-049..051) ===")
        dm = res["checks"]["deadlock_model"]
        print(
            f"  PASS deadlock_model: unordered={dm['unordered_states']} states / {dm['unordered_deadlocks']} deadlock(s) "
            f"({' -> '.join(dm['unordered_sample_trace'])}); ordered={dm['ordered_states']} states / 0 deadlocks"
        )
        print(f"  PASS handoff_resources: canonical={res['checks']['handoff_resources']['canonical_example']}")
        pc = res["checks"]["policy_contradiction_triad"]
        print(
            f"  PASS policy_contradiction_triad: {pc['policy_findings']} findings, "
            f"{pc['error_layers_preserved']} error_layers preserved"
        )
        nl = res["checks"]["lean_nl_backtranslations"]
        print(f"  PASS lean_nl_backtranslations: {len(nl['groups_covered'])}/14 groups covered")
        print(f"exp_n_nesyops_contracts: {res['passed']}/{res['total']} passed (strict={args.strict})")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
