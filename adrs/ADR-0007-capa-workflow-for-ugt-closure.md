# ADR-0007: Structured CAPA Workflow for UGT Closure

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-001`, `UGT-TRV-002`, `UGT-TRV-003`, `UGT-TRV-004`, `UGT-TRV-005`, `UGT-TRV-006`, `UGT-TRV-007`, `UGT-TRV-008`, `UGT-TRV-009`, `UGT-TRV-010`, `UGT-TRV-011`
- **Related Commit(s):** `75ea688bf6369ce6ed9b63f26ad41018c069ddae77fcb39081d89c8ca6c00aef`

## Context

During dogfooding of `scorpfromhell/tryavarta`, several defects recurred or lingered as ad-hoc notes because recording a `summary` and `outer_loop_fix` alone did not separate immediate patches from systemic root causes, deterministic preventive gates, or independent CI verification.

## Decision

Adopt a structured **CAPA (Corrective and Preventive Action)** workflow for closing gaps in [`ugt/ledger.jsonl`](../ugt/ledger.jsonl), documented in the RFD ([`README.md`](../README.md)) and interactive explainer ([`docs/enterprise_verification_engineering.html`](../docs/enterprise_verification_engineering.html), Section 3H):

1. **RCA (Root Cause Analysis):** Record `proximate_trigger`, `systemic_root_cause`, and `escaped_gate`.
2. **CA (Corrective Action):** Apply the immediate fix while keeping `status` at `shadow_trial` until Middle Loop CI confirms it.
3. **PA (Preventive Action):** Prefer deterministic gates/checks over prose-only rules in `agents.md`.
4. **VoE (Verification of Effectiveness):** Record `verification_of_effectiveness.status` (`pending`, `verified`, or `waived`) and `evidence_ref`. A `promoted` record carrying a `capa` object must have `verification_of_effectiveness.status == "verified"` and a non-null `evidence_ref` (enforced by [`scripts/verify_repo.py`](../scripts/verify_repo.py)).

The `capa` object in [`schemas/ugt-record.schema.json`](../schemas/ugt-record.schema.json) is **optional** so the minimal 11-field illustrative RFD examples (`examples/sample_ugt.json`, `examples/sample_ugt.jsonl`, `#ugt-jsonl-block`) remain backward-compatible.

## Consequences

- Every real gap in `ugt/ledger.jsonl` distinguishes immediate remediation from systemic prevention and independent verification.
- Promoted records cannot silently skip Verification of Effectiveness.
