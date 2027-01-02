# Tryāvarta Implementation Guide for Coding Agents

> **Lifecycle Status:** `RFD (0.0.10)` — Reference Adoption Blueprint *(Non-Normative until RFC `0.1.0`)*.  
> Coding agents can follow this guide **today** to bootstrap the Three-Loop Verification Architecture in any repository without waiting for the `0.1.0` RFC or `1.0.0` Formalized stage.

---

## 1. Architecture Overview (Three Loops + Airlock)

1. **Inner Loop (Local Authoring):** Coding agents work inside `agents.md` + local hooks (`.agents/hooks.json`, `.github/hooks/`, `.githooks/`), never bypassing verification or weakening assertions.
2. **Middle Loop (Independent CI):** An isolated CI runner (e.g., GitHub Actions with `fetch-depth: 0`) runs the **same** deterministic verifier (`scripts/verify_repo.py --require-jsonschema`) plus headless browser E2E (`Playwright`) on every push and PR.
3. **Outer Loop (Compounding Memory & ROI):** Escaped defects, drift, and friction are logged in append-only JSONL (`ugt/ledger.jsonl`), closed via **CAPA** (`RCA -> CA -> PA -> VoE`), linked in the **App World Graph** (`world-graph/graph.json`), and surfaced via **DRE / Counterfactual ROI / Kellogg Logic Model** telemetry.

### 1.1 Project-Reality Decision Matrix (Choose the Lightest Slice — `ADR-0029`)

Before adding checks or theorem provers to a target repository, classify **what kind of system you are actually modifying**. Never force Lean 4 proofs, `lakefile.toml`, `StatementCheck`, or SHA-256 artifact manifests onto everyday product apps, Brownfield seams, or SaaS customizations.

**Always ask two Intent-First questions before editing code:**
1. *"What state needed to reproduce or roll back this change lives outside Git?"* Label it **`0`** (Git-only), **`1+`** (explicit tenant toggle, env var, manual flag, platform rollup), or **`∞`** (tribal knowledge — stop and capture or escalate before coding).
2. *"Which boundary labels are pinned externally vs. free to rename or refactor?"* Pin API schemas, webhook keys, error codes, idempotency keys, and CLI exit codes; leave internal helpers and vendor-internal IDs/DOM free to change.

| Project Reality | Default Intent-First Setup | Default Verification Loop Setup | Skip / Defer |
| :--- | :--- | :--- | :--- |
| **Greenfield** | Pin external boundary early (`REQ-*` / `ADR-*`) | Clean-checkout determinism (`TZ=UTC`, `LC_ALL=C`) in CI template + replayable test seeds | Lean 4 unless C1/C2 policy core |
| **Brownfield** *(legacy monolith)* | External-state inventory + pin external seams, leave ugly internals free (`TranslateAnnotatedOnly` style) | Golden replayable failing witness payloads + short multi-step tests on critical business flows | Full-repo rewrites or blanket formalization |
| **SaaS Customizations** *(Salesforce, SAP, Workday, low-code)* | **Mandatory** `0`/`1+`/`∞` external-state budget; pin business outcomes, **never** vendor-internal IDs/DOM | Sandbox multi-step workflow sequences across vendor upgrades + thin metadata export diffs | Lean 4, `StatementCheck`, custom SaaS RAG indices |
| **Cross-System Integrations** *(spans the above)* | Pinned contract boundary split + out-of-band webhook/key/flag inventory | **All four habits:** external-state budget, pinned-boundary contract checks, sanitized replayable failing witness, multi-step ordering/retry/rollback sequence tests | Single-call mocks as the only integration gate |
| **Control Plane / C1–C2 Policy Core** | EARS + MADR + `earliest_catch_point` + stop-the-line criteria | AST formal audit, `isolation-rules.json`, mutation/fuzz, clean detached-HEAD recovery drill (`exp_p`) | Treating local proof output as Middle Loop authority |

