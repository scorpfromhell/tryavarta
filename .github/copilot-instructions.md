# GitHub Copilot Repository Instructions

Follow the canonical dogfooding contract in [`agents.md`](../agents.md):

1. Run `python3 scripts/verify_repo.py` before committing; never fabricate passing results and never use `git commit --no-verify`.
2. Write detailed commit messages: imperative subject (>= 15 chars), blank line, and body (>= 30 chars) explaining *what*, *why*, verification run, and any `UGT-TRV-NNN` IDs.
3. Upsert every discovered gap into [`ugt/ledger.jsonl`](../ugt/ledger.jsonl) (update existing `id` in place or append next `UGT-TRV-NNN`). Never fabricate SCITT/COSE receipts; use `honest_absence_flag: true` and `attestation_ref: null` when unverified.
4. Keep `schemas/ugt-record.schema.json`, `examples/sample_ugt.json`, `examples/sample_ugt.jsonl`, `ugt/ledger.jsonl`, and `docs/enterprise_verification_engineering.html` in sync.
5. This repository uses Git **SHA-256** object format (64-character commit hashes); always use SHA-256-capable Node 24 GitHub Actions (e.g., `actions/checkout@v7`).
