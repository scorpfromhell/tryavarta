# ADR-0006: Verbatim Multi-Agent Chat Transcripts, ADRs & Connected App World Graph

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-005`, `UGT-TRV-006`, `UGT-TRV-009`, `UGT-TRV-010`, `UGT-TRV-011`
- **Related Commit(s):** `ef333012c1b22e859edd5b8da0f0e8c30f3eef4b648c9b028d2fd4dab6637c78`

## Context

In agent-assisted engineering, code and documentation changes are outcomes of multi-turn conversations whose reasoning, rejected alternatives, and operational friction otherwise vanish when a chat session closes. In addition, runtime sandboxes differ: local Antigravity and Copilot CLI/cloud hooks supply `transcriptPath` on stdin, whereas remote devbox sandboxes (`jetski_remote_agents_3p_devbox`) do not mount `.system_generated/logs/transcript.jsonl` inside the VM (`UGT-TRV-005`).

## Decision

1. **Verbatim Chat Transcripts (`transcripts/`):**
   - Index every coding-agent session in [`transcripts/index.jsonl`](../transcripts/index.jsonl) (validated by [`schemas/transcript-session.schema.json`](../schemas/transcript-session.schema.json)) pointing to a verbatim session file under `transcripts/sessions/TRN-YYYY-MM-DD-NNN.jsonl` with an exact SHA-256 digest (`transcript_sha256`).
   - Implement [`scripts/capture_transcript.py`](../scripts/capture_transcript.py), invoked automatically by Antigravity `Stop` and GitHub Copilot `agentStop` / `preCompact` / `sessionEnd` hooks when `transcriptPath` exists on disk, and usable via CLI for any other agent or remote runtime (`capture_mode: "in_session_verbatim"` with `native_transcript_available: false` per Honest Absence).
   - Enforce a **fail-closed secret scanner** in both `capture_transcript.py` and `verify_repo.py` so credentials, bearer headers, private keys, or platform tokens can never be committed inside transcripts.
2. **Architecture Decision Records (`adrs/`):**
   - Persist significant architectural and governance choices as Markdown ADRs (`adrs/ADR-XXXX-<slug>.md`) indexed in [`adrs/index.jsonl`](../adrs/index.jsonl) (validated by [`schemas/adr-record.schema.json`](../schemas/adr-record.schema.json)) with `file_sha256`, `session_ids`, `ugt_ids`, `artifacts`, and `commits`.
3. **Connected App World Graph (`world-graph/`):**
   - Maintain a Requirement Traceability Matrix ([`world-graph/rtm.jsonl`](../world-graph/rtm.jsonl)) and a deterministic graph ([`world-graph/graph.json`](../world-graph/graph.json)) built by [`scripts/build_world_graph.py`](../scripts/build_world_graph.py), connecting every artifact, requirement (`REQ-NNN`), ADR (`ADR-XXXX`), UGT gap (`UGT-TRV-NNN`), chat transcript (`TRN-...`), commit, and verifier check.
   - Verify graph freshness and 100% referential integrity in `scripts/verify_repo.py` (`--check`).

## Consequences

- Every chat session, architectural decision, gap record, and repository artifact forms a single auditable, drift-checked App World Graph.
- Storing verbatim transcripts in Git creates a clear secret-exposure risk; the fail-closed secret scanner is therefore a mandatory Middle Loop Gate 2A/2B check.
