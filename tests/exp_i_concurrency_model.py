#!/usr/bin/env python3
"""Experiment I: Bounded Concurrency State-Space Model (ADR-0018 / REQ-030).

Exhaustive BFS state-space explorer modeling concurrent multi-agent transitions on
Tryāvarta's shared governance ledgers (no external TLA+ JAR required):
1. Concurrent `ugt/ledger.jsonl` updates (in-place reopen vs. sibling insert under lease).
2. Concurrent PR pushes where one agent omits a session transcript (`UGT-TRV-011`).
3. HITL waiver expiry crossing promotion (`t_now > t_expiry` cannot promote).

Runs BOTH the guarded model (must reach 0 safety violations across all reachable
states) AND deliberate unguarded mutants (each mutant MUST produce a concrete
counterexample trace proving the invariant is non-vacuous).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from typing import Any, Callable

# State tuple:
# (a_lease, b_lease, sibling_dup, promoted, voe_verified, waiver_active, pr_no_transcript_merged, time_tick)
State = tuple[bool, bool, bool, bool, bool, bool, bool, int]


def _explore(
    *,
    enforce_lease: bool,
    enforce_sibling_check: bool,
    enforce_transcript_gate: bool,
    enforce_waiver_expiry: bool,
    max_time: int = 2,
) -> dict[str, Any]:
    init: State = (False, False, False, False, False, False, False, 0)
    queue: deque[tuple[State, list[str]]] = deque([(init, [])])
    visited: set[State] = {init}
    violations: list[dict[str, Any]] = []

    def is_violation(s: State) -> str | None:
        a_l, b_l, sib, prom, voe, waiver, pr_nt, t = s
        if a_l and b_l:
            return "dual_active_lease"
        if sib:
            return "sibling_ugt_duplicate_committed"
        if pr_nt:
            return "pr_merged_without_transcript"
        if prom and not voe and not waiver:
            return "promoted_without_voe_or_unexpired_waiver"
        return None

    while queue:
        s, trace = queue.popleft()
        err = is_violation(s)
        if err is not None:
            violations.append({"invariant": err, "state": s, "trace": trace})
            continue
        a_l, b_l, sib, prom, voe, waiver, pr_nt, t = s
        nexts: list[tuple[str, State]] = []

        # Lease acquisition / release for agents A and B
        if not a_l and (not enforce_lease or not b_l):
            nexts.append(("A_claim_lease", (True, b_l, sib, prom, voe, waiver, pr_nt, t)))
        if a_l:
            nexts.append(("A_release_lease", (False, b_l, sib, prom, voe, waiver, pr_nt, t)))
        if not b_l and (not enforce_lease or not a_l):
            nexts.append(("B_claim_lease", (a_l, True, sib, prom, voe, waiver, pr_nt, t)))
        if b_l:
            nexts.append(("B_release_lease", (a_l, False, sib, prom, voe, waiver, pr_nt, t)))

        # Sibling UGT upsert attempt by B while A works on same root cause
        if b_l and not sib:
            if not enforce_sibling_check:
                nexts.append(("B_insert_sibling_dup", (a_l, b_l, True, prom, voe, waiver, pr_nt, t)))

        # VoE verification and HITL waiver grant / expiry
        if a_l and not voe:
            nexts.append(("CI_verify_voe", (a_l, b_l, sib, prom, True, waiver, pr_nt, t)))
        if a_l and not waiver and t == 0:
            nexts.append(("HITL_grant_waiver", (a_l, b_l, sib, prom, voe, True, pr_nt, t)))
        if t < max_time:
            # Time tick: expires waiver if tick advances past expiry (t+1 >= 2).
            # Guarded model enforces UGT-TRV-021: a waiver-only promotion automatically reopens when expired.
            new_waiver = waiver and ((t + 1) < 2)
            new_prom = prom if (voe or new_waiver or not enforce_waiver_expiry) else False
            nexts.append((f"clock_tick_{t+1}", (a_l, b_l, sib, new_prom, voe, new_waiver, pr_nt, t + 1)))

        # Promotion attempt: guarded model requires VoE OR unexpired waiver
        if a_l and not prom:
            can_promote = voe or (waiver if enforce_waiver_expiry else (waiver or t >= 1))
            if can_promote:
                nexts.append(("promote_ugt", (a_l, b_l, sib, True, voe, waiver, pr_nt, t)))

        # Concurrent PR push without transcript (UGT-TRV-011)
        if not pr_nt and not enforce_transcript_gate:
            nexts.append(("merge_pr_no_transcript", (a_l, b_l, sib, prom, voe, waiver, True, t)))

        for label, ns in nexts:
            if ns not in visited:
                visited.add(ns)
                queue.append((ns, trace + [label]))

    return {
        "states_explored": len(visited),
        "violations": violations,
        "ok": len(violations) == 0,
    }


def run_models() -> dict[str, Any]:
    guarded = _explore(
        enforce_lease=True,
        enforce_sibling_check=True,
        enforce_transcript_gate=True,
        enforce_waiver_expiry=True,
    )
    mutants = {
        "drop_lease_lock": _explore(
            enforce_lease=False,
            enforce_sibling_check=True,
            enforce_transcript_gate=True,
            enforce_waiver_expiry=True,
        ),
        "drop_sibling_check": _explore(
            enforce_lease=True,
            enforce_sibling_check=False,
            enforce_transcript_gate=True,
            enforce_waiver_expiry=True,
        ),
        "drop_transcript_gate": _explore(
            enforce_lease=True,
            enforce_sibling_check=True,
            enforce_transcript_gate=False,
            enforce_waiver_expiry=True,
        ),
        "drop_waiver_expiry": _explore(
            enforce_lease=True,
            enforce_sibling_check=True,
            enforce_transcript_gate=True,
            enforce_waiver_expiry=False,
        ),
    }
    mutants_caught = {name: (not res["ok"]) for name, res in mutants.items()}
    return {
        "experiment": "exp_i_concurrency_model",
        "guarded": {
            "states_explored": guarded["states_explored"],
            "violations": len(guarded["violations"]),
            "ok": guarded["ok"],
        },
        "mutants": {
            name: {
                "states_explored": res["states_explored"],
                "caught": mutants_caught[name],
                "sample_invariant": res["violations"][0]["invariant"] if res["violations"] else None,
                "sample_trace": res["violations"][0]["trace"] if res["violations"] else [],
            }
            for name, res in mutants.items()
        },
        "passed": guarded["ok"] and all(mutants_caught.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment I: Bounded concurrency state-space model")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if guarded model fails or any mutant escapes")
    args = parser.parse_args()

    res = run_models()
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print("=== Experiment I: Bounded Concurrency State-Space Model (ADR-0018 / REQ-030) ===")
        g = res["guarded"]
        print(f"Guarded model: {g['states_explored']} reachable states, {g['violations']} violations ({'PASS' if g['ok'] else 'FAIL'})")
        for name, m in res["mutants"].items():
            status = "CAUGHT" if m["caught"] else "MISSED"
            print(f"  Mutant {name}: {status} via {m['sample_invariant']} ({' -> '.join(m['sample_trace'])})")

    if args.strict and not res["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
