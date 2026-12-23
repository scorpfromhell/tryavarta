# ADR-0015: Low-Friction RFD Critique Funnels, Open Graph Discovery & Concise Summary

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-23-001`
- **Related UGTs:** None
- **Governed Artifacts:** `README.md`, `CONTRIBUTING.md`, `docs/rfd-summary.md`, `docs/og-preview.png`, `docs/enterprise_verification_engineering.html`, `docs/dashboard.html`, `.github/workflows/pages.yml`, `scripts/verify_repo.py`, `tests/test_pages_e2e.py`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`, `specs/ui/ia.md`

## Context and Problem Statement

While Tryāvarta v0.0.2 already published a detailed interactive explainer and Observatory dashboard, external practitioner feedback remained at zero due to several zero-budget discoverability and friction gaps: GitHub Discussions links existed in docs before Discussions was enabled, the repository lacked a homepage URL and GitHub topics, the Pages HTML files lacked Open Graph / Twitter Card metadata, the 147 KB HTML explainer lacked direct navigation or per-question Discussion links, `CONTRIBUTING.md` inadvertently made formal spec/Playwright tooling look required just to critique ideas, and busy engineers lacked a 3-minute human-readable Markdown summary leading with concrete failures and falsifiable claims.

## Decision Drivers

* Zero monetary budget (`$0` cost, using GitHub-native features and static GitHub Pages).
* Zero-dependency client reliability (avoid third-party embeds that fail closed if a GitHub App such as Giscus is not yet installed).
* Preserve Tryāvarta's strict deterministic CI/E2E dogfooding while lowering the barrier for human discussion.

## Considered Options

1. **Enable GitHub Discussions & topics + add pre-filled per-question Discussion deep links, Open Graph social preview, concise `docs/rfd-summary.md`, and explicit low-bar critique guidance in `CONTRIBUTING.md` / `README.md` — Chosen**
2. **Require external commenting via third-party embeds (Giscus) immediately without app-install guarantees**
3. **Keep the 147 KB HTML explainer as the sole entry point with manual repo navigation**

## Decision Outcome

Chosen option: **"Enable GitHub Discussions & topics + add pre-filled per-question Discussion deep links, Open Graph social preview, concise `docs/rfd-summary.md`, and explicit low-bar critique guidance"**, because every reader can inspect the core thesis in 3 minutes and respond to any of the 8 Open Questions in one click on GitHub Discussions, while social shares render rich previews with zero external runtime failures.

### Consequences

* **Good:** Fixes dead Discussion links, surfaces the live GitHub Pages site and topics on GitHub, makes sharing links generate rich Open Graph cards, gives readers 1-click pre-filled Discussion prompts on every Open Question card, and clarifies that PR/EARS/Playwright gates apply to repo code changes rather than Discussion comments.
* **Neutral / Trade-off:** Pre-filled `discussions/new?category=ideas&title=...&body=...` links invite new threads cleanly; if maintainer-seeded pinned threads are created later, Section 6 links can be pointed to exact thread numbers in a follow-up sync. Giscus remains an optional 1-click add-on once the Giscus GitHub App is installed.
* **Bad / Follow-up:** None.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`REQ-020`, `TC-020`, MADR 4.0 check on `ADR-0015`, Open Graph + Discussion link checks), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py).
* **CI Evidence:** Verified via GitHub Actions `Verify Contracts, World Graph & Explainer` on feature PR and `main`.
