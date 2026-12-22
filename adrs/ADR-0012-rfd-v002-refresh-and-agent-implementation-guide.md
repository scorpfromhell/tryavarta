# ADR-0012: RFD v0.0.2 Refresh & Agent-Consumable Markdown Implementation Blueprint

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-22-001`
- **Related UGTs:** `UGT-TRV-005`, `UGT-TRV-012`, `UGT-TRV-013`
- **Governed Artifacts:** `docs/agent-implementation-guide.md`, `docs/enterprise_verification_engineering.html`, `README.md`, `.github/workflows/pages.yml`, `scripts/verify_repo.py`, `world-graph/rtm.jsonl`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`

## Context and Problem Statement

After `v0.0.1`, the repository added Playwright E2E testing, Counterfactual ROI & Kellogg Logic Model metrics, formal EARS/GtWR/BABOK v3/ISO specs, UI `design.md`/`ia.md`, RFD intake templates, and MADR 4.0 Minimal ADRs. `README.md` and `docs/enterprise_verification_engineering.html` needed syncing with these lessons, and coding agents needed a concise Markdown blueprint to implement the architecture in external projects without waiting for `0.1.0` RFC or `1.0.0` Formalized stages.

## Decision Drivers

* Keep the RFD honest and synchronized with actual dogfooded repo capabilities.
* Give coding agents a low-token, self-contained Markdown implementation guide usable immediately in `0.0.x` RFD stage.
* Comply with MADR 4.0 Minimal (`Considered Options` + `Confirmation`) enforced by `scripts/verify_repo.py` for `ADR-0012+`.

## Considered Options

1. **Publish `docs/agent-implementation-guide.md` now in `v0.0.2` (RFD non-normative blueprint) + sync RFD docs — Chosen**
2. **Wait until `0.1.0` RFC or `1.0.0` Formalized stage before publishing an agent guide**
3. **Only keep the interactive HTML explainer without a Markdown blueprint**

## Decision Outcome

Chosen option: **"Publish `docs/agent-implementation-guide.md` now in `v0.0.2` + sync RFD docs"**, because coding agents consume concise Markdown far more reliably than a 140 KB HTML explainer, and practitioners can test-drive the blueprint during the `0.0.x` RFD stage so their feedback shapes the `0.1.0` RFC.

### Consequences

* **Good:** Coding agents can bootstrap Three-Loop + UGT + CAPA + World Graph + Formal Specs in any repo today; RFD explainer (`Section 3I`) and `README.md` reflect all post-`v0.0.1` lessons.
* **Neutral / Trade-off:** `docs/agent-implementation-guide.md` carries an explicit non-normative `RFD (0.0.2)` banner until `0.1.0` RFC freezes `MUST`/`SHOULD` keywords.
* **Bad / Follow-up:** None; future `0.1.0` RFC will promote the blueprint into normative RFC documents.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`REQ-017`, `TC-017`, MADR 4.0 check on `ADR-0012`), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py).
* **CI Evidence:** Verified via GitHub Actions `Verify Contracts, World Graph & Explainer` on `main` prior to tagging `v0.0.2`.
