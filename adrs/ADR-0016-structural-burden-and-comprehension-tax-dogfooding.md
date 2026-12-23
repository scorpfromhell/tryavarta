# ADR-0016: Dogfooding Structural Burden (L, D/40, E, C) & Input-Token Comprehension Tax

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-23-001`
- **Related UGTs:** None
- **Governed Artifacts:** `scripts/verify_repo.py`, `docs/dashboard.html`, `tests/test_pages_e2e.py`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`, `world-graph/rtm.jsonl`, `README.md`, `docs/rfd-summary.md`, `docs/enterprise_verification_engineering.html`

## Context and Problem Statement

SpaghettiCodeBench (`arXiv:2612.25624`) demonstrates that passing immediate acceptance tests does not prevent structural debt: 30/30 build-pass agents drop to 50.3%–74.7% downstream `Future Pass@20` (vs. 93.3% reference), 82.1% of downstream failures are contract violations, and 99.0% of excess Token Tax consists of input tokens spent re-reading tangled, duplicated, or cyclic code. While multi-language Tree-sitter `.wasm` parsing and cross-repo Clean-Room Handoff benchmarks remain scoped for RFC `0.1.0`+, Tryāvarta can dogfood lightweight Python stdlib equivalents immediately in `v0.0.2`.

## Decision Drivers

* Zero new external runtime dependencies (use Python stdlib `ast` and `tokenize` in `scripts/verify_repo.py`).
* Preserve Tryāvarta's non-compensating verification rule (never collapse maintainability into a single composite pass/fail score) and Honest Absence invariant (`honest_absence_flag: true` when OTel token counts are absent in remote sandboxes).
* Catch true structural pathologies (dependency cycles `C > 0`) fail-closed while keeping `L`, `D/40`, and `E` in Shadow Mode diagnostics.

## Considered Options

1. **Dogfood Python AST Structural Burden `(L, D/40, E, C)` with fail-closed `C == 0` in `scripts/verify_repo.py` + `#kpi-comprehension-tax` card in `docs/dashboard.html` — Chosen**
2. **Wait until RFC `0.1.0` / Tree-sitter `.wasm` before measuring any structural burden**
3. **Gate builds on a single composite Structural Burden threshold without a baseline**

## Decision Outcome

Chosen option: **"Dogfood Python AST Structural Burden `(L, D/40, E, C)` with fail-closed `C == 0` + `#kpi-comprehension-tax` card in `docs/dashboard.html`"**, because it gives immediate, deterministic visibility into control-flow bloat, 40-token duplication spans, and import cycles across `scripts/` and `tests/` with zero new dependencies, while surfacing input-to-output token comprehension tax in the Observatory without fabricating missing OTel data.

### Consequences

* **Good:** Detects import cycles (`C > 0`) fail-closed in both local hooks and CI; surfaces `(L, D/40, E, C)` on every `verify_repo.py` run; prepares the Observatory UI for OTel input/output token ratio telemetry while honoring Honest Absence today.
* **Neutral / Trade-off:** `L`, `D/40`, and `E` are reported as Shadow Mode diagnostics rather than hard numeric thresholds so legitimate feature growth is not blocked; multi-language `.wasm` AST parsing remains deferred to `0.1.0`+.
* **Bad / Follow-up:** None.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`REQ-021`, `TC-021`, MADR 4.0 check on `ADR-0016`, `C == 0` cycle check), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py) (`#kpi-comprehension-tax` assertion).
* **CI Evidence:** Verified via GitHub Actions `Verify Contracts, World Graph & Explainer` on feature PR and `main`.
