# ADR-0019: Clean-Room Module Regeneration and AST-Based Mutation Verification

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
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

Chosen option: **"Empirical clean-room regeneration + CAPA spec tightening + AST mutation upgrade"** (**Accepted** after Wave 3 `100%` blinded parity and green Pass 1 CI run [`51963364116`](https://github.com/scorpfromhell/tryavarta/actions/runs/51963364116)).

### Consequences

* **Good:** Exposed 7 missing `DRIFT_OR_FIX_RE` keywords, `CI_RUN_RE` boundary ambiguity, a Python 3.12 `Path.read_text(newline=...)` bug caught by subprocess CLI checks, and 3 oracle-coupling issues (`exp_b`, `exp_d`, `exp_e` `M01`–`M10`), resolving all in specs/oracles prior to Wave 3 (`31/31`, `13/13`, `24/24` AST, `35/35` probes, CLI `(0,1,2,2)` on both runs).
* **Neutral / Trade-off:** Adds explicit behavioral specification overhead in `specs/lld/` for modules tagged `regen_tier: "clean_room_ready"`.
* **Bad / Follow-up:** Both runs per wave used the same model family (`inherit`); remote subagent transcript logs are not mounted locally (`UGT-TRV-005`). Generalization beyond bounded stdlib modules remains untested.

## Confirmation

* **Verifying Oracle(s):** [`tests/exp_b_boundary_exhaustion.py`](../tests/exp_b_boundary_exhaustion.py), [`tests/exp_d_contract_gaming_redteam.py`](../tests/exp_d_contract_gaming_redteam.py), AST-based [`tests/exp_e_mutation_testing.py`](../tests/exp_e_mutation_testing.py), [`tests/exp_j_clean_room_contract.py`](../tests/exp_j_clean_room_contract.py), `REQ-035`, `TC-035`.
* **CI Evidence:** Pass 1 commit `9689163ca23e0f250b6713277bd43a316a93569dd83948c04a44791c4553f341`, GitHub Actions run [`51963364116`](https://github.com/scorpfromhell/tryavarta/actions/runs/51963364116) (`pass`, 1m13s). `UGT-TRV-028` promoted at `claim_level: "tested"`.
