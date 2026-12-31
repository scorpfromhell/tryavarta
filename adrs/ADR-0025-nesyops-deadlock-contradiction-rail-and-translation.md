# ADR-0025: Adopt NeSyOps Deadlock Checks, Policy-Contradiction Triad, NL Back-Translation, and RAIL Crosswalk

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed
- **Date:** 2026-12-31
- **Decision Makers:** Repository maintainer & coding agent (`antigravity`)
- **Session:** `TRN-2026-12-31-001`
- **Related UGTs:** `UGT-TRV-034`
- **Governed Artifacts:** `scripts/cognition_contracts.py`, `scripts/handoff.py`, `schemas/handoff-record.schema.json`, `schemas/ugt-record.schema.json`, `specs/formal/TryavartaPolicy.lean`, `tests/exp_n_nesyops_contracts.py`, `.github/workflows/verify.yml`, `docs/radar.html`, `docs/enterprise_verification_engineering.html`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `docs/saas-context-boundary.md`, `docs/assessment.html`, `docs/intent_first_development.html`, `README.md`, `agents.md`

## Context and Problem Statement

Comparing Tryāvarta `v0.0.8` against Luís C. Lamb's *NeSyOps* methodology (*AI Magazine*, 2026; 47:e70127, `doi:10.1002/aaai.70127`) confirmed strong architectural convergence while exposing four concrete gaps in Tryāvarta's dogfooding and RFD framing:

1. **Liveness / deadlock-freedom (`AG ¬Deadlock`):** [`tests/exp_i_concurrency_model.py`](../tests/exp_i_concurrency_model.py) verifies safety invariants only (`dual_active_lease`, `sibling_ugt_duplicate_committed`, `pr_merged_without_transcript`, `promoted_without_voe_or_unexpired_waiver`), not silent circular wait across multi-resource agent locks (Lamb's Dining Philosophers / ring-partition merge case).
2. **Policy contradiction (`Impossible`) vs. agent error:** [`scripts/cognition_contracts.py`](../scripts/cognition_contracts.py) distinguishes `UncoveredStateError` (`P = ∅`) and `PolicyTieError` (rank ties), while [`schemas/ugt-record.schema.json`](../schemas/ugt-record.schema.json) `capa.rca.error_layer` is pinned by [`tests/exp_l_cognition_contracts.py`](../tests/exp_l_cognition_contracts.py) under `UGT-TRV-030`. Adding AWS ARc's `Impossible` (contradictory policy rule base) requires an orthogonal field (`capa.rca.policy_finding`) rather than mutating the pinned `error_layer` enum.
3. **Stage 4 NL-to-formal translation fidelity:** Tryāvarta verifies spec completeness and EARS/GtWR syntax, yet does not require plain-NL back-translation comments alongside formal Lean 4 theorem sections for human review.
4. **RFD / Radar / RAIL alignment:** Neither [`docs/radar.html`](../docs/radar.html) nor Appendix B of [`docs/enterprise_verification_engineering.html`](../docs/enterprise_verification_engineering.html) cites NeSyOps (Lamb, 2026), the RAIL Principles (Chiatti et al., 2026), AWS ARc (An et al., 2026), VeriGuard (Miculicich et al., 2025), Verma et al. (2024), or the regulatory risk crosswalk (NIST AI RMF, EU AI Act, DO-178C / AC 25.1309-1A).

## Decision Drivers

* Preserve existing `UGT-TRV-027`..`031` pinned `evidence_hashes` without silently re-pinning `exp_i`, `exp_l`, or `exp_m`.
* Keep every runtime module pure Python 3.12 stdlib with zero sibling imports (`C == 0`) and keep `docs/radar.html` and `docs/enterprise_verification_engineering.html` 100% offline.
* Separate formal policy verdicts (`policy_finding`) from architectural root-cause layers (`error_layer`).
* Apply dogfooding lessons first (including honest discovery of pinned-hash constraints and local Lean 4 availability), then reflect verified findings in RFD docs, Radar, and HTML explainers.
* Follow Honest Absence: stay `Proposed` / `shadow_trial` until isolated `main` CI (`verify.yml` with `--require-lean --require-jsonschema`) succeeds.

## Considered Options

1. **[Chosen] Additive `exp_n` + `policy_finding` + canonical `handoff` resources + Lean 4 liveness/contradiction theorems + NL back-translation + RFD/Radar/HTML crosswalk**
2. Modify `exp_i_concurrency_model.py` and `capa.rca.error_layer` enum directly (reopening `UGT-TRV-027` and `UGT-TRV-030` and risking churn on unrelated pinned proofs)
3. Docs-only citation update without dogfooding deadlock-freedom or contradiction semantics

## Decision Outcome

Chosen option: **"[Chosen] Additive `exp_n` + `policy_finding` + canonical `handoff` resources + Lean 4 liveness/contradiction theorems + NL back-translation + RFD/Radar/HTML crosswalk"**, because it closes the real verification gaps while preserving every previously promoted `evidence_hashes` pin and orthogonalizing root-cause layer (`error_layer`) from formal verdict (`policy_finding`).

### Consequences

* **Good:** Adds exhaustive 3-agent ring deadlock verification (`AG ¬Deadlock`) with canonical resource-hierarchy lock ordering, explicit AWS ARc `Impossible` policy-contradiction semantics in Python/Lean/schema, mandatory plain-NL back-translation blocks across `TryavartaPolicy.lean`, and an honest RAIL qualitative profile across RFD/Radar/HTML.
* **Good:** Respects pinned `UGT-TRV-027` (`exp_i`), `UGT-TRV-030` (`exp_l`), and `UGT-TRV-031` (`exp_m`) contracts without disturbing prior CAPA closures.
* **Neutral / Trade-off:** Adds one new blocking CI suite (`tests/exp_n_nesyops_contracts.py`) and one new Open Question (`OQ-9`), increasing pinned `evidence_hashes` count from `13` to `14` and Lean 4 Core theorems from `21` to `25`.
* **Bad / Follow-up:** Formalization-cost vs. risk remains an open research question (`OQ-9`), and multi-agent lock ordering is enforced inside `handoff.py` metadata rather than across OS/remote-branch locks.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py), [`tests/exp_c_lean_differential.py`](../tests/exp_c_lean_differential.py) (`--require-lean --strict`), [`tests/exp_n_nesyops_contracts.py`](../tests/exp_n_nesyops_contracts.py) (`--strict`), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py), and `REQ-049..052` / `TC-049..052`.
* **CI Evidence:** Pending PR creation and `main` GitHub Actions run (`honest_absence_flag: true`, `status: "shadow_trial"` until verified in CI).
