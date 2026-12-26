# Tryāvarta Portable Conformance Kit

Zero-dependency conformance runner ([`run_conformance.py`](run_conformance.py)) for any repository implementing the Tryāvarta verification contract ([`../docs/agent-implementation-guide.md`](../docs/agent-implementation-guide.md)).

## What It Checks

1. **Required Governance Artifacts:** `agents.md`, `SECURITY.md`, `schemas/ugt-record.schema.json`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl`, `adrs/index.jsonl`, `transcripts/index.jsonl`, plus a **polyglot shared verifier** (`scripts/verify_repo.py`, `scripts/verify.sh`, `scripts/verify.ts`, `scripts/verify.mjs`, `scripts/verify.go`, `scripts/verify.rs`, `scripts/verify.ps1`, `Makefile`, or explicit `--verifier-path`).
2. **Honest Absence, CAPA Closure & `evidence_hashes` Freshness:** Every `promoted` UGT record has `honest_absence_flag: false`, a non-null `attestation_ref`, and `capa.verification_of_effectiveness.status == "verified"` with a non-null `evidence_ref`. Open/shadow records have `honest_absence_flag: true` and `attestation_ref: null`. Any pinned `evidence_hashes` SHA-256 digests are verified against disk.
3. **Transcript Honesty (`UGT-TRV-026`):** Entries declaring `capture_mode: "in_session_summary"` declare `verbatim_scope: "user_verbatim_assistant_summary"` and `native_transcript_available: false`.
4. **RTM Link Integrity (`REQ-033`):** Every `world-graph/rtm.jsonl` entry resolves `implementing_artifacts` on disk (inside repo root), `adr_ids` in `adrs/index.jsonl`, and `ugt_ids` in `ugt/ledger.jsonl`.
5. **Discriminating Controls (`6/6`, temp copy only — never mutates target repo):**
   - Positive baseline using non-Python `scripts/verify.sh` (proving polyglot auto-detection) -> **must pass**.
   - Forged `promoted` UGT with `honest_absence_flag: true` -> **must fail**.
   - Forged `promoted` UGT with `pending` VoE -> **must fail**.
   - Forged `in_session_summary` transcript claiming `native_transcript_available: true` -> **must fail**.
   - 1-line edit to a check file pinned in `evidence_hashes` (oracle rot) -> **must fail**.
   - Dangling `implementing_artifacts` path in `world-graph/rtm.jsonl` -> **must fail**.

## Clean-Room Adoption & Usage

Implementing this dogfooding setup in your own repository (in any language)? Start with the standalone specification and copy-paste agent prompt in [`CLEAN_ROOM_SPEC.md`](CLEAN_ROOM_SPEC.md).

```bash
# Self-check this repository
python3 conformance/run_conformance.py --repo . --strict

# Check your own clean-room implementation in another repository (any stack)
python3 /path/to/tryavarta/conformance/run_conformance.py --repo /path/to/your-repo --strict
python3 /path/to/tryavarta/conformance/run_conformance.py --repo /path/to/your-repo --verifier-path cmd/verify/main.go --strict
```
