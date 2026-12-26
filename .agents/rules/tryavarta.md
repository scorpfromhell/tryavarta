# Tryāvarta Workspace Rule (Antigravity)

Always read and obey [`agents.md`](../../agents.md) before editing files or running commits in this repository:

- Archive **every** chat session in `transcripts/sessions/` + [`transcripts/index.jsonl`](../../transcripts/index.jsonl) (automated via `Stop` hook when `transcriptPath` is mounted; use `in_session_verbatim` only for word-for-word assistant text, or `in_session_summary` with `verbatim: false` on summarized entries per `UGT-TRV-026`, with `native_transcript_available: false`). Never commit secrets or tokens.
- Record every significant architectural/governance decision as an ADR in `adrs/ADR-XXXX-*.md` + [`adrs/index.jsonl`](../../adrs/index.jsonl).
- Upsert every discovered gap (including mid-session doc/spec drift and CI failures, Rule 7) proactively into [`ugt/ledger.jsonl`](../../ugt/ledger.jsonl) with CAPA (`RCA -> CA -> PA -> VoE`; never wait to be asked, never duplicate IDs, never fabricate SCITT/COSE receipts). **Exception:** for undisclosed security vulnerabilities, stop and follow [`SECURITY.md`](../../SECURITY.md) (overrides Rule 3.7).
- Keep [`world-graph/rtm.jsonl`](../../world-graph/rtm.jsonl) updated and regenerate [`world-graph/graph.json`](../../world-graph/graph.json) via `python3 scripts/build_world_graph.py --write`.
- Run `python3 scripts/verify_repo.py` before committing (and run what CI runs before opening/updating PRs); never use `git commit --no-verify`; write detailed commit messages.
- If the clone is shallow, run `git fetch --unshallow --tags origin` (`UGT-TRV-006`). Never edit `evidence_hashes` on a `promoted` UGT without reopening it in place and appending to `capa_history` (`UGT-TRV-018`). Keep `regen_tier: "clean_room_ready"` specs, AST mutation tests, and subprocess CLI checks (`exp_j`) synchronized (`agents.md` §12).
