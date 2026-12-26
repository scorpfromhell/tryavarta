# ADR-0020: Clean-Room Pilot #2 for `scripts/session_context.py`

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decision Makers:** scorpfromhell (repo maintainer), Antigravity (Inner Loop agent)
- **Session:** `TRN-2026-12-26-003`
- **Related UGTs:** `UGT-TRV-029`
- **Governed Artifacts:** `scripts/session_context.py`, `specs/lld/LLD-verifier-and-observatory.md`, `tests/exp_k_session_context_contract.py`, `world-graph/rtm.jsonl`, `.github/workflows/clean-room-regen-drill.yml`

## Context and Problem Statement

After graduating Pilot #1 ([`ADR-0019`](ADR-0019-clean-room-module-regeneration-and-ast-mutation.md), `scripts/check_commit_msg.py`, `UGT-TRV-028`), Tryāvarta needs to test whether the `regen_tier: "clean_room_ready"` pattern generalizes cleanly to a **second** bounded module with **different structure** (CLI flag parsing, stdin consumption, Git subprocess invocation, and agent-specific JSON envelopes): [`scripts/session_context.py`](../scripts/session_context.py).

Unlike `check_commit_msg.py` (pure string/regex validation), `session_context.py` interacts with `stdin`, `--agent antigravity|copilot` JSON output schemas, and `git rev-parse --is-shallow-repository` subprocess failure fallback (`UGT-TRV-006`).

## Decision Drivers

* Validate whether the durable spec + blind verifier + AST/subprocess oracle pattern transfers to a second module class (CLI hook with JSON envelopes and subprocess fallback).
* Enforce strict subagent blinding (`define_subagent` with write/MCP/subagent tools disabled) and honestly disclose that the orchestrator already viewed `scripts/session_context.py` in an earlier session turn while the regenerating subagents remain 100% blind.
* Triage every Wave 1 failure as a durable spec/oracle gap via UGT/CAPA before regenerating Wave 2 — zero hand edits to generated code.
* Preserve full Rule 3.7 `capa_history` discipline (zero silent `evidence_hashes` edits on promoted UGTs).

## Considered Options

1. **Execute blinded 2-wave clean-room regeneration of `scripts/session_context.py` + add `exp_k` contract/CLI verifier — Chosen (pending outcome)**
2. **Tag `scripts/session_context.py` as `clean_room_ready` without running a cold regeneration** — violates Tryāvarta's empirical verification standard.
3. **Stop at Pilot #1 only** — leaves open whether the pattern generalizes beyond pure regex validation.

## Decision Outcome

Chosen option: **"Execute blinded 2-wave clean-room regeneration of `scripts/session_context.py` + add `exp_k` contract/CLI verifier"** (currently **Proposed** until Wave 2 blinded runs and CI verification complete).

### Consequences

* **Good:** Tests `clean_room_ready` generalization to a CLI/JSON/subprocess hook module and gives `scripts/session_context.py` dedicated automated verification (`exp_k`).
* **Neutral / Trade-off:** Adds one small spec section (`LLD` §4) and one fast contract test (`tests/exp_k_session_context_contract.py`).
* **Bad / Follow-up:** Same-model-family limitation (`inherit`) and unmounted remote subagent transcripts (`UGT-TRV-005`) continue to apply honestly.

## Confirmation

* **Verifying Oracle(s):** `tests/exp_k_session_context_contract.py`, `REQ-036`, `TC-036`.
* **CI Evidence:** Pending Pass 1 → green CI → Pass 2 graduation (`UGT-TRV-029` remains `shadow_trial` with `honest_absence_flag: true` and `claim_level: "specified"`).
