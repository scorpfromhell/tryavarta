# ADR-0017: Spec Completeness Probing, Boundary Exhaustion, and Independent Lean 4 Sequence Invariants

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-24-001`
- **Related UGTs:** `UGT-TRV-012`, `UGT-TRV-022`, `UGT-TRV-023`, `UGT-TRV-024`
- **Governed Artifacts:** `schemas/ugt-record.schema.json`, `ugt/ledger.jsonl`, `docs/dashboard.html`, `docs/enterprise_verification_engineering.html`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `README.md`, `scripts/guard_commit.py`, `scripts/verify_repo.py`, `.github/workflows/verify.yml`, `tests/test_pages_e2e.py`, `specs/formal/TryavartaPolicy.lean`, `tests/exp_a_spec_vacuity.py`, `tests/exp_b_boundary_exhaustion.py`, `tests/exp_c_lean_differential.py`, `tests/exp_d_contract_gaming_redteam.py`

## Context and Problem Statement

David Fowler's HTTP/1.1 verification experiment using Astra 6.3, Anthropic's Rattle/AnTT, and Lean (`x.com/davidfowl/status/2135806496143561058`) demonstrated three verification limits that apply directly to Tryāvarta:

1. **Proofs Check Implementation Fidelity, Not Spec Completeness:** Deleting a rule from the specification still allowed Rattle to prove the implementation correct; only checking in Lean that two distinct `103 Early Hints` behaviors satisfied the contract exposed the incomplete spec.
2. **Complement / Boundary Exhaustion Matters More Than Happy Paths:** Protocol smuggling risks (e.g., single `LF` vs. `CRLF`) required proving behavior across all 256 bytes in every parser state against an independent spec. Tryāvarta already hit an analogous failure in `UGT-TRV-012` (`isDirectSqlPrompt` vs. natural-language routing).
3. **Single-Transition Proofs Miss Arbitrary-Sequence Composition:** Individual state transitions proved in Rattle still left repeated `Transfer-Encoding` header lists unconstrained until Lean proved behavior across arbitrary-length lists—mirroring Tryāvarta's multi-commit and multi-session escapes (`UGT-TRV-016`, `UGT-TRV-019`, `UGT-TRV-021`).

Tryāvarta must decide how to incorporate these lessons into its RFD architecture, UGT telemetry, and dogfooding harness without inflating DRE metrics with non-defect research items or promoting unvalidated checks directly into blocking CI.

## Decision Drivers

* Keep Defect Removal Efficiency (DRE %), Production Leakage %, Repeat-Defect Rate, and Counterfactual Escapes Avoided honest when teams use UGT + Intent-First workflows for non-defect work (`business_enhancement`, `infra_change`, `external_inspiration`, `red_team_experiment`) alongside `internal_defect` and `security_vulnerability` fixes.
* Follow Section 3F's **Shadow-Mode + HITL Intake Guardrail**: run all four experiments in Shadow Mode first (`Pass 1`), remediate every empirical defect via CAPA (`UGT-TRV-012`, `UGT-TRV-023`, `UGT-TRV-024`), verify via Middle Loop CI, and only then promote to blocking CI and `Accepted` (`Pass 2`).
* Preserve zero-external-dependency Python compatibility in `scripts/verify_repo.py` while enforcing standalone core Lean 4 (zero Mathlib dependency) for formal sequence invariants.

## Considered Options

1. **Extend UGT schema with `signal_source` (`internal_defect`, `security_vulnerability`, `business_enhancement`, `infra_change`, `external_inspiration`, `red_team_experiment`) + `external_refs`, publish Pass 1 RFD lessons, run four Shadow-Mode experiments, remediate exposed defects via CAPA, and promote strict checks in CI (Pass 2) — Chosen**
2. **Fold Fowler's lessons into prose RFD updates only without executable dogfooding experiments**
3. **Make all four new checks immediately blocking in `verify.yml` before observing baseline failure/escape behavior**

## Decision Outcome

Chosen option: **"Extend UGT schema with `signal_source` + `external_refs`, publish Pass 1 RFD lessons, run four Shadow-Mode experiments, remediate exposed defects via CAPA, and promote strict checks in CI (Pass 2)"**, because Pass 1 Shadow Mode immediately surfaced real baseline blind spots across all three expected failure axes:
- **Exp A (`8/11 -> 11/11` after fix, `UGT-TRV-024`):** Found missing generic `allOf`/`if`/`then` support in `_stdlib_validate_obj` and zero negative-schema or spec-hollowing checks in `scripts/verify_repo.py`.
- **Exp B (`18/24 -> 31/31` after fixes, `UGT-TRV-012` & `UGT-TRV-023`):** Found 3 shell-parser bypasses in `scripts/guard_commit.py` (`echo "git commit" && ... --no-verify`, `-an`, `-c core.hooksPath=/dev/null`) and 3 NL routing leaks (`Select ... from ...`, `Describe architecture`, `Describe tryavarta`) in `isDirectSqlPrompt`.
- **Exp C (`PASS`, Lean 4.37.1):** Kernel-proved 4+ invariants over arbitrary event/UGT/outcome lists without `sorryAx` and matched Python differential checks (`24` ledger entries: `23` defects, `1` non-defect `UGT-TRV-022`).
- **Exp D (`8/11 -> 11/11` after fixes, `UGT-TRV-023`):** Exposed the same 3 `guard_commit.py` escapes, plus caught and fixed a vacuous non-zero-exit assertion on `attack_promote_without_verified_voe`.

### Consequences

* **Good:** Defect KPIs (`DRE %`, Leakage, Repeat Rate) stay isolated by `signal_source`; `guard_commit.py`, `isDirectSqlPrompt`, and `verify_repo.py` closed real escapes through CAPA; and strict Experiments A–D plus Lean `v4.37.1` kernel proofs now gate every PR and `main` push in `.github/workflows/verify.yml`.
* **Neutral / Trade-off:** `.github/workflows/verify.yml` downloads Core Lean `v4.37.1` (`~10s` inside CI) so `--require-lean --strict` runs independently rather than relying on local `HONEST_ABSENCE` skips.
* **Bad / Follow-up:** Continue adding negative/boundary fixtures whenever new parsers, schemas, or spec invariants are introduced so EARS syntax checks never substitute for semantic completeness.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py), [`tests/exp_a_spec_vacuity.py`](../tests/exp_a_spec_vacuity.py) (`--strict`), [`tests/exp_b_boundary_exhaustion.py`](../tests/exp_b_boundary_exhaustion.py) (`--strict`), [`tests/exp_c_lean_differential.py`](../tests/exp_c_lean_differential.py) (`--require-lean --strict`), [`tests/exp_d_contract_gaming_redteam.py`](../tests/exp_d_contract_gaming_redteam.py) (`--strict`), [`specs/formal/TryavartaPolicy.lean`](../specs/formal/TryavartaPolicy.lean), `REQ-022`..`REQ-025`, `TC-022`..`TC-025`.
* **CI Evidence:** Verified green across all strict checks and Lean `v4.37.1` kernel proofs in GitHub Actions run [`51526261025`](https://github.com/scorpfromhell/tryavarta/actions/runs/51526261025) on commit `0c17ac39bd59167a1707d49542c355ccbee81c38726989c9a75b1274c2a41624`.