---

## 2. Target Repository Layout (Minimum Viable Adoption)

```text
<your-repo>/
├── agents.md                     # Lowercase agent contract (no parallel AGENTS.md)
├── SECURITY.md                   # Embargoed-finding stop rule (overrides public UGT logging)
├── conformance/                  # Portable CLEAN_ROOM_SPEC.md + run_conformance.py
├── .githooks/                    # Optional local pre-commit, commit-msg & pre-push seatbelts
├── .github/workflows/verify.yml  # Independent Middle Loop CI (fetch-depth: 0)
├── schemas/                      # Draft 2020-12 JSON Schemas (incl. handoff-record.schema.json)
├── handoff/active.jsonl          # Machine-readable WIP handoff & UTC-expiry lease ledger
├── specs/
│   ├── srs/                      # EARS + INCOSE GtWR requirements (requirements.ears.jsonl)
│   ├── hld/                      # ISO/IEC/IEEE 42010 architecture description
│   ├── lld/                      # ISO/IEC/IEEE 1016 low-level design
│   ├── tp/                       # ISO/IEC/IEEE 29119-3 test cases (test-cases.jsonl)
│   └── ui/                       # design.md (M3 tokens/accessibility) & ia.md (sitemap/flows)
├── adrs/
│   ├── adr-template.md           # MADR 4.0 Minimal (Considered Options + Confirmation)
│   └── index.jsonl               # 1:1 SHA-256 ADR index (accepted ADRs are immutable)
├── ugt/ledger.jsonl              # Append-only Unified Gap Tracker + CAPA records
├── transcripts/                  # Verbatim session logs + secret-scan index
├── world-graph/
│   ├── rtm.jsonl                 # Traceability + BABOK v3 RLM (lifecycle_state, priority)
│   └── graph.json                # Deterministic graph built by scripts/build_world_graph.py
├── scripts/                      # verify_repo.py, build_*, cognition_contracts.py, handoff.py, hooks
├── metrics/                      # Deterministic change-events.jsonl & agent-runs.jsonl
└── tests/                        # Unit/PBT + exp_a..exp_m + headless Playwright browser E2E tests
```

---

## 3. Step-by-Step Implementation Checklist for Coding Agents

### Step 1: Bootstrap Governance & Honest Absence
1. Create lowercase `agents.md` defining:
   - Never use `git commit --no-verify`.
   - Never fabricate receipts (`honest_absence_flag: true` and `attestation_ref: null` whenever deterministic evidence is absent).
   - Keep filenames case-collision-safe across Linux, macOS, and Windows.
