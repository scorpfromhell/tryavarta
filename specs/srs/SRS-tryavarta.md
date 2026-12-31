# Software Requirements Specification (SRS) — Tryāvarta

**Standard Alignment:** ISO/IEC/IEEE 29148 · **Elicitation & Hierarchy:** BABOK v3 · **Syntax & Quality:** EARS + INCOSE Guide to Writing Requirements (GtWR)  
**Machine-Readable Source:** [`requirements.ears.jsonl`](requirements.ears.jsonl) · **Traceability Matrix:** [`../../world-graph/rtm.jsonl`](../../world-graph/rtm.jsonl)

---

## 1. Purpose & Scope (ISO/IEC/IEEE 29148 §6.1)

This SRS defines the verifiable requirements for the Tryāvarta RFD repository, its Three-Loop dogfooding verification harness, institutional memory ledgers (`ugt/`, `adrs/`, `transcripts/`, `world-graph/`, `metrics/`), and static GitHub Pages interfaces (`docs/enterprise_verification_engineering.html`, `docs/radar.html`, `docs/dashboard.html`).

## 2. BABOK v3 Requirement Classification

| BABOK v3 Tier | Scope in Tryāvarta | Requirement IDs |
|---|---|---|
| **Stakeholder** | Executive & engineering visibility into defect removal, leakage, counterfactual CAPA ROI, agent blueprint, low-friction RFD feedback surfaces, the Intent-First Development RFD explainer (`REQ-034`), `arXiv:2612.15388` citation/component-matrix/trap-benchmark parity (`REQ-041`), machine-readable multi-agent WIP handoff leases (`REQ-042`), ungated Verification Readiness self-assessment (`REQ-043`), external SaaS context boundary (`REQ-046`), role-gated RFD views (`REQ-047`), the standalone research/tooling radar with the harness-conjugacy scope, product-obstruction, timeout, recovery, width, and Airlock crosswalk (`REQ-048`), and enterprise-tiered project-reality adoption guidance (`REQ-059`–`REQ-060`). | `REQ-014`, `REQ-016`, `REQ-017`, `REQ-020`, `REQ-034`, `REQ-041`, `REQ-042`, `REQ-043`, `REQ-046`, `REQ-047`, `REQ-048`, `REQ-059`, `REQ-060` |
| **Solution (Functional & Non-Functional)** | RFD explainer, UGT schema & CAPA gate, shared verifier, Inner Loop hooks, transcripts, ADRs, World Graph, Observatory, E2E browser tests, formal specs, bitemporal replay, Spec-Sync gate, Structural Burden / comprehension tax diagnostics, strict spec-completeness/boundary/Lean 4/red-team CI gates, CI-verified mutation testing, cross-runtime fuzzing, 7-level claim ladder & PA freshness, portable conformance kit, embargo/concurrency policy (`ADR-0018`), `capa_history` / schema spec-sync (`REQ-031`), clean-room module regeneration (`REQ-035` Pilot #1, `REQ-036` Pilot #2), `cognition` (`arXiv:2612.15388`) snapshots, transduction, KADP, and BFS planning (`REQ-037`–`REQ-040`), commit-bound green-lane Lean 4 invariants (`REQ-044`), post-deploy live Pages probe (`REQ-045`), the compiler-aware AST formal audit (`REQ-055`), and harness-conjugacy BFS Honest Absence, toolchain pinning, and formal invariants/drills (`REQ-056`–`REQ-058`). | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`, `REQ-008`, `REQ-010`, `REQ-012`, `REQ-013`, `REQ-015`, `REQ-018`, `REQ-019`, `REQ-021`, `REQ-022`, `REQ-023`, `REQ-024`, `REQ-025`, `REQ-026`, `REQ-027`, `REQ-028`, `REQ-029`, `REQ-030`, `REQ-031`, `REQ-035`, `REQ-036`, `REQ-037`, `REQ-038`, `REQ-039`, `REQ-040`, `REQ-044`, `REQ-045`, `REQ-055`, `REQ-056`, `REQ-057`, `REQ-058` |
| **Transition** | SHA-256 GitHub Actions compatibility, automated Pages publishing, stage-gated SemVer release progression (`0.0.x` → `0.1.0` → `1.0.0`), and polyglot clean-room adoption spec/runner with RTM drift checks (`REQ-032`, `REQ-033`). | `REQ-003`, `REQ-009`, `REQ-011`, `REQ-032`, `REQ-033` |

## 3. EARS + INCOSE GtWR Rules Enforced by CI

Every requirement in [`requirements.ears.jsonl`](requirements.ears.jsonl) MUST:
1. Follow one of the 5 **EARS** patterns: `ubiquitous`, `event_driven` (`When ...`), `state_driven` (`While ...`), `unwanted_behavior` (`If ... then ...`), or `optional_feature` (`Where ...`).
2. Use a single clear **shall** clause (INCOSE GtWR singularity & verifiability).
3. Contain **zero** INCOSE GtWR banned ambiguity terms (e.g., `TBD`, `tbd`, `etc.`, `and/or`, `user-friendly`, `fast`, `adequate`, `as appropriate`, `minimize`, `maximize`).
4. Map 1:1 to an entry in [`../../world-graph/rtm.jsonl`](../../world-graph/rtm.jsonl) and at least one test case in [`../tp/test-cases.jsonl`](../tp/test-cases.jsonl).

## 4. Requirements Summary

See [`requirements.ears.jsonl`](requirements.ears.jsonl) for the canonical 61 requirements (`REQ-001` through `REQ-061`) and [`../tp/TP-tryavarta.md`](../tp/TP-tryavarta.md) for their verification oracles.
