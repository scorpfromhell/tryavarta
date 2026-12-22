# GitHub Copilot Repository Instructions

Follow the canonical dogfooding contract and App World Graph specification in [`agents.md`](../agents.md):

1. **Verbatim Transcripts:** Every chat session must be stored verbatim under `transcripts/sessions/` and indexed in [`transcripts/index.jsonl`](../transcripts/index.jsonl) (hooks in [`.github/hooks/tryavarta-hooks.json`](hooks/tryavarta-hooks.json) auto-capture `transcriptPath` when mounted; otherwise record `in_session_verbatim` with `native_transcript_available: false`). Never commit secrets or credentials.
2. **ADRs:** Record every relevant architectural, process, or governance decision in `adrs/ADR-XXXX-*.md` and [`adrs/index.jsonl`](../adrs/index.jsonl), linked to sessions, UGT records, and artifacts.
3. **UGT Upserts:** Upsert every discovered gap into [`ugt/ledger.jsonl`](../ugt/ledger.jsonl) (update existing `id` in place or append next `UGT-TRV-NNN`). Never fabricate SCITT/COSE receipts; use `honest_absence_flag: true` and `attestation_ref: null` when unverified.
4. **App World Graph Sync:** Update [`world-graph/rtm.jsonl`](../world-graph/rtm.jsonl) and run `python3 scripts/build_world_graph.py --write` + `python3 scripts/verify_repo.py` before committing.
5. **Commits & CI:** Never bypass checks with `--no-verify`. Write detailed commit messages (imperative subject >= 15 chars, blank line, body >= 30 chars). This repository uses Git **SHA-256** object format (64-char SHAs); keep GitHub Actions on SHA-256-capable Node 24 majors (e.g., `actions/checkout@v7`).
