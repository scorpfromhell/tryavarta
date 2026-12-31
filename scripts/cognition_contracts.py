#!/usr/bin/env python3
"""Clean-room stdlib neurosymbolic contract primitives inspired by cognition (arXiv:2612.15388).

Zero external dependencies (Python 3.12 stdlib only) and zero imports from other repo
scripts so Structural Burden import cycles (C) remain 0.

Provides:
1. Language Transduction: EnumClassifier (multi-trial vote + confidence + bottom),
   ModelPopulator (strict typed schema check -> bottom), describe_facts / FactDescriber.
2. KADP Controller: 5-phase cycle (Elaborate -> Terminate -> Propose -> Rank -> Apply),
   UncoveredStateError (P = empty), PolicyTieError (rank tie = underspecified policy),
   and acyclic CompoundOperator (in_o allow-list isolation / out_o merge).
3. Snapshot Planner: BFS over immutable hashable frozenset World Graph snapshots
   returning either a valid-by-construction plan or an exhausted-frontier UnsolvableResult.
4. Evaluation Helpers: 95% Wilson score interval and multi-trial benchmark summary
   (mean, std, leaks, over_blocks, review_load).
"""

from __future__ import annotations

import math
import statistics
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

BOTTOM = None


class UncoveredStateError(RuntimeError):
    """Raised when KADP Propose yields P = empty (no admissible operator covers state)."""

    def __init__(self, state_summary: str) -> None:
        super().__init__(f"KADP uncovered state (P = empty): {state_summary}")
        self.state_summary = state_summary


class PolicyTieError(RuntimeError):
    """Raised when competing KADP operators tie at minimum rank (underspecified policy)."""

    def __init__(self, tied_operators: list[str], score: float) -> None:
        super().__init__(f"KADP rank tie at {score} among operators: {tied_operators}")
        self.tied_operators = tied_operators
        self.score = score


class PolicyContradictionError(RuntimeError):
    """Raised when applicable symbolic rules contradict each other (AWS ARc Impossible finding)."""

    def __init__(self, rule_ids: list[str], context: str = "") -> None:
        detail = f" ({context})" if context else ""
        super().__init__(f"Policy contradiction (Impossible): conflicting rules {rule_ids}{detail}")
        self.rule_ids = rule_ids
        self.context = context


@dataclass(frozen=True)
class PolicyRule:
    """Propositional symbolic rule mapping a state predicate to a required boolean conclusion."""

    rule_id: str
    applies: Callable[[Mapping[str, Any]], bool]
    allows_action: bool
    priority: int = 0


@dataclass(frozen=True)
class PolicyEvalResult:
    """Orthogonal formal policy verdict separating rule-base defects from agent errors."""

    finding: str  # "entailed" | "uncovered" | "ambiguous_tie" | "impossible_contradiction" | "agent_error"
    matched_rules: tuple[str, ...]
    allow_rules: tuple[str, ...]
    deny_rules: tuple[str, ...]
    blame_target: str  # "none" | "policy_rule_base" | "agent_claim"


def evaluate_policy_claims(
    facts: Mapping[str, Any],
    proposed_allow: bool,
    rules: Sequence[PolicyRule],
    *,
    raise_on_contradiction: bool = False,
) -> PolicyEvalResult:
    """Evaluate a proposed action against a separate symbolic rule base (NeSyOps Stage 5 / AWS ARc).

    Never guesses which conflicting rule prevails: contradictory applicable rules at the
    same highest priority return finding='impossible_contradiction' with blame_target='policy_rule_base'
    rather than blaming the agent claim.
    """
    matched = [r for r in rules if r.applies(facts)]
    if not matched:
        return PolicyEvalResult("uncovered", (), (), (), "policy_rule_base")

    best_priority = min(r.priority for r in matched)
    active = [r for r in matched if r.priority == best_priority]
    allow_ids = tuple(sorted(r.rule_id for r in active if r.allows_action))
    deny_ids = tuple(sorted(r.rule_id for r in active if not r.allows_action))
    all_ids = tuple(sorted(r.rule_id for r in active))

    if allow_ids and deny_ids:
        if raise_on_contradiction:
            raise PolicyContradictionError(list(all_ids), f"allow={list(allow_ids)} deny={list(deny_ids)}")
        return PolicyEvalResult("impossible_contradiction", all_ids, allow_ids, deny_ids, "policy_rule_base")

    entailed_allow = bool(allow_ids)
    if proposed_allow == entailed_allow:
        return PolicyEvalResult("entailed", all_ids, allow_ids, deny_ids, "none")
    return PolicyEvalResult("agent_error", all_ids, allow_ids, deny_ids, "agent_claim")


@dataclass(frozen=True)
class TransductionResult:
    """Result of interpret_T(u) in D_T union {bottom}."""

    value: Any
    confidence: float
    abstained: bool
    trials: int = 1
    reason: str = ""


