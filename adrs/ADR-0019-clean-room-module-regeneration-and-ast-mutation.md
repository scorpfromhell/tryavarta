# ADR-0019: Clean-Room Module Regeneration and AST-Based Mutation Verification

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision Makers:** scorpfromhell (repo maintainer), Antigravity (Inner Loop agent)
- **Session:** `TRN-2026-12-26-002`
- **Related UGTs:** `UGT-TRV-028`
- **Governed Artifacts:** `scripts/check_commit_msg.py`, `experiments/clean-room-regen-plan.md`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`, `world-graph/rtm.jsonl`, `tests/exp_e_mutation_testing.py`, `conformance/CLEAN_ROOM_SPEC.md`, `.github/workflows/clean-room-regen-drill.yml`

## Context and Problem Statement

Motivated by discussion with Simon Martinelli (`@simas_ch`, creator of the AI Unified Process) on whether specs-as-single-source-of-truth require deterministic model-driven code generation (MDSD), Tryāvarta defines a 3-layer **Intent-First Development** experiment in [`experiments/clean-room-regen-plan.md`](../experiments/clean-room-regen-plan.md):

- **Layer A (Pure MDSD):** Derived artifacts (`world-graph/graph.json`, `metrics/*.jsonl`) stay 100% deterministically compiled from canonical sources.
- **Layer B (Durable Contract & Oracle Layer):** Requirements (`specs/srs/`), ADRs (`adrs/`), schemas (`schemas/`), `ugt/ledger.jsonl` (including `capa_history`), and executable checks (`exp_a`–`exp_i`, `conformance/run_conformance.py`).
- **Layer C (Regenerable Implementation Layer):** Small, isolated pure-logic modules bounded by Layer B, starting with [`scripts/check_commit_msg.py`](../scripts/check_commit_msg.py).

We need to empirically test whether a bounded module can be deleted and regenerated cold by independent blinded coding agents given *only* its durable specs, relevant `UGT`/`CAPA` records, and public interface signature — and determine what spec gaps, oracle gaps, or mutation-testing snippet coupling surface in the process.

## Decision Drivers

* Test the falsifiable clean-room regeneration hypothesis empirically rather than asserting it prose-first.
* Preserve strict blinding during regeneration (no access to original `scripts/check_commit_msg.py`, Git history on that file, or `tests/exp_*.py`).
* Triage behavioral failures as **spec/oracle gaps** via UGT/CAPA before regenerating (never hand-patching generated code).
* Keep deterministic checks (`exp_b`, `exp_d`, `exp_e`, `verify_repo.py`) as the independent Middle Loop verifier, and migrate brittle snippet-matching mutants to AST-based mutations if equivalent regenerations trigger false mismatches.
* Maintain full SHA-256 Git, `world-graph`, and honest-absence compliance (`UGT-TRV-026`, `ADR-0014`, `ADR-0018`).

## Considered Options

1. **Empirical clean-room regeneration + CAPA spec tightening + AST mutation upgrade — Chosen (pending experiment outcome)**
2. **Pure deterministic MDSD/DSL code generation for governance scripts** — higher DSL/tooling tax than Python modules warrant, though Layer A derived artifacts already use deterministic codegen.
3. **Do nothing / rely solely on prose claims of code ephemerality** — fails Tryāvarta's empirical verification standard.

## Decision Outcome

Chosen option: **"Empirical clean-room regeneration + CAPA spec tightening + AST mutation upgrade"** (currently **Proposed** until both blinded regenerations and CI verification complete).

### Consequences

* **Good:** Exposes undocumented behavior in durable specs and surfaces brittle snippet coupling in mutation tests.
* **Neutral / Trade-off:** Adds explicit behavioral specification overhead in `specs/` for modules tagged `regen_tier: "clean_room_ready"`.
* **Bad / Follow-up:** Any behavioral failure or snippet-coupling finding discovered during the experiment must be tracked honestly in `ugt/ledger.jsonl` and resolved before graduation.

## Confirmation

* **Verifying Oracle(s):** [`tests/exp_b_boundary_exhaustion.py`](../tests/exp_b_boundary_exhaustion.py), [`tests/exp_d_contract_gaming_redteam.py`](../tests/exp_d_contract_gaming_redteam.py), [`tests/exp_e_mutation_testing.py`](../tests/exp_e_mutation_testing.py), held-out adversarial probes, `REQ-035`, `TC-035`.
* **CI Evidence:** Pending Pass 1 -> green CI -> Pass 2 graduation (`UGT-TRV-028` remains `shadow_trial` with `honest_absence_flag: true` and `claim_level: "specified"`).
