# ADR-0023: Adopt Post-Merge Live Probe, Commit-Bound Green Lane, Self-Assessment Page, and External SaaS Boundary

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-30
- **Decision Makers:** Tryāvarta maintainers (`scorpfromhell`)
- **Session:** `TRN-2026-12-30-001`
- **Related UGTs:** `UGT-TRV-032`
- **Governed Artifacts:** `docs/assessment.html`, `docs/saas-context-boundary.md`, `specs/formal/TryavartaPolicy.lean`, `tests/test_pages_e2e.py`, `.github/workflows/pages.yml`, `.github/workflows/post-deploy-probe.yml`, `specs/hld/HLD-tryavarta.md`, `specs/srs/SRS-tryavarta.md`, `specs/tp/TP-tryavarta.md`, `specs/ui/ia.md`, `docs/rfd-summary.md`, `docs/enterprise_verification_engineering.html`, `docs/dashboard.html`, `README.md`

## Context and Problem Statement

Comparing Tryāvarta against XHawk's Outer Loop Engineering Library (`https://xhawk.ai/score`) validated the core thesis—independent verification, intent specs outside the authoring agent's reach, no self-grading, fail-closed gates, and compounding defect memory—while surfacing four concrete adoption and architecture gaps:

1. **No live post-merge verification loop:** [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py) only runs against a local pre-merge static server, even though `ugt-record.schema.json` already defines `detected_at_gate: "production"` and `docs/dashboard.html` computes Production Leakage %.
2. **No formal rule for low-risk auto-approval:** Tryāvarta discusses calibrated HITL/HOTL audits and `P0`–`P4` risk tiers, but lacks a formal, single-commit-bound **green lane** specification and Lean 4 invariant proving auto-approval cannot bypass protected paths, missing evidence, waivers, or revert-rate circuit breakers.
3. **High perceived entry barrier for new readers:** Visitors landing on the RFD face formal specs, 8 schemas, 22+ ADRs, and Lean 4 before knowing the smallest slice relevant to their org.
4. **Unstated posture on non-code SaaS / "Company Brain" indexing:** Practitioners comparing Tryāvarta with commercial AI workforce platforms ask whether Tryāvarta intends to index Slack, Jira, Zendesk, or Google Drive.

How should Tryāvarta incorporate these four insights without diluting its vendor-agnostic, deterministic, anti-bloat control-plane posture?

## Decision Drivers

* Preserve strict separation between untrusted probabilistic authoring and deterministic Middle Loop verification.
* Keep zero backend, zero email gates, and Apache-2.0 portability for all static GitHub Pages surfaces.
* Reuse existing repository primitives (`test_pages_e2e.py`, `TryavartaPolicy.lean`, `ugt/ledger.jsonl` with `signal_source: "external_inspiration"`, `pages.yml`) rather than introducing heavy external SaaS dependencies or multiplicative E2E bloat.
* Maintain SHA-256 Git repository compatibility and Honest Absence (`honest_absence_flag: true`, `attestation_ref: null` until CI verifies).

## Considered Options

1. **[Chosen] Lightweight, deterministic 4-part pack (`ADR-0023`):** Client-side zero-login AI Maturity / Verification Readiness self-assessment (`docs/assessment.html`); commit-bound green-lane policy + Lean 4.37.1 formal invariants (`specs/formal/TryavartaPolicy.lean`); post-deploy + nightly live Pages smoke probe with `build-manifest.json` exact-target SHA parity (`.github/workflows/post-deploy-probe.yml` + `--base-url` in `tests/test_pages_e2e.py`) that drafts `detected_at_gate: "production"` UGT issues without auto-patching; and a crisp positioning doc (`docs/saas-context-boundary.md`) stating why Tryāvarta treats external SaaS / Company Brain indices as untrusted upstream inputs rather than building connectors.
2. **Build native SaaS connectors and agent-driven E2E swarms:** High maintenance, permission-mirroring, and commercial SaaS complexity that conflicts with Tryāvarta's portable control-plane identity and anti-E2E-bloat principle.
3. **Status quo / notes only:** Leaves `detected_at_gate: "production"` unused in live dogfooding, leaves Open Question #4 (`HITL Reviewer Fatigue`) without a formal green-lane invariant, and misses a high-leverage adoption funnel into GitHub Discussions.

## Decision Outcome

Chosen option: **"Lightweight, deterministic 4-part pack (`ADR-0023`)"**, because it turns the strongest ideas from external industry comparison into small, runnable, formally specified, and honest-scope additions that strengthen Tryāvarta's own thesis instead of chasing commercial SaaS feature parity.

### Consequences

* **Good:** Closes the live post-deploy verification loop on GitHub Pages with SHA-256 manifest parity; gives CTOs/EMs an ungated 5-minute readiness diagnostic linking straight to GitHub Discussions with a minimal-viable starting slice; formally bounds green-lane auto-approval in Lean 4; and establishes a clear, contrarian Airlock position on external SaaS context indexing.
* **Neutral / Trade-off:** Because `tryavarta` itself mostly modifies specs, schemas, and verifier scripts, a green lane covers only narrow low-risk changes (`docs/`, copy fixes) inside this repo; its primary leverage is in the RFD/RFC pattern for enterprise adopters.
* **Bad / Follow-up:** Automated commit-bound green-lane PR merge enforcement and enterprise SaaS metadata adapters remain deferred to adopters and RFC `0.1.0+`.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py) (local + `--base-url`), [`tests/exp_c_lean_differential.py`](../tests/exp_c_lean_differential.py) (`--require-lean --strict`, `21` theorems incl. `2` axiom-free), [`.github/workflows/post-deploy-probe.yml`](../.github/workflows/post-deploy-probe.yml), `REQ-043..046`, `TC-043..046`.
* **CI Evidence:** Merged PR #28 commit `81002ff402715958965310b8a19714bc267cb9b693f5232ff19d8e8cd8f31db3`; PR CI [`52749788804`](https://github.com/scorpfromhell/tryavarta/actions/runs/52749788804) (`1m3s`), `main` Verify [`52750274954`](https://github.com/scorpfromhell/tryavarta/actions/runs/52750274954) (`1m10s`), Pages deploy [`52750484290`](https://github.com/scorpfromhell/tryavarta/actions/runs/52750484290) (`35s`), live `Post-Deploy Live Pages Probe` [`52750584980`](https://github.com/scorpfromhell/tryavarta/actions/runs/52750584980) (`51s`, manifest SHA matched `81002ff4...`).
