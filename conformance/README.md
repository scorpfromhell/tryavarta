# Tryāvarta Portable Conformance Kit

Zero-dependency conformance runner ([`run_conformance.py`](run_conformance.py)) for any repository implementing the Tryāvarta verification contract ([`../docs/agent-implementation-guide.md`](../docs/agent-implementation-guide.md)).

## What It Checks

1. **Required Governance Artifacts:** `agents.md`, `SECURITY.md`, `schemas/ugt-record.schema.json`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl`, `adrs/index.jsonl`, `transcripts/index.jsonl`, and `scripts/verify_repo.py`.
2. **Honest Absence & CAPA Promotion Integrity:** Every `promoted` UGT record has `honest_absence_flag: false`, a non-null `attestation_ref`, and `capa.verification_of_effectiveness.status == "verified"` with a non-null `evidence_ref`. Every open/shadow UGT record has `honest_absence_flag: true` and `attestation_ref: null`.
3. **Transcript Honesty (`UGT-TRV-026`):** Entries declaring `capture_mode: "in_session_summary"` declare `verbatim_scope: "user_verbatim_assistant_summary"` and `native_transcript_available: false`.
4. **Discriminating Negative Controls (temp copy only — never mutates target repo):**
   - Mutates a copy to forge a `promoted` UGT with `honest_absence_flag: true` -> **must fail**.
   - Mutates a copy to forge a `promoted` UGT with `pending` VoE -> **must fail**.
   - Mutates a copy to forge an `in_session_summary` transcript falsely claiming `native_transcript_available: true` -> **must fail**.

## Clean-Room Adoption & Usage

Implementing this dogfooding setup in your own repository (in any language)? Start with the standalone specification and copy-paste agent prompt in [`CLEAN_ROOM_SPEC.md`](CLEAN_ROOM_SPEC.md).

```bash
# Self-check this repository
python3 conformance/run_conformance.py --repo . --strict

# Check your own clean-room implementation in another repository
python3 /path/to/tryavarta/conformance/run_conformance.py --repo /path/to/your-repo --strict
```
