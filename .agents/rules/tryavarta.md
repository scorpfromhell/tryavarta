# Tryāvarta Workspace Rule (Antigravity)

Always read and obey [`agents.md`](../../agents.md) before editing files or running commits in this repository:

- Archive **every** chat session verbatim in `transcripts/sessions/` + [`transcripts/index.jsonl`](../../transcripts/index.jsonl) (automated via `Stop` hook when `transcriptPath` is mounted; recorded via `in_session_verbatim` + honest-absence flag when absent). Never commit secrets or tokens.
- Record every significant architectural/governance decision as an ADR in `adrs/ADR-XXXX-*.md` + [`adrs/index.jsonl`](../../adrs/index.jsonl).
- Upsert every discovered gap (including mid-session doc/spec drift and CI failures, Rule 7) proactively into [`ugt/ledger.jsonl`](../../ugt/ledger.jsonl) with CAPA (`RCA -> CA -> PA -> VoE`; never wait to be asked, never duplicate IDs, never fabricate SCITT/COSE receipts).
- Keep [`world-graph/rtm.jsonl`](../../world-graph/rtm.jsonl) updated and regenerate [`world-graph/graph.json`](../../world-graph/graph.json) via `python3 scripts/build_world_graph.py --write`.
- Run `python3 scripts/verify_repo.py` before committing; never use `git commit --no-verify`; write detailed commit messages.
