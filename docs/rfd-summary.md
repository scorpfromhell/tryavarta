# Tryāvarta RFD Summary: Stop Letting Coding Agents Grade Their Own Homework

> **Status:** `v0.0.6` RFD (Open for Critique) · **Read time:** ~3 minutes  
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

> **Empirical Precedent ([SpaghettiCodeBench, `arXiv:2612.25624`](https://arxiv.org/abs/2612.25624)):** Evaluating 10 builder models across 41 cumulative rounds shows that passing immediate tests does not prevent structural debt—downstream independent maintainers drop from 93.3% (`ref41`) to **50.3%–74.7%** `Future Pass@20` with **1.09×–1.95× Token Tax** (99% input tokens re-reading tangled code), and **82.1%** of downstream failures are **contract violations**. Prose-only refactoring reminders help (`+9.0 pp`) but do not close the gap, reinforcing Tryāvarta's bet on deterministic boundary contracts and Gate 2B **Structural Burden** (`L, D, E, C`) diagnostics.
>
> **Formal-Verification Precedent (David Fowler's Rattle + Lean HTTP/1.1 Experiment, Dec 2026):** Proving `Code ⊨ Contract` in a proof-carrying language (Anthropic's Rattle/AnTT) still passed when a spec rule was deliberately removed; only checking an independent Lean specification exposed two divergent `103 Early Hints` behaviors, `LF`-vs-`CRLF` 256-byte smuggling risks, and multi-header `Transfer-Encoding` composition across arbitrary lists. *"The proof was right. The spec was incomplete."*

---

## Three Falsifiable Bets (Tell Us Where They Break)

Tryāvarta separates **probabilistic authoring** from **deterministic verification** across a **Neurosymbolic Airlock**, connecting three loops around a **Shared Unified Gap Tracker (UGT)**:

1. **Coding agents never hold merge/promotion authority.**  
   Everything left of the Airlock (`Inner Loop`: `agents.md`, local hooks, session traces) is treated as *untrusted claimant work*. Only an isolated `Middle Loop` CI runner executes **Gate 2A** (reconciling local context declarations against authoritative systems of record) and **Gate 2B** (deterministic tests, contracts, mutation/property checks, browser E2E) and signs promotion receipts. **We reject LLM-as-a-Judge as a promotion oracle—and recognize that even code-coupled formal proofs require independent spec-completeness checks.**

2. **Append-only JSONL + CAPA beats integrated-test bloat.**  
   Instead of monolithic CSVs (merge-conflict magnets) or endless full-stack E2E tests, gaps and Intent-First work streams land in append-only JSONL (`ugt/ledger.jsonl`) and close via **CAPA** (`Root Cause Analysis -> Corrective Action -> deterministic Preventive Action -> Verified Effectiveness`). In real enterprise cycles, UGT also tracks `business_enhancement`, `infra_change`, `security_vulnerability`, `external_inspiration`, and `red_team_experiment` entries via `signal_source`, so **defect DRE % and Leakage % count only defects/vulnerabilities** rather than treating every UGT item as a defect (open for practitioner critique in [Discussion #3](https://github.com/scorpfromhell/tryavarta/discussions/3)). Outer-loop hardening favors additive unit/property/contract checks and inductive sequence invariants over multiplicative end-to-end suites.

3. **Two-Layer Context & Spec Authority beats prose-only agent instructions.**  
   Local repo graphs and contracts (`world-graph/graph.json`, `agents.md`, EARS specs) guide fast Inner Loop iteration, while Gate 2A/2B deterministically reconcile them against external registries and independent domain specs (recording missing evidence via **Honest Absence** instead of faking green status).

---

## Honest Scope: What Exists Today vs. What Is Still Open RFD

- **Working today in this repo (`v0.0.5`):** Shared Python verifier ([`scripts/verify_repo.py`](../scripts/verify_repo.py)) with generic `allOf`/`if`/`then`, negative schema-completeness fixtures, semantic `REQ`/`TC` non-vacuity checks, pre-`HEAD` World Graph prefix parity (`UGT-TRV-019`), and AST Structural Burden (`L, D/40, E, C=0`), headless Chromium Playwright E2E ([`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py)), append-only UGT + CAPA ledger with `signal_source` DRE isolation ([`ugt/ledger.jsonl`](../ugt/ledger.jsonl)), bitemporal App World Graph ([`world-graph/graph.json`](../world-graph/graph.json)), interactive RFD explainer ([`enterprise_verification_engineering.html`](enterprise_verification_engineering.html)), DuckDB-WASM Observatory ([`dashboard.html`](dashboard.html)), and coding-agent bootstrap guide ([`agent-implementation-guide.md`](agent-implementation-guide.md)).
- **Protected `main` & C# Brownfield Pilot (`v0.0.5`, `UGT-TRV-011`, `UGT-TRV-019`, `UGT-TRV-025`):** Repository ruleset [`30502224`](https://github.com/scorpfromhell/tryavarta/rules/30502224) enforces PR-only merge commits, deletion/force-push protection, and strict up-to-date CI checks on `main`. A non-blocking **C# (`pulse-csharp` / `palcs` + F\*) Shadow-Mode pilot** ([`experiments/pdd-kit-csharp-pilot/`](../experiments/pdd-kit-csharp-pilot/README.md), CI run [`51803074515`](https://github.com/scorpfromhell/tryavarta/actions/runs/51803074515)) demonstrates incremental brownfield seam verification (`[assembly: TranslateAnnotatedOnly]`), zero `PalLang` in Release IL, and spec mutation testing (`27/30 → 28/30`).
- **Promoted via Pass 2 Dogfooding & CI ([`ADR-0017`](../adrs/ADR-0017-spec-completeness-boundary-exhaustion-and-lean-invariants.md), `UGT-TRV-012` & `022..024`, `REQ-022..025`):** Shadow-Mode execution immediately surfaced real gaps—`3` missing schema/spec-vacuity guards (`verify_repo.py`), `3` `guard_commit.py` command-parser escapes (`echo "git commit" && ... --no-verify`, `-an`, `-c core.hooksPath=/dev/null`), and `3` `isDirectSqlPrompt` NL leaks (`Select ... from ...`, `Describe architecture`, `Describe tryavarta`). All defects completed CAPA remediation and promoted `--strict` regression suites (`exp_a` 11/11, `exp_b` 31/31, `exp_d` 11/11) plus Core `Lean 4.37.1` sequence proofs ([`TryavartaPolicy.lean`](../specs/formal/TryavartaPolicy.lean) `--require-lean --strict`) into [`.github/workflows/verify.yml`](../.github/workflows/verify.yml) (verified in CI run [`51526261025`](https://github.com/scorpfromhell/tryavarta/actions/runs/51526261025)).
- **Not built yet (intentionally deferred to RFC `0.1.0`+):** Cryptographic IETF SCITT / COSE receipt signing, KCL policy adapters, Tree-sitter `.wasm` multi-language AST extractors, and runtime Verification OTel Collectors.
- **Pass 2 Promoted ([`ADR-0018`](../adrs/ADR-0018-wirelab-claim-ladder-mutation-fuzz-conformance-and-disclosure.md), `UGT-TRV-027`, `REQ-026..030`, CI run [`51897700782`](https://github.com/scorpfromhell/tryavarta/actions/runs/51897700782)):** Clean-room adaptations inspired by `davidfowl/wirelab` (no code copied; no license declared, not accepting contributions) graduated into blocking CI: [`SECURITY.md`](../SECURITY.md) embargoed-finding policy, 7-level `claim_level` ladder + pinned PA `evidence_hashes` freshness (`exp_g` + native `verify_repo.py`), deterministic mutation testing (`exp_e`: `23/24` → `24/24` killed after fixing `M08` oracle masking), live JS/Python/Lean differential fuzzing (`exp_f`: `4,000` UGT + `4,000` SQL + `30` ROI batches, `0` mismatches, negative control `490` diffs), portable [`conformance/run_conformance.py`](../conformance/run_conformance.py) (`4/4` controls), and bounded concurrency modeling (`exp_i`: `51` states, `0` violations after fixing waiver-expiry-after-promotion, `4/4` mutants caught).
- **Pass 2 Promoted ([`ADR-0019`](../adrs/ADR-0019-clean-room-module-regeneration-and-ast-mutation.md), `UGT-TRV-028`, `REQ-035`, CI run [`51964328926`](https://github.com/scorpfromhell/tryavarta/actions/runs/51964328926)):** 3-wave blinded clean-room regeneration of `scripts/check_commit_msg.py` surfaced 7 missing `DRIFT_OR_FIX_RE` words, `CI_RUN_RE` boundary ambiguity, a Python 3.12 `Path.read_text(newline=)` CLI bug, 3 oracle-coupling bugs (`exp_b`, `exp_d`, `exp_e` `M01`–`M10` + `M04` 2-line masking), local shallow-clone drift (`UGT-TRV-006`), and silent `evidence_hashes` re-pinning (`UGT-TRV-018`); after CAPA spec tightening (`LLD` §3), AST mutation upgrade, and `capa_history` hardening, both Wave 3 runs passed `exp_b` (`31/31`), `exp_d` (`14/14`), AST `exp_e` (`24/24`, Wave 1 too post-`M04`), `11` pinned hashes, `35/35` probes, and CLI `(0,1,2,2)` with zero hand edits. Added `regen_tier: "clean_room_ready"`, blocking [`tests/exp_j_clean_room_contract.py`](../tests/exp_j_clean_room_contract.py) (`39/39`), and non-blocking [`.github/workflows/clean-room-regen-drill.yml`](../.github/workflows/clean-room-regen-drill.yml).
- **Pass 2 Promoted ([`ADR-0020`](../adrs/ADR-0020-clean-room-pilot-2-session-context.md), `UGT-TRV-029`, `REQ-005`/`REQ-036`, CI run [`51972372108`](https://github.com/scorpfromhell/tryavarta/actions/runs/51972372108)):** 2-wave blinded regeneration of `scripts/session_context.py` (CLI/stdin/JSON/subprocess hook) surfaced missing Antigravity `injectSteps` envelope specs, `LC_ALL=C` `UnicodeEncodeError`, `Path(__file__).parent.parent` vs. process `cwd` drift, and warning placement (`9/14` & `10/14` Wave 1); after adding `LLD` §4 and blocking [`tests/exp_k_session_context_contract.py`](../tests/exp_k_session_context_contract.py) (`14/14`), both Wave 2 runs passed `14/14` with zero hand edits. *(Same model family `inherit`; two bounded stdlib modules; orchestrator saw `session_context.py` earlier while subagents stayed 100% blind; `claim_level: "tested"`, not `independently_verified`.)*

---

## Where We Want Your Pushback Most

If you only have two minutes, tell us what breaks in your world on any of these open trade-offs:

1. **Brownfield / Legacy Monoliths:** Where does extracting seams for focused contract tests stop paying back compared to thin differential parity scaffolding?
2. **Non-Git Enterprise SaaS:** What is the lightest deterministic receipt pattern for Salesforce, SAP, or Workday metadata changes without turning admin work into heavy CI ceremonies?
3. **Multi-Agent Least-Privilege Scoping:** How should delegated OAuth/OIDC scopes attenuate when an orchestrator spawns sub-agents across repos and APIs?
4. **HITL Reviewer Fatigue:** How do you measure whether human approvers inspect verification packets rather than rubber-stamping high-volume agent PRs?
5. **Oracle Rot & IETF SCITT Profiles:** How do we catch green-but-stale Gate 2B tests over time, and how should SDLC verification payloads map onto RFC 9942/9943 COSE/SCITT receipts?

Pick any question on the [interactive Open Questions board](https://scorpfromhell.github.io/tryavarta/#open-questions), drop a blunt note in [GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions), try the [Clean-Room Adoption Spec & Agent Prompt](../conformance/CLEAN_ROOM_SPEC.md), explore the [Intent-First Development RFD](intent_first_development.html) (paired with [scorpfromhell/SDD](https://github.com/scorpfromhell/SDD)), or read the full [Interactive RFD Explainer](enterprise_verification_engineering.html) and [Observatory](dashboard.html).