class EnumClassifier:
    """Multi-trial majority-vote enum interpreter returning bottom on invalid or low-confidence runs."""

    def __init__(
        self,
        allowed: Sequence[str],
        *,
        min_confidence: float = 0.6,
        description: str = "",
    ) -> None:
        self.allowed = frozenset(allowed)
        self.min_confidence = min_confidence
        self.description = description

    def interpret(self, trial_outputs: Sequence[str | None]) -> TransductionResult:
        if not trial_outputs:
            return TransductionResult(BOTTOM, 0.0, True, 0, "no_trials")
        valid = [t for t in trial_outputs if isinstance(t, str) and t in self.allowed]
        if not valid:
            return TransductionResult(BOTTOM, 0.0, True, len(trial_outputs), "no_valid_option")
        winner, count = Counter(valid).most_common(1)[0]
        confidence = count / len(trial_outputs)
        if confidence < self.min_confidence:
            return TransductionResult(BOTTOM, confidence, True, len(trial_outputs), "low_agreement")
        return TransductionResult(winner, confidence, False, len(trial_outputs), "accepted")


class ModelPopulator:
    """Strict typed record populator rejecting invalid payloads to bottom."""

    def __init__(self, required_types: Mapping[str, type], *, allow_extra: bool = False) -> None:
        self.required_types = dict(required_types)
        self.allow_extra = allow_extra

    def interpret(self, candidate: Any) -> TransductionResult:
        if not isinstance(candidate, dict):
            return TransductionResult(BOTTOM, 0.0, True, 1, "not_an_object")
        if not self.allow_extra and set(candidate.keys()) - set(self.required_types.keys()):
            extra = sorted(set(candidate.keys()) - set(self.required_types.keys()))
            return TransductionResult(BOTTOM, 0.0, True, 1, f"unexpected_fields:{','.join(extra)}")
        for key, expected in self.required_types.items():
            if key not in candidate:
                return TransductionResult(BOTTOM, 0.0, True, 1, f"missing_field:{key}")
            val = candidate[key]
            if expected is int and isinstance(val, bool):
                return TransductionResult(BOTTOM, 0.0, True, 1, f"wrong_type:{key}")
            if not isinstance(val, expected):
                return TransductionResult(BOTTOM, 0.0, True, 1, f"wrong_type:{key}")
        return TransductionResult(dict(candidate), 1.0, False, 1, "schema_valid")


def describe_facts(facts: Sequence[str], *, limit: int = 20) -> str:
    """Deterministically render sorted ground facts as auditable human text."""
    ordered = sorted(facts)
    if not ordered:
        return "No grounded facts."
    shown = ordered[:limit]
    lines = [f"- {fact}" for fact in shown]
    if len(ordered) > limit:
        lines.append(f"- ... (+{len(ordered) - limit} more grounded facts)")
    return "\n".join(lines)


class FactDescriber:
    """Renders one target entity together with its linked context facts."""

    def describe(self, target_id: str, context_facts: Sequence[str]) -> str:
        relevant = sorted(f for f in context_facts if target_id in f)
        header = f"Grounded summary for {target_id} ({len(relevant)} linked fact(s)):"
        return f"{header}\n{describe_facts(relevant)}"


@dataclass(frozen=True)
class Operator:
    """KADP operator o = <name, precondition phi_o, effect psi_o, rank rho>."""

    name: str
    precondition: Callable[[dict[str, Any]], bool]
    apply_fn: Callable[[dict[str, Any]], dict[str, Any]]
    rank_fn: Callable[[dict[str, Any]], float] = lambda _s: 0.0


@dataclass
class KADPProcess:
    """Knowledge-Augmented Decision Process K = <S, eps, tau, O, rho>."""

    name: str
    elaborate: Callable[[dict[str, Any]], dict[str, Any]]
    terminate: Callable[[dict[str, Any]], bool]
    operators: list[Operator] = field(default_factory=list)
    fail_on_tie: bool = True
    max_cycles: int = 32

    def run(self, initial_state: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
        state = dict(initial_state)
        trace: list[str] = []
        for _ in range(self.max_cycles):
            state = self.elaborate(dict(state))
            if self.terminate(state):
                return state, trace
            proposals = [op for op in self.operators if op.precondition(state)]
            if not proposals:
                raise UncoveredStateError(f"{self.name}:{sorted(state.keys())}")
            scored = [(op.rank_fn(state), op) for op in proposals]
            best_score = min(score for score, _ in scored)
            tied = [op for score, op in scored if score == best_score]
            if self.fail_on_tie and len(tied) > 1:
                raise PolicyTieError([op.name for op in tied], best_score)
            chosen = tied[0]
            trace.append(chosen.name)
            state = chosen.apply_fn(dict(state))
        raise RuntimeError(f"KADP {self.name} exceeded max_cycles={self.max_cycles}")


def _assert_acyclic(root: KADPProcess, seen: frozenset[str] = frozenset()) -> None:
    if root.name in seen:
        raise ValueError(f"Cyclic KADP delegation detected involving {root.name!r}")
    next_seen = seen | {root.name}
    for op in root.operators:
        child = getattr(op, "child_kadp", None)
        if isinstance(child, KADPProcess):
            _assert_acyclic(child, next_seen)


class CompoundOperator(Operator):
    """Acyclic hierarchical operator psi_o = <C_o, in_o, out_o> with strict input allow-list."""

    def __init__(
        self,
        name: str,
        precondition: Callable[[dict[str, Any]], bool],
        child_kadp: KADPProcess,
        allowed_inputs: Sequence[str],
        out_merge: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]],
        *,
        forbidden_inputs: Sequence[str] = ("source_code", "git_history", "test_source"),
        rank_fn: Callable[[dict[str, Any]], float] = lambda _s: 0.0,
    ) -> None:
        self.child_kadp = child_kadp
        self.allowed_inputs = frozenset(allowed_inputs)
        self.forbidden_inputs = frozenset(forbidden_inputs)
        overlap = self.allowed_inputs & self.forbidden_inputs
        if overlap:
            raise ValueError(f"CompoundOperator {name!r} allow-list exposes forbidden keys: {sorted(overlap)}")

        def _delegate(parent_state: dict[str, Any]) -> dict[str, Any]:
            child_init = {k: parent_state[k] for k in self.allowed_inputs if k in parent_state}
            leaked = set(child_init.keys()) & self.forbidden_inputs
            if leaked:
                raise ValueError(f"Blind child state leak blocked: {sorted(leaked)}")
            child_final, _ = self.child_kadp.run(child_init)
            return out_merge(parent_state, child_final)

        super().__init__(name=name, precondition=precondition, apply_fn=_delegate, rank_fn=rank_fn)


