# ADR-0014: Intent-First Spec Checkpointing & Deterministic Spec-Sync Gate

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-22-001`
- **Related UGTs:** `UGT-TRV-015`
- **Governed Artifacts:** `agents.md`, `.github/workflows/verify.yml`, `.githooks/pre-commit`, `world-graph/rtm.jsonl`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`

## Context and Problem Statement

Even after `UGT-TRV-015`, spec-first ordering remained a prose rule in `agents.md`. A coding agent could still edit implementation files first, hit a token limit or session interruption, and leave new intent unrecorded in `specs/` or `adrs/`. How should Tryāvarta enforce intent-first spec capture?

## Decision Drivers

* Persist user intent on disk (`REQ-*` / `ADR-*`) *before* code edits begin so interruptions cannot lose intent.
* Enforce a deterministic CI and local pre-commit gate blocking unlinked code/schema/UI changes unless explicitly waived (`[no-spec]` / `[chore]`).
* Keep false positives low for pure maintenance, bug fixes, or generated ledger rebuilds.

## Considered Options

1. **Intent-First rule in `agents.md` + deterministic Spec-Sync Gate in `.github/workflows/verify.yml` & `.githooks/pre-commit` — Chosen**
2. **Prose-only reminder in `agents.md` (status quo)**
3. **Hard block on every commit with no `[no-spec]` / `[chore]` escape hatch**

## Decision Outcome

Chosen option: **"Intent-First rule in `agents.md` + deterministic Spec-Sync Gate in CI & pre-commit"**, because it makes intent persistence the first action of every feature change while keeping a transparent, auditable escape hatch for maintenance commits.

### Consequences

* **Good:** PRs and commits touching `docs/`, `scripts/`, `schemas/`, or `tests/` must either update `specs/` / `world-graph/rtm.jsonl` / `adrs/` or explicitly declare `[no-spec]` / `[chore]`.
* **Neutral / Trade-off:** Pure refactors or CI fixes require an explicit `[no-spec]` or `[chore]` tag in the commit message or PR body.
* **Bad / Follow-up:** None; this commit itself practices Intent-First by authoring `ADR-0014`, `REQ-019`, and `TC-019` before modifying `agents.md` or workflow YAML.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`REQ-019`, `TC-019`, MADR 4.0 check on `ADR-0014`), [`.github/workflows/verify.yml`](../.github/workflows/verify.yml) (`Enforce Spec-Sync Gate`).
* **CI Evidence:** Verified by GitHub Actions `Verify Contracts, World Graph & Explainer` on `main`.