2. Add Draft 2020-12 schemas (`schemas/*.schema.json`) for UGT, ADRs, RTM, Transcripts, World Graph, Metrics, and WIP Handoffs.
3. *(Optional Inner Loop Pre-PR Hygiene)* Add a root `REVIEW.md` (following [`eamodio/code-review-skill`](https://github.com/eamodio/code-review-skill)) read strictly from the default branch's 40-char SHA (`git show <sha>:REVIEW.md`) so PR diffs cannot weaken review rules, enforce a hard security floor, and run a removed-behavior audit (Angle B) before human review—keeping `/code-review` strictly claimant-side and never a Gate 2A/2B substitute.

### Step 2: Add Formal Specs & Traceability (Intent-First)
1. **Intent-First Checkpointing:** On any new feature or behavioral change, write the `REQ-*` (with `lifecycle_state: "proposed"`) and/or `ADR-XXXX` **before editing code/UI/schemas**, so any token-limit interruption still preserves intent on disk.
2. Write requirements in `specs/srs/requirements.ears.jsonl` using **EARS** patterns (`When...`, `While...`, `If... then...`, `Where...`, or ubiquitous `... shall ...`) with zero **INCOSE GtWR** ambiguity words (`TBD`, `etc.`, `and/or`, `fast`, `adequate`, `user-friendly`).
3. Add **BABOK v3 RLM** fields (`lifecycle_state`, `priority`, `release_target`, `version`, `approved_by`, `change_impact`) to `world-graph/rtm.jsonl`.
4. Map every `REQ-*` 1:1 to an executable `TC-*` in `specs/tp/test-cases.jsonl`.
5. For UI surfaces, add `specs/ui/design.md` (color/typography tokens, WCAG AA contrast, responsive rules) and `specs/ui/ia.md` (navigation & progressive disclosure).
6. **Decide What Stops the Line (*Dim Software Factory*, [`ADR-0026`](../adrs/ADR-0026-dim-factory-assumption-catch-point-and-stop-line.md)):** Letting an agent add tests is useful; letting it edit acceptance criteria gives it two ways to resolve a failure—only one fixes the software.

| The agent can fix on its own | The agent cannot change | Stop and escalate to an engineer |
| :--- | :--- | :--- |
| Violations of agreed architecture rules, failing lint or analysis checks, missing tests | Acceptance criteria (`REQ-*` / protected oracles), public API contracts, security policies | Breaking changes for customers, the same check failing after repeated fix attempts |

### Step 3: Enforce MADR 4.0 Minimal ADRs & CAPA Closure
1. Record significant architectural decisions using `adrs/adr-template.md` (**MADR 4.0 Minimal**: `Decision Drivers`, `Considered Options`, `Decision Outcome`, `Consequences`, `Confirmation`). Treat accepted ADRs as immutable.
2. Log defects, security vulnerabilities, business enhancements, infrastructure changes, and external horizon trials in `ugt/ledger.jsonl` under the 7 UGT categories (`architecture_design_gap`, `ui_design_fidelity_gap`, `data_contract_gap`, `harness_verification_gap`, `pipeline_infra_gap`, `security_compliance_gap`, `brownfield_undocumented_behavior`), and classify `signal_source` (`internal_defect`, `security_vulnerability`, `business_enhancement`, `infra_change`, `external_inspiration`, `red_team_experiment`) so non-defect entries never distort DRE/Leakage metrics. If a new failure exposes an incomplete PA for an existing root cause, **reopen and update that existing `UGT-*` record in place** (`status: "shadow_trial"`, archiving the prior cycle in `capa_history`) rather than inserting a sibling ID.
3. Close every UGT via **CAPA**: `rca` (`proximate_trigger`, `systemic_root_cause`, `escaped_gate`, optional `error_layer`, optional `policy_finding`, and optional `earliest_catch_point` asking *"Where could we have caught that assumption before the agent built on it?"*) → `corrective_action` (`shadow_trial`) → `preventive_action` (deterministic check in verifier/hooks) → `verification_of_effectiveness` (`status: "verified"` + CI `evidence_ref` before `status: "promoted"`). Always stage regenerated derived artifacts (`world-graph/graph.json`, `metrics/*.jsonl`) atomically in the same commit.

### Step 4: Build Deterministic Middle Loop & Browser Oracles
1. Implement a single shared verifier (`scripts/verify_repo.py`) run by both local hooks and CI (`--require-jsonschema`).
2. Add **PR transcript-presence** and **Spec-Sync** gates in CI (failing PRs that touch `docs/`, `scripts/`, `schemas/`, or `tests/` without updating `specs/`, `adrs/`, or `world-graph/rtm.jsonl` unless waived with `[no-spec]` / `[chore]`).
3. For any static or client-side web UI (HTML/JS/WASM), **never rely on regex checks alone**: add a headless Chromium **Playwright E2E** test (`tests/test_pages_e2e.py`) asserting zero `pageerror`s and zero `Error:` bubbles across interactive controls.
4. Build `world-graph/graph.json` (optionally with bitemporal `valid_from_commit` / `valid_from` / `valid_to*` timestamps for evolution replay) and `metrics/change-events.jsonl` deterministically and fail CI on any drift.
5. **Prevent Structural Debt (SpaghettiCodeBench, `arXiv:2612.25624`):** Compute deterministic AST-based **Structural Burden** (`L, D/40, E, C`) in `scripts/verify_repo.py` (fail-closed on import cycles `C > 0`, Shadow Mode diagnostics for control-flow `L`, 40-token duplication `D/40`, and dependency edges `E`) and surface **Input-Token Comprehension Tax** (`in/out` ratio and `in-tok/file` with Honest Absence fallback) from `metrics/agent-runs.jsonl`.
6. **Guard Against Incomplete Specs & Parser Differentials *(Verified in Gate 2B — ADR-0017)*:** Pair code-coupled checks with generic `allOf`/`if`/`then` validation, negative schema-completeness fixtures + semantic `REQ`/`TC` non-vacuity anchors (`verify_repo.py` / `exp_a`), quote-aware command/SQL-vs-NL boundary matrices (`exp_b`), independent Core Lean 4 sequence invariants (`exp_c --require-lean`), and Inner-Loop contract-gaming red-team benchmarks (`exp_d`) so semantic hollowing and parser bypasses fail closed in CI.
7. **Track Claim Levels, Mutation/Fuzz Coverage & Embargoed Findings *(Verified in Gate 2B — ADR-0018)*:** Add `SECURITY.md` overriding immediate public gap logging for undisclosed vulnerabilities, annotate `claim_level` (`specified` .. `independently_verified`) and pinned `evidence_hashes` SHA-256 digests (`exp_g` + `verify_repo.py`), run deterministic mutation testing (`exp_e`, `24/24` killed) and live cross-runtime differential fuzzing (`exp_f`, `4,000` seeded cases), ship a zero-dependency polyglot `conformance/run_conformance.py` (`--verifier-path`, `6/6` controls incl. oracle rot & dangling RTM links), and bound-check concurrent multi-agent transitions (`exp_i`, `51` states, `0` violations).
8. **Tag & Drill Clean-Room Regenerable Modules *(Optional Tier 3 — ADR-0019 / REQ-035, ADR-0020 / REQ-036)*:** For small pure-logic modules (`regen_tier: "clean_room_ready"` in `world-graph/rtm.jsonl`: Pilot #1 `scripts/check_commit_msg.py`, Pilot #2 `scripts/session_context.py`), publish exact regex/boundary/runtime-version/CLI contracts in `specs/lld/`, use AST-based mutation testing (never snippet-matching) in `tests/exp_e_mutation_testing.py` + subprocess CLI checks (`tests/exp_j_clean_room_contract.py`, `tests/exp_k_session_context_contract.py`), and triage blinded regeneration failures as spec/oracle gaps via UGT/CAPA before regenerating.
9. **Apply `cognition` (`arXiv:2612.15388`) Neurosymbolic Contracts *(Verified in Gate 2B — ADR-0021 Accepted / REQ-037..041)*:** Export canonical hashable World Graph snapshots (`scripts/build_world_graph.py --snapshot` / `--diff-rev`) with typed edge `attrs`, enforce `--strict-exact` pre-commit metric parity, post-commit `.githooks/pre-push` parity (`UGT-TRV-019` C3), and `_ledger_diff_touches_capa()` (`guard_commit.py` / `.githooks/pre-commit`), isolate LLM I/O behind constrained transduction (`EnumClassifier`, `ModelPopulator`, `FactDescriber`, `⊥` abstention), enforce KADP `P = ∅` gap exceptions, rank-tie ambiguity errors, and acyclic `in_o` allow-lists (`scripts/cognition_contracts.py`), tag root causes with optional `capa.rca.error_layer`, verify Lean 4.37.1 Core theorems (`exp_c`, `21` checked theorems incl. `2` axiom-free post-`ADR-0023`) + snapshot BFS unsolvability, and track `leaks`, `over_blocks`, `review_load`, and 95% Wilson CIs in `tests/exp_l_cognition_contracts.py`.
10. **Maintain a Machine-Readable WIP Handoff & Lease Ledger *(Verified in Gate 2B — ADR-0022 Accepted / REQ-042)*:** Track in-flight workstreams in `handoff/active.jsonl` (`schemas/handoff-record.schema.json`) via `scripts/handoff.py` (`list`, `claim`, `release`, `verify`), push checkpoints early to a branch/Draft PR before pausing, and surface active/expired-lease handoffs cwd-scoped in `scripts/session_context.py` (`tests/exp_m_handoff_contract.py`).
11. **Spool Live Transcripts & Verify Post-Deploy Live Pages Parity *(ADR-0023 / ADR-0024 Accepted / UGT-TRV-019 C5, UGT-TRV-033, UGT-TRV-005)*:** Stage live `Stop`/`agentStop` `transcriptPath` captures into gitignored `.tryavarta/transcript-spool/` and promote atomically with `python3 scripts/capture_transcript.py --flush-spool` (`tests/test_capture_transcript_spool.py` `8/8` incl. missing-`transcriptPath` `in_session_summary` fallback). Enforce `_check_pages_staging_parity()` between `docs/*.html`, E2E routes, and `.github/workflows/pages.yml` (`build-manifest.json`), and smoke-probe live deployments via `.github/workflows/post-deploy-probe.yml`.
12. **Apply NeSyOps Deadlock, Contradiction & Stage 4 Translation Guardrails *(Verified in Gate 2B — ADR-0025 Accepted / UGT-TRV-034 / REQ-049..052)*:** Fix uncovered runtime states in the **rule base / deterministic Gate 2A–2B check**, never solely by patching `agents.md` prose (Lamb, 2026 Fig. 1). Model **circular-wait deadlock freedom** (`AG ¬Deadlock`) alongside safety invariants and sort optional `handoff/active.jsonl` `resources` canonically via `scripts/handoff.py` (`tests/exp_n_nesyops_contracts.py`: unordered `14` states / `1` deadlock vs. ordered `12` states / `0` deadlocks). Separate contradictory rule bases (`capa.rca.policy_finding: "impossible_contradiction"`) from `agent_error` and from the pinned `error_layer` enum (`scripts/cognition_contracts.py`: `evaluate_policy_claims()`). Include plain **`NL Back-Translation:`** comments on every formal theorem group in `specs/formal/TryavartaPolicy.lean` (`14/14` groups, `25` theorems) so human reviewers audit semantic fidelity against `REQ-*` prose. Cross-walk `C1`–`C4` risk profiles to NIST AI RMF, EU AI Act, and DO-178C conceptually (never as certification claims).

---

## 4. Reference Links in This Repository
* **Clean-Room Adoption Spec & Agent Prompt:** [`../conformance/CLEAN_ROOM_SPEC.md`](../conformance/CLEAN_ROOM_SPEC.md) · Runner: [`../conformance/run_conformance.py`](../conformance/run_conformance.py)
* Interactive RFD Explainer: [`enterprise_verification_engineering.html`](enterprise_verification_engineering.html) · Research & Tooling Radar: [`radar.html`](radar.html)
* Verification Readiness Self-Assessment: [`assessment.html`](assessment.html) · **Sūtrapāta Setup Wizard (सूत्रपातः):** [`setup.html`](setup.html) · External SaaS Context Boundary: [`saas-context-boundary.md`](saas-context-boundary.md)
* Live Telemetry & Kellogg ROI Observatory: [`dashboard.html`](dashboard.html)
* Dogfooding Contract: [`../agents.md`](../agents.md) · Disclosure Policy: [`../SECURITY.md`](../SECURITY.md) · Contribution Loop: [`../CONTRIBUTING.md`](../CONTRIBUTING.md)