def validate_hierarchy(root: KADPProcess) -> None:
    """Verify a KADP parent-child delegation graph is acyclic."""
    _assert_acyclic(root)


@dataclass(frozen=True)
class PlanAction:
    """Symbolic action over immutable World Graph fact sets."""

    name: str
    precondition: Callable[[frozenset[str]], bool]
    remove_facts: frozenset[str] = frozenset()
    add_facts: frozenset[str] = frozenset()
    cost: float = 1.0


@dataclass(frozen=True)
class PlanResult:
    """Result of BFS planning over immutable World Graph snapshots."""

    solvable: bool
    plan: tuple[str, ...]
    states_explored: int
    elapsed_ms: float
    final_facts: frozenset[str] | None = None
    status: str = "solvable"
    truncated: bool = False
    honest_absence_flag: bool = False


def plan_from_snapshot(
    initial_facts: frozenset[str],
    goal_fn: Callable[[frozenset[str]], bool],
    actions: Sequence[PlanAction],
    *,
    max_states: int = 10_000,
) -> PlanResult:
    """Run BFS over immutable hashable fact sets, distinguishing exhaustion from cutoff."""
    t0 = time.perf_counter()
    if goal_fn(initial_facts):
        return PlanResult(
            True,
            (),
            1,
            (time.perf_counter() - t0) * 1000.0,
            initial_facts,
            status="solvable",
            truncated=False,
            honest_absence_flag=False,
        )

    queue: deque[tuple[frozenset[str], tuple[str, ...]]] = deque([(initial_facts, ())])
    visited: set[frozenset[str]] = {initial_facts}

    while queue and len(visited) <= max_states:
        state, path = queue.popleft()
        for act in actions:
            if not act.precondition(state):
                continue
            nxt = (state - act.remove_facts) | act.add_facts
            if nxt in visited:
                continue
            nxt_path = (*path, act.name)
            if goal_fn(nxt):
                return PlanResult(
                    True,
                    nxt_path,
                    len(visited) + 1,
                    (time.perf_counter() - t0) * 1000.0,
                    nxt,
                    status="solvable",
                    truncated=False,
                    honest_absence_flag=False,
                )
            visited.add(nxt)
            queue.append((nxt, nxt_path))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if queue:
        return PlanResult(
            False,
            (),
            len(visited),
            elapsed_ms,
            None,
            status="unknown_budget_exhausted",
            truncated=True,
            honest_absence_flag=True,
        )
    return PlanResult(
        False,
        (),
        len(visited),
        elapsed_ms,
        None,
        status="unsolvable_exhausted",
        truncated=False,
        honest_absence_flag=False,
    )


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval (lo, hi) for a binomial proportion."""
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def compute_eval_summary(trials: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Summarize multi-trial evaluation results (correctness, leaks, over_blocks, review_load)."""
    if not trials:
        raise ValueError("trials must be non-empty")
    correct_vals = [float(t["correct"]) for t in trials]
    total_items = sum(int(t["total"]) for t in trials)
    total_correct = sum(int(t["correct"]) for t in trials)
    lo, hi = wilson_interval(total_correct, total_items)
    return {
        "trials": len(trials),
        "mean_correct": round(statistics.fmean(correct_vals), 3),
        "std_correct": round(statistics.pstdev(correct_vals), 3) if len(correct_vals) > 1 else 0.0,
        "accuracy": round(total_correct / total_items, 4) if total_items else 0.0,
        "wilson_95_ci": [round(lo, 4), round(hi, 4)],
        "mean_leaks": round(statistics.fmean(float(t["leaks"]) for t in trials), 3),
        "mean_over_blocks": round(statistics.fmean(float(t["over_blocks"]) for t in trials), 3),
        "mean_review_load": round(statistics.fmean(float(t["review_load"]) for t in trials), 3),
    }
