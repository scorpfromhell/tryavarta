# ADR-0020: Clean-Room Pilot #2 for `scripts/session_context.py`

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision Makers:** scorpfromhell (repo maintainer), Antigravity (Inner Loop agent)
- **Session:** `TRN-2026-12-26-003`
- **Related UGTs:** `UGT-TRV-029`
- **Governed Artifacts:** `scripts/session_context.py`, `specs/lld/LLD-verifier-and-observatory.md`, `tests/exp_k_session_context_contract.py`, `world-graph/rtm.jsonl`, `.github/workflows/verify.yml`, `.github/workflows/clean-room-regen-drill.yml`

## Context and Problem Statement

After graduating Pilot #1 ([`ADR-0019`](ADR-0019-clean-room-module-regeneration-and-ast-mutation.md), `scripts/check_commit_msg.py`, `UGT-TRV-028`), Tryāvarta needs to test whether the `regen_tier: "clean_room_ready"` pattern generalizes cleanly to a **second** bounded module with **different structure** (CLI flag parsing, stdin consumption, Git subprocess invocation, and agent-specific JSON envelopes): [`scripts/session_context.py`](../scripts/session_context.py).

Unlike `check_commit_msg.py` (pure string/regex validation), `session_context.py` interacts with `stdin`, `--agent antigravity|copilot` JSON output schemas, ASCII-safe stdout serialization, and `git rev-parse --is-shallow-repository` subprocess failure fallback (`UGT-TRV-006`).

## Decision Drivers

* Validate whether the durable spec + blind verifier + subprocess CLI oracle pattern transfers to a second module class (CLI hook with JSON envelopes and subprocess fallback).
* Enforce strict subagent blinding (`define_subagent` with write/MCP/subagent tools disabled) and honestly disclose that the orchestrator already viewed `scripts/session_context.py` in an earlier session turn while the regenerating subagents remain 100% blind.
* Triage every Wave 1 failure as a durable spec/oracle gap via UGT/CAPA before regenerating Wave 2 — zero hand edits to generated code.
* Preserve full Rule 3.7 `capa_history` discipline (zero silent `evidence_hashes` edits on promoted UGTs).

## Considered Options

1. **Execute blinded 2-wave clean-room regeneration of `scripts/session_context.py` + add `exp_k` contract/CLI verifier — Chosen (Accepted)**
2. **Tag `scripts/session_context.py` as `clean_room_ready` without running a cold regeneration** — violates Tryāvarta's empirical verification standard.
3. **Stop at Pilot #1 only** — leaves open whether the pattern generalizes beyond pure regex validation.

## Decision Outcome

Chosen option: **"Execute blinded 2-wave clean-room regeneration of `scripts/session_context.py` + add `exp_k` contract/CLI verifier"** — **Accepted** after Pass 1 CI run [`51972372108`](https://github.com/scorpfromhell/tryavarta/actions/runs/51972372108) passed in `1m11s`.

* **Wave 1 (current repo specs only):** Original `14/14`; Run 1 `9/14` (guessed `hookSpecificOutput`, appended warning, crashed with `UnicodeEncodeError` under `LC_ALL=C`); Run 2 `10/14` (guessed `hookSpecificOutput`, checked script parent instead of process `cwd`).
* **CAPA Tightening:** Added [`specs/lld/LLD-verifier-and-observatory.md`](../specs/lld/LLD-verifier-and-observatory.md) §4 and [`tests/exp_k_session_context_contract.py`](../tests/exp_k_session_context_contract.py) (`14` checks incl. `cwd`-scoped git shim, missing/error `git`, and `LC_ALL=C` ASCII safety).
* **Wave 2 (`LLD` §4 alone):** Run 1 **`14/14`**, Run 2 **`14/14`** with zero hand edits.

### Consequences

* **Good:** Confirms `clean_room_ready` generalizes to a second bounded module class (CLI/stdin/JSON/subprocess hook) and promotes blocking `exp_k --strict` in CI (`REQ-005` & `REQ-036` tagged `clean_room_ready`).
* **Neutral / Trade-off:** Adds `LLD` §4 and `tests/exp_k_session_context_contract.py` (`1` new pinned `evidence_hashes` entry, `11` total).
* **Bad / Follow-up:** Same-model-family limitation (`inherit`), earlier orchestrator visibility (subagents 100% blind), and unmounted remote subagent transcripts (`UGT-TRV-005`) continue to apply honestly (`claim_level: "tested"`, not `independently_verified`).

## Confirmation

* **Verifying Oracle(s):** [`tests/exp_k_session_context_contract.py`](../tests/exp_k_session_context_contract.py) (`14/14` `--strict`), `REQ-036`, `TC-036`.
* **CI Evidence:** Pass 1 GitHub Actions run [`51972372108`](https://github.com/scorpfromhell/tryavarta/actions/runs/51972372108) (`pass`, `1m11s`); `UGT-TRV-029` promoted with `evidence_hashes` pinned on `tests/exp_k_session_context_contract.py`.
