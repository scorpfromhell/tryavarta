# ADR-0022: Machine-Readable Multi-Agent WIP Handoff & Lease Ledger (`handoff/active.jsonl`)

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-29
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-29-001`
- **Related UGTs:** `UGT-TRV-031`
- **Governed Artifacts:** `schemas/handoff-record.schema.json`, `handoff/active.jsonl`, `scripts/handoff.py`, `scripts/session_context.py`, `scripts/verify_repo.py`, `tests/exp_m_handoff_contract.py`, `agents.md`, `specs/lld/LLD-verifier-and-observatory.md`, `.github/workflows/verify.yml`

## Context and Problem Statement

When a coding agent hits a usage/quota limit mid-turn (observed directly during the Dec 26–28 pause on PR #19), three gaps prevent another human or AI agent (GitHub Copilot, Claude Code, Codex, Cursor, Gemini CLI) from resuming cleanly:

1. Uncommitted edits inside a paused remote VM are invisible until pushed to GitHub.
2. `agents.md` Rule 11 defines `claimable` / `claimed` / `blocked` leases with UTC expiry in prose only — there is no machine-readable active-WIP checkpoint file.
3. `scripts/session_context.py` emits static dogfooding reminders and shallow-clone warnings, without automatically surfacing open handoffs or expired leases that are ready for immediate takeover.

How should Tryāvarta make mid-flight WIP handoffs discoverable, lease-safe, and takeover-ready across heterogeneous humans and coding agents with zero external infrastructure?

## Decision Drivers

* Keep implementation Python 3.12 standard-library only with zero new dependencies and zero import cycles (`C == 0`).
* Preserve full backward compatibility with `tests/exp_k_session_context_contract.py` (`14/14` unchanged) and `UGT-TRV-029` pinned `evidence_hashes`.
* Enforce Rule 11 lease integrity deterministically (never allow an active unexpired lease to be silently overwritten; allow automatic takeover once `now_utc > expires_utc`).
* Follow Honest Absence: never leave ownerless `claimed` leases or pretend remote-VM uncommitted files exist on GitHub.

## Considered Options

1. **Append-friendly `handoff/active.jsonl` + Draft 2020-12 schema + stdlib `scripts/handoff.py` CLI + cwd-scoped surfacing in `scripts/session_context.py` + blocking `tests/exp_m_handoff_contract.py` — Chosen**
2. **Prose-only `HANDOFF.md` checklist (no schema, no expiry enforcement, no `SessionStart` surfacing)**
3. **External database / issue-tracker API lock service (adds auth, vendor coupling, and non-offline failure modes)**

## Decision Outcome

Chosen option: **"Option 1 — `handoff/active.jsonl` + schema + `scripts/handoff.py` + `session_context.py` surfacing + `exp_m`"**, because it keeps WIP state versioned right inside Git alongside `ugt/`, `adrs/`, `transcripts/`, and `world-graph/`, works offline for every agent/human, and turns expired leases into instant `CLAIMABLE NOW` takeover signals at session start.

### Consequences

* **Good:** Any human or alternate agent starting a session sees open/blocked/expired-lease handoffs automatically with exact branch, PR, completed steps, next steps, verification command, and open IDs; `scripts/handoff.py` enforces lease exclusivity until UTC expiry.
* **Neutral / Trade-off:** Requires push-early habit (remote-VM uncommitted edits still cannot be seen until pushed to a Draft PR/branch).
* **Bad / Follow-up:** Promoted after PR #20 merged (`5b686cb`); `HND-001` released as `done` following PR #19 merge (`621985a`).

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`--require-jsonschema`), [`tests/exp_m_handoff_contract.py`](../tests/exp_m_handoff_contract.py) (`--strict`), [`tests/exp_k_session_context_contract.py`](../tests/exp_k_session_context_contract.py) (`--strict`, `14/14` preserved), `REQ-042`, `TC-042`.
* **CI Evidence:** PR #20 GitHub Actions run [`52469357997`](https://github.com/scorpfromhell/tryavarta/actions/runs/52469357997) (`SUCCESS`, `1m30s`, commit `be5cbed7cc3b4ca9aa6e9634c7146f2bdf44a006f10caf6f6d7e4efe3d7c598c`).
