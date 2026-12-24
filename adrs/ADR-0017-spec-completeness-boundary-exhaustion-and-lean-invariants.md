# ADR-0017: Spec Completeness Probing, Boundary Exhaustion, and Independent Lean 4 Sequence Invariants

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed
- **Date:** 2026-12-24
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-24-001`
- **Related UGTs:** `UGT-TRV-022`
- **Governed Artifacts:** `schemas/ugt-record.schema.json`, `ugt/ledger.jsonl`, `docs/dashboard.html`, `docs/enterprise_verification_engineering.html`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `README.md`, `specs/formal/TryavartaPolicy.lean`, `tests/exp_a_spec_vacuity.py`, `tests/exp_b_boundary_exhaustion.py`, `tests/exp_c_lean_differential.py`, `tests/exp_d_contract_gaming_redteam.py`

## Context and Problem Statement

David Fowler's HTTP/1.1 verification experiment using Astra 6.3, Anthropic's Rattle/AnTT, and Lean (`x.com/davidfowl/status/2135806496143561058`) demonstrated three verification limits that apply directly to Tryāvarta:

1. **Proofs Check Implementation Fidelity, Not Spec Completeness:** Deleting a rule from the specification still allowed Rattle to prove the implementation correct; only checking in Lean that two distinct `103 Early Hints` behaviors satisfied the contract exposed the incomplete spec.
2. **Complement / Boundary Exhaustion Matters More Than Happy Paths:** Protocol smuggling risks (e.g., single `LF` vs. `CRLF`) required proving behavior across all 256 bytes in every parser state against an independent spec. Tryāvarta already hit an analogous failure in `UGT-TRV-012` (`isDirectSqlPrompt` vs. natural-language routing).
3. **Single-Transition Proofs Miss Arbitrary-Sequence Composition:** Individual state transitions proved in Rattle still left repeated `Transfer-Encoding` header lists unconstrained until Lean proved behavior across arbitrary-length lists—mirroring Tryāvarta's multi-commit and multi-session escapes (`UGT-TRV-016`, `UGT-TRV-019`, `UGT-TRV-021`).

Tryāvarta must decide how to incorporate these lessons into its RFD architecture, UGT telemetry, and dogfooding harness without inflating DRE metrics with non-defect research items or promoting unvalidated checks directly into blocking CI.

## Decision Drivers

* Keep Defect Removal Efficiency (DRE %), Production Leakage %, Repeat-Defect Rate, and Counterfactual Escapes Avoided honest when teams use UGT + Intent-First workflows for non-defect work (`business_enhancement`, `infra_change`, `external_inspiration`, `red_team_experiment`) alongside `internal_defect` and `security_vulnerability` fixes.
* Follow Section 3F's **Shadow-Mode + HITL Intake Guardrail**: run all four experiments in Shadow Mode first (`ADR-0017` `Proposed`, `UGT-TRV-022` `shadow_trial`, `honest_absence_flag: true`) and perform a two-pass RFD update (pre-experiment hypothesis vs. post-experiment empirical findings).
* Preserve zero-external-dependency Python compatibility in `scripts/verify_repo.py` while evaluating standalone core Lean 4 (zero Mathlib dependency) for formal sequence invariants.

## Considered Options

1. **Extend UGT schema with `signal_source` (`internal_defect`, `security_vulnerability`, `business_enhancement`, `infra_change`, `external_inspiration`, `red_team_experiment`) + `external_refs`, publish Pass 1 RFD lessons, and run four Shadow-Mode dogfooding experiments — Chosen**
2. **Fold Fowler's lessons into prose RFD updates only without executable dogfooding experiments**
3. **Make all four new checks immediately blocking in `verify.yml` before observing baseline failure/escape behavior**

## Decision Outcome

Chosen option: **"Extend UGT schema with `signal_source` + `external_refs`, publish Pass 1 RFD lessons, and run four Shadow-Mode dogfooding experiments"**, because it keeps defect DRE metrics unpolluted across all enterprise work streams, captures real baseline weaknesses in Tryāvarta's own validators/parsers/routers before remediation, and cleanly separates pre-experiment RFD claims (Pass 1) from post-experiment verified evidence (Pass 2).

### Consequences

* **Good:** Separates proactive horizon intakes from real defects in the Observatory; empirically tests `verify_repo.py`, `guard_commit.py`, `check_commit_msg.py`, `docs/dashboard.html`, and UGT/PAC-2026 state transitions against adversarial boundaries and Lean 4 proofs.
* **Neutral / Trade-off:** `ADR-0017` stays `Proposed` and `UGT-TRV-022` stays `shadow_trial` (`honest_absence_flag: true`) until experiments conclude, remediations land, and Pass 2 syncs verified CI evidence.
* **Bad / Follow-up:** Any real parser, validator, or hook vulnerabilities exposed by Experiments A–D must be logged/fixed and verified in CI before Pass 2 graduation.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py), [`tests/exp_a_spec_vacuity.py`](../tests/exp_a_spec_vacuity.py), [`tests/exp_b_boundary_exhaustion.py`](../tests/exp_b_boundary_exhaustion.py), [`tests/exp_c_lean_differential.py`](../tests/exp_c_lean_differential.py), [`tests/exp_d_contract_gaming_redteam.py`](../tests/exp_d_contract_gaming_redteam.py), [`specs/formal/TryavartaPolicy.lean`](../specs/formal/TryavartaPolicy.lean), `REQ-022`..`REQ-025`, `TC-022`..`TC-025`.
* **CI Evidence:** Pending Pass 2 experimental conclusion and Middle Loop CI verification (`honest_absence_flag: true`).
