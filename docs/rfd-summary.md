# Tryāvarta RFD Summary: Stop Letting Coding Agents Grade Their Own Homework

> **Status:** `v0.0.2` RFD (Open for Critique) · **Read time:** ~3 minutes  
> **Critique in 30 seconds:** [Join GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions) or [Start a Critique Thread](https://github.com/scorpfromhell/tryavarta/discussions/new?category=general&title=%5BRFD%20Critique%5D%3A%20Where%20this%20breaks%20in%20our%20stack&body=**Stack%20%2F%20Context%3A**%20%0A**What%20breaks%20or%20feels%20overweight%3A**%20%0A**Alternative%20you%27d%20prefer%3A**%20) — no EARS/MADR/PR ceremony required.

---

## The Problem We Kept Hitting

AI coding agents made generating code and tests cheap, which exposed a harsher bottleneck: **proving that a change is safe without drowning humans or CI.**

When teams rely on ad-hoc agent workflows, four failure modes repeat across both greenfield apps and legacy enterprise estates:

1. **Self-certification:** Agents claim *"all checks passed"* from workstation state or an LLM-as-a-Judge pass, collapsing the trust boundary between author and verifier.
2. **Silent context drift:** A repo's `agents.md` / `CLAUDE.md` drifts out of sync with authoritative enterprise data-classification, IAM, or disaster-recovery registries.
3. **Combinatorial test bloat:** Telling an agent *"add tests for this bug"* piles on slow, brittle full-stack integrated tests that obscure where faults live and invite reward-hacking.
4. **Lost defect memory:** Every CI bypass or production escape gets fixed as a one-off hotfix, so the next agent session makes the exact same class of mistake.

### A Concrete Scar From Dogfooding This Repo

Even on this small RFD repository, static checks passed locally while a client-side regex bug (`^(select|with|show|describe)` in our DuckDB-WASM Observatory) silently routed natural-language prompts like *"Show summary and CAPA status"* into SQL execution and crashed on mobile Chrome ([`UGT-TRV-012`](../ugt/ledger.jsonl)). Fixing it wasn't enough—we had to add a headless Playwright E2E gate ([`UGT-TRV-013`](../ugt/ledger.jsonl)) and log the escape in an append-only CAPA ledger so future agent sessions could not reintroduce the same blind spot.

> **Empirical Precedent ([SpaghettiCodeBench, `arXiv:2612.25624`](https://arxiv.org/abs/2612.25624)):** Evaluating 10 builder models across 41 cumulative rounds shows that passing immediate tests does not prevent structural debt—downstream independent maintainers drop from 93.3% (`ref41`) to **50.3%–74.7%** `Future Pass@20` with **1.09×–1.95× Token Tax** (99% input tokens re-reading tangled code), and **82.1%** of downstream failures are **contract violations**. Prose-only refactoring reminders help (`+9.0 pp`) but do not close the gap, reinforcing Tryāvarta's bet on deterministic boundary contracts and planned Gate 2B **Structural Burden** (`L, D, E, C`) diagnostics.

---

## Three Falsifiable Bets (Tell Us Where They Break)

Tryāvarta separates **probabilistic authoring** from **deterministic verification** across a **Neurosymbolic Airlock**, connecting three loops around a **Shared Unified Gap Tracker (UGT)**:

1. **Coding agents never hold merge/promotion authority.**  
   Everything left of the Airlock (`Inner Loop`: `agents.md`, local hooks, session traces) is treated as *untrusted claimant work*. Only an isolated `Middle Loop` CI runner executes **Gate 2A** (reconciling local context declarations against authoritative systems of record) and **Gate 2B** (deterministic tests, contracts, mutation/property checks, browser E2E) and signs promotion receipts. **We reject LLM-as-a-Judge as a promotion oracle.**

2. **Append-only JSONL + CAPA beats integrated-test bloat.**  
   Instead of monolithic CSVs (merge-conflict magnets) or endless full-stack E2E tests, real gaps land in append-only JSONL (`ugt/ledger.jsonl`) and close via **CAPA** (`Root Cause Analysis -> Corrective Action -> deterministic Preventive Action -> Verified Effectiveness`). Outer-loop hardening favors additive unit/property/contract checks over multiplicative end-to-end suites.

3. **Two-Layer Context Authority beats prose-only agent instructions.**  
   Local repo graphs (`world-graph/graph.json`, `agents.md`) guide fast Inner Loop iteration, while Gate 2A deterministically reconciles them against external truth (and records missing evidence explicitly via **Honest Absence** instead of faking green status).

---

## Honest Scope: What Exists Today vs. What Is Still Open RFD

- **Working today in this repo (`v0.0.2`):** Shared Python verifier ([`scripts/verify_repo.py`](../scripts/verify_repo.py)), headless Chromium Playwright E2E ([`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py)), append-only UGT + CAPA ledger ([`ugt/ledger.jsonl`](../ugt/ledger.jsonl)), bitemporal App World Graph ([`world-graph/graph.json`](../world-graph/graph.json)), interactive RFD explainer ([`enterprise_verification_engineering.html`](enterprise_verification_engineering.html)), DuckDB-WASM Observatory ([`dashboard.html`](dashboard.html)), and coding-agent bootstrap guide ([`agent-implementation-guide.md`](agent-implementation-guide.md)).
- **Not built yet (intentionally deferred to RFC `0.1.0`+):** Cryptographic IETF SCITT / COSE receipt signing, blind mutation-testing runners, KCL policy adapters, Tree-sitter `.wasm` multi-language AST extractors, and runtime Verification OTel Collectors.

---

## Where We Want Your Pushback Most

If you only have two minutes, tell us what breaks in your world on any of these open trade-offs:

1. **Brownfield / Legacy Monoliths:** Where does extracting seams for focused contract tests stop paying back compared to thin differential parity scaffolding?
2. **Non-Git Enterprise SaaS:** What is the lightest deterministic receipt pattern for Salesforce, SAP, or Workday metadata changes without turning admin work into heavy CI ceremonies?
3. **Multi-Agent Least-Privilege Scoping:** How should delegated OAuth/OIDC scopes attenuate when an orchestrator spawns sub-agents across repos and APIs?
4. **HITL Reviewer Fatigue:** How do you measure whether human approvers inspect verification packets rather than rubber-stamping high-volume agent PRs?
5. **Oracle Rot & IETF SCITT Profiles:** How do we catch green-but-stale Gate 2B tests over time, and how should SDLC verification payloads map onto RFC 9942/9943 COSE/SCITT receipts?

Pick any question on the [interactive Open Questions board](https://scorpfromhell.github.io/tryavarta/#open-questions), drop a blunt note in [GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions), or read the full [Interactive RFD Explainer](enterprise_verification_engineering.html) and [Observatory](dashboard.html).
