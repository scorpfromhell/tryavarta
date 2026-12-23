# ADR-0013: Bitemporal App World Graph & Evolution Replay Slider

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-22-001`
- **Related UGTs:** `UGT-TRV-015`
- **Governed Artifacts:** `schemas/world-graph.schema.json`, `scripts/build_world_graph.py`, `world-graph/graph.json`, `docs/dashboard.html`, `world-graph/rtm.jsonl`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`, `scripts/verify_repo.py`, `tests/test_pages_e2e.py`

## Context and Problem Statement

`world-graph/graph.json` previously represented only a static snapshot of the repository with no timestamps on nodes or edges, making it impossible to replay how the App World evolved over time without writing a separate timeline snapshot file or re-walking `git log` in the browser. Which temporal model should Tryāvarta use?

## Decision Drivers

* Support historical evolution replay directly inside the static Observatory (`docs/dashboard.html`).
* Avoid duplicate snapshot files and keep `world-graph/graph.json` as the single source of truth.
* Stay backward-compatible with existing schema consumers and deterministic zero-drift CI checks.

## Considered Options

1. **Option 2 — Bitemporal fields (`valid_from_commit`, `valid_from`, `valid_to_commit`, `valid_to`) on `world-graph/graph.json` nodes & edges — Chosen**
2. **Option 1 — Separate `metrics/world-graph-timeline.jsonl` per-commit snapshot log**
3. **Keep `world-graph/graph.json` as a static snapshot**

## Decision Outcome

Chosen option: **"Option 2 — Bitemporal fields on `world-graph/graph.json`"**, because filtering nodes and edges by `valid_from` / `valid_to` strictly subsumes the Option 1 time-slider view while keeping a single deterministic graph artifact.

### Consequences

* **Good:** One source of truth powers both the current App World Graph and historical Evolution Replay (`#wg-time-slider`).
* **Neutral / Trade-off:** `world-graph/graph.json` grows slightly in byte size to store ISO 8601 timestamps and commit SHAs on nodes and edges.
* **Bad / Follow-up:** State-transition replay (e.g., `shadow_trial -> promoted`) still benefits from an append-only event log in future RFC `0.1.0` work.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`REQ-018`, `TC-018`, `wg-time-slider` check), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py).
* **CI Evidence:** Commit `2dbb192` passed GitHub Actions run `51232018185`; this ADR + CAPA sync verified in subsequent CI run on `main`.
