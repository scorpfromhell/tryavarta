# ADR-0029: Enterprise-Tiered Adoption Guide for Intent-First Development and Verification Loops

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed
- **Date:** 2026-12-31
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-31-005`
- **Related UGTs:** `UGT-TRV-041`
- **Governed Artifacts:** `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `docs/saas-context-boundary.md`, `docs/intent_first_development.html`, `docs/enterprise_verification_engineering.html`, `docs/radar.html`, `agents.md`, `.agents/rules/tryavarta.md`, `.github/copilot-instructions.md`, `conformance/CLEAN_ROOM_SPEC.md`, `README.md`, `specs/srs/SRS-tryavarta.md`, `specs/srs/requirements.ears.jsonl`, `specs/lld/LLD-verifier-and-observatory.md`, `specs/tp/TP-tryavarta.md`, `specs/tp/test-cases.jsonl`, `specs/ui/ia.md`, `tests/exp_q_enterprise_adoption_guide.py`, `.github/workflows/verify.yml`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl`, `world-graph/graph.json`, `metrics/agent-runs.jsonl`, `transcripts/index.jsonl`, `transcripts/sessions/TRN-2026-12-31-005.jsonl`

## Context and Problem Statement

After shipping `ADR-0027` and `ADR-0028`, Tryāvarta's `harness-conjugacy` follow-ups risk reading like a blanket mandate for Lean 4 proofs, `lakefile.toml` module graphs, `StatementCheck.lean`, and SHA-256 artifact manifests across every adopting repository. For typical enterprise Greenfield apps, legacy Brownfield monoliths, SaaS customizations (Salesforce, SAP, Workday, low-code), and cross-system integrations, uniform formalization adds friction and encourages bypasses. Adopting coding agents need a fast, project-reality-tiered decision rule that distinguishes **two Intent-First pre-build questions** and **four lightweight Verification Loop habits** from **C1/C2 / control-plane-only formal proofs**.

## Decision Drivers

* Prevent over-engineering on C3–C4 product apps, Brownfield seams, and SaaS customizations while preserving full rigor for C1–C2 policy cores and Tryāvarta's own verifier kernel.
* Give adopting coding agents one consistent, deterministic decision matrix across RFD summaries, HTML explainers, bootstrap guides, clean-room specs, and workspace rules.
* Keep `signal_source: "external_inspiration"` on `UGT-TRV-041` so this proactive guidance update never inflates DRE/Leakage defect denominators.
* Avoid touching `evidence_hashes`-pinned test files (`exp_b`, `exp_d`, `exp_e`, `exp_f`, `exp_g`, `exp_j`–`exp_o`) by placing parity verification in `tests/exp_q_enterprise_adoption_guide.py`.

## Considered Options

1. **Publish a unified project-reality adoption matrix and lightweight Intent-First / Verification Loop rules across docs, HTML, and agent contracts — Chosen**
2. **Recommend Lean 4 / formal proofs uniformly across all enterprise archetypes**
3. **Leave enterprise right-sizing implicit in discussion replies only**

## Decision Outcome

Chosen option: **"Publish a unified project-reality adoption matrix and lightweight Intent-First / Verification Loop rules across docs, HTML, and agent contracts"**.

Every adopting surface standardizes:
* **Two Intent-First pre-build questions:** (1) *What state needed to reproduce or roll back this change lives outside Git?* (`0` Git-only / `1+` explicit external config / `∞` tribal knowledge), and (2) *Which boundary labels are pinned externally vs. free to rename or refactor?*
* **Four lightweight Verification Loop habits:** external-state / recovery-route budget (`0` / `1+` / `∞`), pinned-boundary vs. free-internal contract split, finite replayable failing witnesses (keeping budget cutoffs distinct from impossibility), and short multi-step stateful sequence tests for integrations and SaaS workflows (plus CI-template clean-checkout determinism where relevant).
* **Explicit C1/C2 / control-plane boundary:** Lean 4 proofs, `isolation-rules.json`, AST auditing, `StatementCheck`, and SHA-256 artifact manifests stay strictly opt-in for verification control planes and regulated C1–C2 policy cores.

### Consequences

* **Good:** Adopting agents can pick the smallest effective slice for Greenfield, Brownfield, SaaS customizations, or cross-system integrations without imposing theorem-proving overhead on everyday teams.
* **Good:** `tests/exp_q_enterprise_adoption_guide.py --strict` prevents future drift across RFD docs, HTML explainers, and agent rule files.
* **Neutral / Trade-off:** Adds one lightweight markdown/HTML parity check in `verify.yml`; formal guidance remains non-normative until RFC `0.1.0`.
* **Bad / Follow-up:** Promote `ADR-0029`, `UGT-TRV-041`, and `REQ-059`–`REQ-060` only after independent main-branch CI passes.

## Confirmation

* **Verifying Oracle(s):** `python3 tests/exp_q_enterprise_adoption_guide.py --strict`, `python3 tests/test_pages_e2e.py`, `python3 scripts/verify_repo.py --require-jsonschema`, `REQ-059`–`REQ-060` / `TC-059`–`TC-060`.
* **CI Evidence:** Pending main-branch Verify run after PR merge (`honest_absence_flag: true`).
