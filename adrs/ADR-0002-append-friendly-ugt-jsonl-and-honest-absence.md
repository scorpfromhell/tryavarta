# ADR-0002: Append-Friendly JSONL UGT Schema & Honest-Absence Invariant

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-003`, `UGT-TRV-004`
- **Related Commit(s):** `e78930481a3922df391b8232e0c96fc4067f72fc98954b7a5bf6e1950b58e90a`, `86a8697b274ee46674b5fe40237efa627dbef3e1abd798ff6610373b2df07e9a`

## Context

Monolithic CSV or array-only gap trackers invite merge conflicts under concurrent multi-developer and multi-agent edits, and weak schemas allow placeholder strings or missing evidence to pass as verified receipts.

## Decision

1. Define a normative Draft 2020-12 JSON Schema in [`schemas/ugt-record.schema.json`](../schemas/ugt-record.schema.json) enforcing the 7-category taxonomy, 4-stage lifecycle (`signal_capture`, `proposal_review`, `shadow_trial`, `promoted`), and exact 64-hex SHA-256 receipt URI formatting (`attestation_ref`).
2. Enforce the **Honest Absence** conditional invariant via JSON Schema `if`/`then`/`else`:
   - `honest_absence_flag: true` requires `attestation_ref: null`.
   - `honest_absence_flag: false` requires a valid SHA-256 `attestation_ref` URI.
3. Maintain [`examples/sample_ugt.json`](../examples/sample_ugt.json) and [`examples/sample_ugt.jsonl`](../examples/sample_ugt.jsonl) in strict parity with the embedded `#ugt-jsonl-block` in [`docs/enterprise_verification_engineering.html`](../docs/enterprise_verification_engineering.html), while tracking real repository gaps in [`ugt/ledger.jsonl`](../ugt/ledger.jsonl).
4. Allow optional World Graph linking fields (`session_ids`, `related_adrs`, `related_artifacts`) in `ugt-record.schema.json` without breaking the 11-field core RFD example contract.

## Consequences

- Agents cannot silently truncate placeholder hashes (`UGT-TRV-003`) or fabricate SCITT/COSE receipts when evidence does not exist (`UGT-TRV-004`).
- Append-friendly `.jsonl` eliminates array bracket conflicts across parallel sessions and hooks.
