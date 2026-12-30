# ADR-0024: Use Role-Gated Reading Modes and a Standalone Research Radar

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-30
- **Decision Makers:** Tryāvarta maintainers (`scorpfromhell`)
- **Session:** `TRN-2026-12-30-002` (Pass 2 promotion: `TRN-2026-12-30-003`)
- **Related UGTs:** `UGT-TRV-017`, `UGT-TRV-019`, and `UGT-TRV-033` (all promoted after verified CI and live Pages probe).
- **Governed Artifacts:** `docs/enterprise_verification_engineering.html`, `docs/radar.html`, `.github/workflows/pages.yml`, `docs/rfd-summary.md`, `README.md`, `specs/ui/design.md`, `specs/ui/ia.md`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`, `world-graph/rtm.jsonl`, `tests/test_pages_e2e.py`

## Context and Problem Statement

The linear RFD explainer presents executive, developer, and full-reference content in one uninterrupted flow. Research foundations and emerging tools further lengthen that page and can make non-binding experiments appear more authoritative than they are. How should the existing zero-backend Pages experience serve each audience while preserving the complete reference material and Tryāvarta's independent-verification Airlock?

## Decision Drivers

* Preserve the complete v0.0.7 technical content and vendor-agnostic presentation.
* Keep both pages self-contained and usable offline without external runtime dependencies.
* Provide shareable, accessible audience modes whose navigation never points to hidden content.
* Keep emerging tools explicitly non-binding and on the claimant side of the Airlock.
* Prefer native HTML disclosures and focused browser checks over new frameworks or test infrastructure.

## Considered Options

1. **[Chosen] Structure 4 role-gated explainer plus standalone radar:** Add query-synchronized executive, developer, and full-reference modes; use native disclosures for dense material; move the research and tooling overview to `docs/radar.html`.
2. **Create separate audience-specific explainer pages:** Duplicate content and navigation across multiple pages, increasing drift risk.
3. **Keep the single linear explainer and add more introductory prose:** Leaves the audience collision and long research/tooling blocks in place.

## Decision Outcome

Chosen option: **"Structure 4 role-gated explainer plus standalone radar"**, because it preserves one primary explainer URL while letting readers choose the depth and keeps the research/tooling detail discoverable without confusing shadow-mode work with promotion evidence.

### Consequences

* **Good:** Executive and developer entry points become direct-shareable; full technical content remains available in disclosures; the radar can present research, target standards, and non-binding tooling with explicit trust boundaries.
* **Neutral / Trade-off:** The page maintains a small amount of inline JavaScript for query synchronization and existing interactions; static browser tests must cover all three modes.
* **Bad / Follow-up:** Reading-time estimates are editorial estimates, and the radar's project statuses remain informational rather than endorsements or CI promotion claims.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`_check_pages_staging_parity`), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py), [`.github/workflows/post-deploy-probe.yml`](../.github/workflows/post-deploy-probe.yml), `REQ-047`/`REQ-048`, `TC-047`/`TC-048`.
* **CI Evidence:** Main Verify run [`52770408522`](https://github.com/scorpfromhell/tryavarta/actions/runs/52770408522), Pages deploy [`52770697953`](https://github.com/scorpfromhell/tryavarta/actions/runs/52770697953), and live Post-Deploy Live Pages Probe [`52770814757`](https://github.com/scorpfromhell/tryavarta/actions/runs/52770814757) (HTTP 200 on `/radar.html`, manifest SHA matched `6b95faba071d87fa3b4cfd10ebc1a83a0ef852f2370bff3380ca4fcb2bcabb2b`).
