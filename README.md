# Tryāvarta (त्र्यावर्तः)

**Enterprise Verification Engineering: A Neurosymbolic Three-Loop Architecture**

> **Status:** RFD · Open for Discussion  
> **Version:** `v0.0.11` (RFD stage)  
> **License:** Apache-2.0

*Etymology:* From Sanskrit **Tryāvartaḥ** (*tri* "three" + *āvarta* "cycle, returning turn, vortex") — three distinct engineering loops converging around a single shared institutional memory.

> **Short on time? Critique this RFD in 30 seconds:** Read the **[3-Minute RFD Summary](docs/rfd-summary.md)** (leading with real agent failures & 3 falsifiable bets), browse the **[Interactive RFD Explainer](https://scorpfromhell.github.io/tryavarta/)** or **[DuckDB-WASM Observatory](https://scorpfromhell.github.io/tryavarta/dashboard.html)**, and tell us what breaks in your stack in **[GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions)**. *No EARS specs, MADR templates, or CI setup required just to critique ideas.*

**Choose a reading mode:** [Executive Brief](https://scorpfromhell.github.io/tryavarta/?view=exec) · [Developer Start](https://scorpfromhell.github.io/tryavarta/?view=dev) · [Full Reference Spec](https://scorpfromhell.github.io/tryavarta/?view=full) · [Research &amp; Tooling Radar](https://scorpfromhell.github.io/tryavarta/radar.html)

---

## Why Tryāvarta Exists

AI coding agents have made code generation abundant, shifting the primary software delivery bottleneck from **authoring** to **verification**. Across both greenfield and legacy brownfield codebases, ad-hoc agentic workflows fail in predictable ways:

* **Agent overclaiming:** Probabilistic models declare tasks complete or tests passing without executing deterministic checks.
* **Silent context drift:** Repo-local agent instructions diverge from authoritative security, data-classification, and disaster-recovery registries.
* **Combinatorial test bloat:** Asking agents to "add tests for this bug" rapidly accumulates slow, brittle full-stack integrated tests that obscure fault localization and invite reward-hacking.
* **Self-certification:** Treating LLM-as-a-Judge or workstation-local logs as promotion authority collapses the trust boundary between author and verifier.

**Tryāvarta** is a vendor-agnostic, CI-agnostic verification and governance architecture designed to turn these practitioner lessons into a repeatable operating model. It plugs into existing Git and CI/CD pipelines (such as Azure DevOps or GitHub Actions) without requiring a pipeline rewrite or locking teams into a single LLM or coding agent.

---

## Core Architecture: The Three-Loop Control Plane

Tryāvarta separates **probabilistic authoring** from **deterministic verification** across a **Neurosymbolic Airlock**, with all three loops converging on a common nexus—the **Shared Unified Gap Tracker (UGT)**.

1. **Inner Loop — Agentic Authoring *(Seconds / Minutes)***  
   Coding agents iterate rapidly against a repo-local **App World Graph** (`agents.md`, AST code maps, requirement traceability, spec-to-code mappings) with fast local backpressure. Everything on this side of the Airlock is treated as *untrusted claimant work* with zero signing authority.
2. **Middle Loop — Independent Verification *(PR / Hours)***  
   Isolated, deterministic gates enforce **Gate 2A** (cross-checking repo-local declarations against authoritative systems of record) and **Gate 2B** (blind mutation testing, property-based testing, contract checks, and legacy differential parity). Only the Middle Loop enforcement point holds signing keys to emit promotion receipts.
3. **Outer Loop — Compounding Governance *(Weeks / Portfolio)***  
   Mines cross-application patterns from the **Shared UGT** alongside proactive **External Standards & Field Patterns** (vetted via Shadow Mode + mandatory human sign-off) to permanently harden harnesses, gate rules, and stack adapters.

```mermaid
flowchart LR
    HUMAN(["Human Owner<br/>(Calibrated HITL / HOTL)"])
    SPECS["Specs & Contracts<br/>(SRS · HLD/LLD · ADRs ·<br/>Schemas · TP / RTM)"]

    subgraph INNER["Inner Loop (Seconds / Minutes)"]
        AW["App World Graph<br/>(agents.md, AST maps)"]
        AG["Coding Agent<br/>(Untrusted Claimant)"]
        AW <--> AG
    end

    AIRLOCK{{"Neurosymbolic<br/>Airlock"}}

    subgraph MIDDLE["Middle Loop (PR / Hours)"]
        G2A["Gate 2A<br/>Spec-Sync, Schema &<br/>Registry Checks"]
        G2B["Gate 2B<br/>Test Plan, Mutation &<br/>Formal Checks"]
        SIGN["Signing Point<br/>(Promotion Receipt)"]
        G2A --> G2B --> SIGN
    end

    subgraph OUTER["Outer Loop (Weeks / Portfolio)"]
        EXT["External Standards &<br/>Field Patterns<br/>(Shadow → HITL Promote)"]
        HARDEN["Hardened Harnesses,<br/>Gate Rules & Adapters"]
        EXT --> HARDEN
    end

    UGT[("Shared UGT<br/>(JSONL Ledger)")]

    HUMAN -.->|"Intent & Sign-off"| SPECS
    SPECS --> AW
    SPECS -.->|"Verify vs. Specs"| G2A
    HUMAN -.->|"HITL: Waivers & Merges"| AIRLOCK
    HUMAN -.->|"Promote? (HOTL Audit)"| EXT
    AG -->|"PR / Diff"| AIRLOCK --> G2A
    SIGN -->|"Receipt / Gaps"| UGT
    G2A -.->|"Drift Gaps"| UGT
    G2B -.->|"Test Gaps"| UGT
    UGT --> HARDEN
    HARDEN -.->|"Update Specs / Rules"| SPECS
    HARDEN -.->|"Update Gates"| G2A

    style HUMAN fill:#eef2ff,stroke:#4f46e5,stroke-width:2px,stroke-dasharray:5 3,color:#312e81
    style SPECS fill:#f0f9ff,stroke:#0284c7,stroke-width:2px,color:#0c4a6e
```

---

## The Four Load-Bearing Pillars

| Pillar | Core Invariant | Failure Mode Prevented |
| :--- | :--- | :--- |
| **1. Verification Independence** | The agent that writes the code can never authorize or sign its own promotion receipt. | LLM overclaiming & reward hacking |
| **2. Two-Layer Context Authority** | Local App World Graphs declare immediate context; Gate 2A reconciles them against authoritative systems of record. | Silent context & compliance drift |
| **3. Compounding Defect Memory** | Every local gap, bypass, or production escape feeds the Shared UGT to harden the harness across the portfolio. | Recurring defect classes |
| **4. Calibrated Human Oversight** | Mandatory HITL boundaries for high-risk intent and waivers paired with risk-weighted HOTL random-sample audits. | Oracle rot & HITL rubber-stamping |

---

## Key Operational Guardrails

* **Anti-Integrated-Test Bloat:** Outer Loop hardening defaults to focused unit/property-based invariants and explicit boundary contract checks (scaling *additively*) rather than full-stack integrated tests (scaling *multiplicatively*). Differential parity is used strictly as temporary scaffolding to safely recover undocumented legacy seams.
* **Anti-Defensive Controls:** Layered symbolic, neural, and socio-technical controls deter both algorithmic shortcuts (weakened assertions, World Graph tampering) and organizational shortcuts (permanent waivers, blame-shifting on gap trackers).
* **Append-Friendly Gap Tracking:** The Shared UGT uses append-friendly **JSONL** rather than monolithic CSVs to eliminate Git merge conflicts under concurrent multi-developer and multi-agent commits.
* **CAPA Closure Workflow (RCA &rarr; CA &rarr; PA &rarr; VoE):** Real gaps logged in the Shared UGT close through Root Cause Analysis (`proximate_trigger`, `systemic_root_cause`, `escaped_gate`), Corrective Action (immediate fix held at `shadow_trial`), Preventive Action (deterministic gate/check over prose-only rules), and Verification of Effectiveness (`status: "verified"` + CI/commit `evidence_ref` before promotion).
* **Honest Absence & Exact-Target Binding:** Missing or unauthenticated evidence is recorded explicitly as unverifiable rather than silently promoted; human approvals and time-boxed waivers bind to exact artifact digests.

---

## Standards Alignment & Emerging Tooling Radar

* **Target Attestation Standards:**
  * **RFC 9943 (IETF SCITT Architecture) & RFC 9942 (COSE Receipts):** Append-only transparency and portable, enforcement-point signed receipts.
  * **PAC-2026 Semantics:** Exact-target binding, non-compensating verification coordinates, honest absence, and single-use promotion permits.
* **Research Precedents & Empirical Benchmarks:**
  * **[SpaghettiCodeBench (`arXiv:2612.25624`)](https://arxiv.org/abs/2612.25624):** Shows 30/30 build-pass agents still drop to 50.3%–74.7% downstream `Future Pass@20` (vs. 93.3% reference) with 82.1% of failures from **contract violations** and 99% of **Token Tax** in input comprehension—motivating Gate 2B **Structural Burden** (`L, D, E, C`) diagnostics and input-token comprehension tracking in `metrics/agent-runs.jsonl`.
  * **[NeSyOps (Lamb, 2026 *AI Magazine*)](https://doi.org/10.1002/aaai.70127) & RAIL (Chiatti et al., 2026):** Frames formal verification as selective System 2 checks (reversibility × severity × observability) added to AgentOps/MLOps over a separate rule base; highlights AWS ARc's `Impossible` policy contradictions (`96.8%→100%` soundness, `25%→45.5%` recall), Verma et al. (2024) on ReAct, and Dining Philosophers deadlock freedom (`AG ¬Deadlock`). *XOps scope:* Tryāvarta governs build-time **coding-agent AgentOps** directly and provides an interoperable Airlock for runtime AgentOps/MLOps without replacing model-training/drift tooling.
  * **[`cognition` (`arXiv:2612.15388`)](https://arxiv.org/abs/2612.15388):** Original inspiration for Tryāvarta's **App World Graph** and `Symbolic[Neural]` Airlock; shows constrained transduction + typed World Graph + KADP beats LLM-only on cross-document rules (`80/80` vs. `16/80`, 20B + rules > `Sonnet 5.5` on every run) and proves unsolvability via exhausted search (`< 2 ms`). **Pass 2 Promoted** (`ADR-0021` Accepted, `UGT-TRV-030` + reopened `UGT-TRV-018`/`019`/`028`, `REQ-037..041`, CI run [`52000138533`](https://github.com/scorpfromhell/tryavarta/actions/runs/52000138533)): [`scripts/cognition_contracts.py`](scripts/cognition_contracts.py), typed edge `attrs` + `--snapshot`/`--diff-rev`, `capa.rca.error_layer`, Observatory `classifyDashboardIntent()`, `16` Lean 4.37.1 Core theorems (`2` axiom-free), and [`tests/exp_l_cognition_contracts.py`](tests/exp_l_cognition_contracts.py) (`12` pinned hashes).
* **Emerging Tooling Watchlist *(Non-Binding / Shadow-Mode)***:
  * **AEL (`ael.sh`) + KCL (CNCF):** Typed, KCL-backed App World Graph and deterministic drift checks (`ael.lock`).
  * **`agent-trace` (`agent-strace`):** Zero-LLM local session provenance and `cognitive-debt` tracking (strictly left of the Airlock).
  * **Apache Maka (Incubating):** Optional OS-sandboxed Inner Loop runtime host (workstation traces never replace Middle Loop receipts).
  * **PDD Kit (`githubnext/pdd-kit`):** Multi-language formal verification & spec-quality kit (Lean 4, Verus, LemmaScript, Pulse C/C#, Gobra, TLA+) with SPOTs, mutation/differential gates, and `// TRUSTED:` accounting (`trust-gate.mjs`). **Validated C# Shadow-Mode Pilot ([`experiments/pdd-kit-csharp-pilot/`](experiments/pdd-kit-csharp-pilot/README.md), CI run [`51803074515`](https://github.com/scorpfromhell/tryavarta/actions/runs/51803074515)):** `19.8s` cold install (Sigstore-verified), `2m33s` cold CI, `FormatLegacyAuditLine` `EXEMPT` under `[assembly: TranslateAnnotatedOnly]`, zero `PalLang` in Release IL, and `mutate --kind spec` `27/30 → 28/30`. **Airlock rule:** cross-family LLM adversaries assist Inner Loop discovery; only deterministic CI checks belong in Gate 2B.
  * **[`code-review-skill` (`eamodio/code-review-skill`, MIT)](https://github.com/eamodio/code-review-skill):** Multi-angle `/code-review` agent skill & Antigravity plugin with independent `CONFIRMED`/`PLAUSIBLE`/`REFUTED` verification, Angle B removed-behavior auditing, and tamper-resistant `REVIEW.md` loading pinned to the default branch's 40-char SHA (`git show <sha>:REVIEW.md`, hard security floor, add-check-only `@file` includes). **Airlock rule:** Inner Loop pre-PR hygiene & HITL packet prep only; never a Gate 2A/2B promotion oracle.

---

## Repository Structure

```text
tryavarta/
├── .agents/
│   ├── hooks.json                                # Antigravity SessionStart, PreToolUse & Stop hooks
│   └── rules/
│       └── tryavarta.md                          # Always-active Antigravity workspace rule
├── .githooks/
│   ├── commit-msg                                # Optional local Git hook for detailed commits
│   └── pre-commit                                # Optional local Git hook running verify_repo.py
├── .github/
│   ├── copilot-instructions.md                   # GitHub Copilot instructions bridge to agents.md
│   ├── hooks/
│   │   └── tryavarta-hooks.json                  # GitHub Copilot v1 session, guard & transcript hooks
│   └── workflows/
│       ├── verify.yml                            # CI gate (fetch-depth: 0, --require-jsonschema)
│       ├── pages.yml                             # GitHub Pages deployment + build-manifest.json
│       └── post-deploy-probe.yml                 # Post-deploy & nightly live Pages probe + prod UGT draft
├── agents.md                                     # Repo-local App World Graph & dogfooding contract
├── SECURITY.md                                   # Embargoed-finding stop rule (overrides Rule 3.7)
├── REVIEW.md                                     # Default-branch-pinned pre-PR Inner Loop review rules
├── README.md                                     # Project overview & RFD entry point
├── CONTRIBUTING.md                               # Three-channel RFD intake & World Graph triage loop
├── LICENSE                                       # Apache-2.0 License
├── conformance/
│   ├── README.md                                 # Portable conformance kit usage & controls
│   ├── CLEAN_ROOM_SPEC.md                        # Language-agnostic clean-room adoption spec & agent prompt
│   └── run_conformance.py                        # Zero-dependency polyglot conformance runner (6/6 controls)
├── docs/
│   ├── rfd-summary.md                            # 3-minute human-readable RFD summary & falsifiable bets
│   ├── radar.html                                # Offline research, standards & tooling radar
│   ├── saas-context-boundary.md                  # Airlock boundary position note for external SaaS / Company Brain
│   ├── og-preview.png                            # 1200x630 Open Graph social preview card
│   ├── agent-implementation-guide.md             # Agent-consumable Markdown implementation blueprint
│   ├── assessment.html                           # Zero-login 6-axis Verification Readiness self-assessment
│   ├── setup.html                                # Sūtrapāta (सूत्रपातः) zero-dep setup wizard & AI-interview prompt
│   ├── enterprise_verification_engineering.html  # Interactive RFD technical explainer
│   ├── intent_first_development.html             # Intent-First Development RFD (verbatim, SDD, MDD, graph, UGT+CAPA, loops)
│   └── dashboard.html                            # DuckDB-WASM Observatory & AG-UI/A2UI/WebMCP chat
├── schemas/
│   ├── ugt-record.schema.json                    # Draft 2020-12 schema for UGT records
│   ├── transcript-session.schema.json            # Draft 2020-12 schema for transcript index entries
│   ├── adr-record.schema.json                    # Draft 2020-12 schema for ADR index entries
│   ├── rtm-entry.schema.json                     # Draft 2020-12 schema for RTM + BABOK v3 RLM entries
│   ├── world-graph.schema.json                   # Draft 2020-12 schema for App World Graph JSON
│   ├── change-event.schema.json                  # Draft 2020-12 schema for git surface exposure events
│   ├── agent-run.schema.json                     # Draft 2020-12 schema for OTel-aligned agent runs
│   └── handoff-record.schema.json                # Draft 2020-12 schema for multi-agent WIP handoff leases
├── adrs/
│   ├── index.jsonl                               # Machine-readable ADR ledger with SHA-256 links
│   ├── adr-template.md                           # MADR 4.0 Minimal + World Graph template
│   └── ADR-0001..0029-*.md                       # Architecture Decision Records
├── handoff/
│   └── active.jsonl                              # Machine-readable WIP handoff & UTC-expiry lease ledger
├── transcripts/
│   ├── index.jsonl                               # Verbatim multi-agent session index
│   └── sessions/
│       └── TRN-2026-12-*.jsonl                   # Verbatim session transcripts
├── world-graph/
│   ├── rtm.jsonl                                 # Requirement Traceability Matrix + BABOK v3 RLM (REQ-001..062)
│   └── graph.json                                # Deterministic App World Graph
├── examples/
│   ├── sample_ugt.json                           # Illustrative UGT records (JSON array)
│   └── sample_ugt.jsonl                          # Same records in append-friendly JSONL format
├── ugt/
│   └── ledger.jsonl                              # Live dogfooding UGT ledger of real gaps & horizon trials
├── scripts/
│   ├── verify_repo.py                            # Shared verifier (local, hooks, and CI)
│   ├── build_world_graph.py                      # Deterministic App World Graph builder/checker/snapshot diff
│   ├── cognition_contracts.py                    # Stdlib transduction, KADP, delegation & BFS planner primitives
│   ├── handoff.py                                # Stdlib WIP handoff & UTC-expiry lease CLI (list/claim/release/verify)
│   ├── build_metrics.py                          # Deterministic git-history surface exposure builder
│   ├── build_agent_runs.py                       # OTel-aligned agent effort & LOC extractor
│   ├── capture_transcript.py                     # Verbatim transcript hook/CLI archiver + secret scan
│   ├── check_commit_msg.py                       # Detailed commit-message validator
│   ├── guard_commit.py                           # Shared PreToolUse/preToolUse commit guard
│   └── session_context.py                        # Shared SessionStart/sessionStart context + handoff emitter
├── metrics/
│   ├── change-events.jsonl                       # Deterministic git-history surface & PA exposure log
│   └── agent-runs.jsonl                          # Agent session effort & OTel GenAI honest-absence log
├── specs/
│   ├── srs/                                      # ISO/IEC/IEEE 29148 + EARS + INCOSE GtWR + BABOK v3
│   ├── hld/                                      # ISO/IEC/IEEE 42010 architecture description
│   ├── lld/                                      # ISO/IEC/IEEE 1016 low-level design
│   ├── tp/                                       # ISO/IEC/IEEE 29119-3 test plan & test cases
│   ├── formal/                                   # Standalone Lean 4 policy & sequence invariants (CI-verified)
│   └── ui/                                       # Material Design 3 design.md & Information Architecture ia.md
└── tests/
    ├── test_pages_e2e.py                         # Headless Chromium Playwright E2E for Pages UI
    └── exp_*.py                                  # Strict exp_a..o suites (vacuity, boundary, Lean 4, red-team, mutation, fuzz, freshness, concurrency, clean-room, cognition, handoff, nesyops, catch-point)
```

To explore the interactive architecture explainer, open `docs/enterprise_verification_engineering.html` directly in any modern browser, or visit the live [RFD Explainer](https://scorpfromhell.github.io/tryavarta/), [Verification Readiness Self-Assessment](https://scorpfromhell.github.io/tryavarta/assessment.html), [Intent-First Development RFD](https://scorpfromhell.github.io/tryavarta/intent_first_development.html), [External SaaS Context Boundary](docs/saas-context-boundary.md), and [DuckDB-WASM Observatory](https://scorpfromhell.github.io/tryavarta/dashboard.html) on GitHub Pages. Teams adopting Tryāvarta clean-room in their own projects can start with [`conformance/CLEAN_ROOM_SPEC.md`](conformance/CLEAN_ROOM_SPEC.md) (includes a copy-paste agent prompt and [`conformance/run_conformance.py`](conformance/run_conformance.py)) or the full blueprint in [`docs/agent-implementation-guide.md`](docs/agent-implementation-guide.md).

---

## Dogfooding Tryāvarta on This Repository

Even at the RFD stage, this repository practices a lightweight version of the architecture it proposes rather than relying on manual review or agent claims:

| RFD Concept | How It Is Dogfooded Here |
| :--- | :--- |
| **Inner Loop App World Graph & Hooks** | [`agents.md`](agents.md), [`.agents/rules/tryavarta.md`](.agents/rules/tryavarta.md), and [`.github/copilot-instructions.md`](.github/copilot-instructions.md) define the repo contract. Lifecycle hooks in [`.agents/hooks.json`](.agents/hooks.json) (Antigravity) and [`.github/hooks/tryavarta-hooks.json`](.github/hooks/tryavarta-hooks.json) (GitHub Copilot) inject rules at session start, block `--no-verify` (including shell chaining, bundled `-n` flags, and `core.hooksPath` overrides per `UGT-TRV-023`), enforce detailed commit messages (requiring `UGT-TRV-*` on drift/CI-run fixes), block unstaged derived artifacts (`world-graph/graph.json`, `metrics/*.jsonl`), guard against sibling UGT duplicates, archive transcripts on stop, and run [`scripts/verify_repo.py`](scripts/verify_repo.py) (plus `.githooks/pre-push` post-commit parity per `UGT-TRV-019` Cycle 3, CI run [`52470573274`](https://github.com/scorpfromhell/tryavarta/actions/runs/52470573274)). Humans can opt in locally via `git config core.hooksPath .githooks`. |
| **Connected App World Graph & BABOK v3 RLM** | [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) and [`world-graph/graph.json`](world-graph/graph.json) (compiled deterministically by [`scripts/build_world_graph.py`](scripts/build_world_graph.py)) connect every repository artifact, requirement (`REQ-001`–`REQ-062` with BABOK v3 lifecycle metadata), ADR, UGT gap, verbatim transcript, SHA-256 commit, and verifier check with bitemporal `valid_from*`/`valid_to*` timestamps, typed edge `attrs`, ground-atom snapshots (`--snapshot` / `--diff-rev`), and zero-drift checking ([ADR-0013](adrs/ADR-0013-bitemporal-world-graph-and-evolution-replay.md), [ADR-0021](adrs/ADR-0021-cognition-neurosymbolic-transduction-snapshots-and-traps.md)). |
| **Multi-Agent WIP Handoff & Lease Ledger** | [`handoff/active.jsonl`](handoff/active.jsonl) (8th schema [`schemas/handoff-record.schema.json`](schemas/handoff-record.schema.json)) + stdlib [`scripts/handoff.py`](scripts/handoff.py) (`list`/`claim`/`release`/`verify`) track active/paused WIP with UTC-expiry leases, surfaced cwd-scoped in [`scripts/session_context.py`](scripts/session_context.py) while keeping `exp_k` `14/14` unchanged ([ADR-0022](adrs/ADR-0022-multi-agent-wip-handoff-and-lease-ledger.md) Accepted, `UGT-TRV-031` `promoted`, `REQ-042`, CI run [`52469357997`](https://github.com/scorpfromhell/tryavarta/actions/runs/52469357997)). |
| **Formal Specs & Intent-First Gate** | [`specs/srs/`](specs/srs/SRS-tryavarta.md), [`specs/hld/`](specs/hld/HLD-tryavarta.md), [`specs/lld/`](specs/lld/LLD-verifier-and-observatory.md), [`specs/tp/`](specs/tp/TP-tryavarta.md), and [`specs/ui/`](specs/ui/design.md) enforce **EARS + INCOSE GtWR** linting, semantic non-vacuity anchors (`UGT-TRV-024`), and 1:1 `SRS ↔ RTM ↔ TP` traceability. **Intent-First Checkpointing** writes `REQ-*` (`proposed`) and `ADR-*` before code edits, backed by a deterministic **Spec-Sync Gate** (`[no-spec]` / `[chore]` escape hatch) in [`.github/workflows/verify.yml`](.github/workflows/verify.yml) and [`.githooks/pre-commit`](.githooks/pre-commit) ([ADR-0014](adrs/ADR-0014-intent-first-and-spec-sync-gate.md)). |
| **Verbatim Chat Transcripts** | Every agent session is indexed in [`transcripts/index.jsonl`](transcripts/index.jsonl) pointing to verbatim JSONL under `transcripts/sessions/` with exact `transcript_sha256` verification, fail-closed secret scanning via [`scripts/capture_transcript.py`](scripts/capture_transcript.py), honest `in_session_summary` vs `in_session_verbatim` parity (`UGT-TRV-026`), and a **PR transcript-presence gate** in CI (`UGT-TRV-011`). |
| **Architecture Decision Records (MADR 4.0)** | Significant architectural and governance choices live in `adrs/ADR-0001..0029-*.md` and [`adrs/index.jsonl`](adrs/index.jsonl), tied bidirectionally to sessions, UGT records, commits, and governed files. New ADRs (`ADR-0012+`) use [`adrs/adr-template.md`](adrs/adr-template.md) (**MADR 4.0 Minimal**: `Considered Options` + `Confirmation`). |
| **Middle Loop Independence** | Every push and PR to `main` runs [`.github/workflows/verify.yml`](.github/workflows/verify.yml) (`fetch-depth: 0`) on an isolated GitHub Actions runner invoking `scripts/verify_repo.py --require-jsonschema`, `tests/test_pages_e2e.py`, and strict `tests/exp_*.py` + `conformance/run_conformance.py` + Lean `v4.37.1` checks rather than trusting local or agent-reported status. |
| **Gate 2A (Contract & Cross-Ref Reconciliation)** | Validates all 8 schemas (`schemas/*.schema.json`) with generic `allOf`/`if`/`then` fallback + negative schema-completeness fixtures (`UGT-TRV-024`), JSON/JSONL parity, HTML `#ugt-jsonl-block` and 7-category alignment, 1:1 ADR/transcript file parity and SHA-256 digests, full SHA-256 commit existence via `git cat-file`, SemVer tag-to-doc parity (`UGT-TRV-014`), doc/spec ID & count parity (`UGT-TRV-017`), pinned `evidence_hashes` freshness (`UGT-TRV-027`), `handoff/active.jsonl` invariants (`ADR-0022`), and cross-reference integrity across all trackers. |
| **Gate 2B (Structural, Safety, Formal & Browser E2E)** | Scans all verbatim transcripts and `handoff/active.jsonl` for credentials/secrets (fail closed), checks balanced `<svg>` tags, resolves interactive `data-node` -> `NODES` and `data-copy-target` IDs, validates hook JSON configs, enforces zero case-insensitive path collisions, checks relative markdown links, computes Python AST **Structural Burden** (`L, D/40, E, C` with fail-closed `C == 0` cycle check; [ADR-0016](adrs/ADR-0016-structural-burden-and-comprehension-tax-dogfooding.md)), executes headless Chromium Playwright E2E ([`tests/test_pages_e2e.py`](tests/test_pages_e2e.py)), enforces strict **Spec-Vacuity** (`11/11`), **Boundary Exhaustion** (`31/31`), **Lean 4.37.1 Invariants** ([`specs/formal/TryavartaPolicy.lean`](specs/formal/TryavartaPolicy.lean) `--require-lean --strict`, `39` theorems incl. `6` axiom-free), and **Contract-Gaming Red-Team** (`17/17`, incl. `_ledger_diff_touches_capa()` & `--strict-exact` lag) gates ([ADR-0017](adrs/ADR-0017-spec-completeness-boundary-exhaustion-and-lean-invariants.md)), enforces **Mutation Testing** (`24/24` AST + snippet), **JS/Python/Lean Fuzzing** (`4,000` cases), **PA Hash Freshness** (`15` pinned hashes), **Portable Conformance** (`6/6` controls), and **Bounded Concurrency** (`51` states, `0` violations) ([ADR-0018](adrs/ADR-0018-wirelab-claim-ladder-mutation-fuzz-conformance-and-disclosure.md)), enforces the **Clean-Room Module Contracts** ([`tests/exp_j_clean_room_contract.py`](tests/exp_j_clean_room_contract.py), `39/39`, [ADR-0019](adrs/ADR-0019-clean-room-module-regeneration-and-ast-mutation.md); [`tests/exp_k_session_context_contract.py`](tests/exp_k_session_context_contract.py), `14/14`, [ADR-0020](adrs/ADR-0020-clean-room-pilot-2-session-context.md)), enforces **`cognition` Neurosymbolic Contracts** ([`tests/exp_l_cognition_contracts.py`](tests/exp_l_cognition_contracts.py), [ADR-0021](adrs/ADR-0021-cognition-neurosymbolic-transduction-snapshots-and-traps.md) Accepted, CI run [`52000138533`](https://github.com/scorpfromhell/tryavarta/actions/runs/52000138533)), enforces **Multi-Agent WIP Handoff Contracts** ([`tests/exp_m_handoff_contract.py`](tests/exp_m_handoff_contract.py), [ADR-0022](adrs/ADR-0022-multi-agent-wip-handoff-and-lease-ledger.md) Accepted, CI run [`52469357997`](https://github.com/scorpfromhell/tryavarta/actions/runs/52469357997)), enforces **Harness-Conjugacy Hardening & Drills** ([`tests/exp_p_harness_conjugacy.py`](tests/exp_p_harness_conjugacy.py), `6/6`, [ADR-0028](adrs/ADR-0028-harness-conjugacy-audit-hardening-and-invariants.md) Accepted), and verifies **Enterprise Project-Reality Right-Sizing Parity** ([`tests/exp_q_enterprise_adoption_guide.py`](tests/exp_q_enterprise_adoption_guide.py), [ADR-0029](adrs/ADR-0029-enterprise-tiered-conjugacy-adoption-guide.md) Accepted). |
| **Live UGT Ledger & CAPA Closure** | [`ugt/ledger.jsonl`](ugt/ledger.jsonl) tracks defects plus Intent-First work (`UGT-TRV-001`–`UGT-TRV-042`), classifying `signal_source` (`internal_defect`, `security_vulnerability`, `business_enhancement`, `infra_change`, `external_inspiration`, `red_team_experiment`) so non-defect entries never distort DRE % ([Discussion #3](https://github.com/scorpfromhell/tryavarta/discussions/3)); closes items via structured `capa` (`rca` with optional `error_layer`, `policy_finding`, and `earliest_catch_point`, `corrective_action`, `preventive_action`, `verification_of_effectiveness`) and blocks `status: "promoted"` without verified `evidence_ref` ([ADR-0007](adrs/ADR-0007-capa-workflow-for-ugt-closure.md), [ADR-0026](adrs/ADR-0026-dim-factory-assumption-catch-point-and-stop-line.md)). Undisclosed security vulnerabilities pause under [`SECURITY.md`](SECURITY.md) before public ledger upsert. |
| **Counterfactual ROI & Kellogg Logic Model** | [`metrics/change-events.jsonl`](metrics/change-events.jsonl) and [`metrics/agent-runs.jsonl`](metrics/agent-runs.jsonl) drive **DRE %**, **Production Leakage %**, **Repeat-Defect Rate**, **Counterfactual Escapes Avoided**, **Agent-vs-Manual Effort**, and the **Kellogg Logic Model** in [`docs/dashboard.html`](docs/dashboard.html). |
| **Honest Absence & Exact-Target Binding** | `verify_repo.py` fails closed if any required file (or `jsonschema` in CI) is missing. UGT enforces `honest_absence_flag: true` &rarr; `attestation_ref: null`, and `false` &rarr; full 64-hex SHA-256 URI (`git:commit:sha256:<64-hex>` for real repo fixes, never fabricated SCITT receipts). |
| **Automated Publishing & Observatory** | [`.github/workflows/pages.yml`](.github/workflows/pages.yml) runs only after `Verify Contracts, World Graph & Explainer` succeeds on `main` (`workflow_run`), publishing the explainer, [`docs/radar.html`](docs/radar.html), [`docs/assessment.html`](docs/assessment.html), [`docs/saas-context-boundary.md`](docs/saas-context-boundary.md), `build-manifest.json`, and [`docs/dashboard.html`](docs/dashboard.html) (DuckDB-WASM SQL, Chart.js, Cytoscape World Graph, WebMCP tools, and AG-UI/A2UI browser-LLM chat drawer) to [`scorpfromhell.github.io/tryavarta`](https://scorpfromhell.github.io/tryavarta/) ([ADR-0009](adrs/ADR-0009-duckdb-wasm-dashboard-and-agui-a2ui-webmcp.md)). [`.github/workflows/post-deploy-probe.yml`](.github/workflows/post-deploy-probe.yml) verifies live manifest SHA parity post-deploy and nightly ([`ADR-0023`](adrs/ADR-0023-post-merge-probe-green-lane-assessment-and-saas-boundary.md) Accepted, live probe [`52750584980`](https://github.com/scorpfromhell/tryavarta/actions/runs/52750584980)). |

### Honest Scope: Proven vs. Caveats vs. Deferred

#### Promoted in Blocking CI (`verify.yml`)
| Pack | ADR / UGT | Enforced Today | CI |
| :--- | :--- | :--- | :--- |
| **Formal & Red-Team** | [`ADR-0017`](adrs/ADR-0017-spec-completeness-boundary-exhaustion-and-lean-invariants.md) · `UGT-TRV-012`/`022`–`024` | `exp_a` `11/11`, `exp_b` `31/31`, Lean `4.37.1` (`21` theorem checks at the linked run, `2` axiom-free, `0` `sorryAx`), `exp_d` `16/16` | [`51526261025`](https://github.com/scorpfromhell/tryavarta/actions/runs/51526261025) |
| **Ladder, Mutation, Fuzz & Conformance** | [`ADR-0018`](adrs/ADR-0018-wirelab-claim-ladder-mutation-fuzz-conformance-and-disclosure.md) · `UGT-TRV-027` | [`SECURITY.md`](SECURITY.md), `exp_e` `24/24`, `exp_f` `4,000` cases (`0` diffs), `exp_g` (`13` hashes), `conformance` `6/6`, `exp_i` `51` states | [`51897700782`](https://github.com/scorpfromhell/tryavarta/actions/runs/51897700782) |
| **Clean-Room Pilot #1** | [`ADR-0019`](adrs/ADR-0019-clean-room-module-regeneration-and-ast-mutation.md) · `UGT-TRV-028` | `check_commit_msg.py` (`regen_tier: "clean_room_ready"`), `exp_j` `39/39`, `capa_history` lock, regen drill workflow | [`51964328926`](https://github.com/scorpfromhell/tryavarta/actions/runs/51964328926) |
| **Clean-Room Pilot #2** | [`ADR-0020`](adrs/ADR-0020-clean-room-pilot-2-session-context.md) · `UGT-TRV-029` | `session_context.py` Wave 2 `14/14` from `LLD` §4 alone; blocking `exp_k` `14/14` | [`51972372108`](https://github.com/scorpfromhell/tryavarta/actions/runs/51972372108) |
| **`cognition` Patterns** | [`ADR-0021`](adrs/ADR-0021-cognition-neurosymbolic-transduction-snapshots-and-traps.md) · `UGT-TRV-030` | Typed edge `attrs`, `--snapshot`/`--diff-rev`, transduction, KADP/allow-lists, `error_layer`, BFS unsolvability, `exp_l` (`6` traps × `5` trials, `0` leaks), `--strict-exact` parity | [`52000138533`](https://github.com/scorpfromhell/tryavarta/actions/runs/52000138533) |
| **WIP Handoff & Nested-Merge Fix** | [`ADR-0022`](adrs/ADR-0022-multi-agent-wip-handoff-and-lease-ledger.md) · `UGT-TRV-031` · `UGT-TRV-019` C3 | `handoff/active.jsonl` (8th schema), `scripts/handoff.py`, cwd-scoped hook banner, `exp_m` `4/4`, nested-merge `pre_head_history_rev()`, `.githooks/pre-push` | [`52469357997`](https://github.com/scorpfromhell/tryavarta/actions/runs/52469357997) · [`52470573274`](https://github.com/scorpfromhell/tryavarta/actions/runs/52470573274) |
| **Outer-Loop Pack (Probe, Green Lane, Assessment & SaaS Boundary)** | [`ADR-0023`](adrs/ADR-0023-post-merge-probe-green-lane-assessment-and-saas-boundary.md) · `UGT-TRV-032` | `docs/assessment.html` (Playwright E2E), `5` green-lane Lean 4 theorems (`21` total), `post-deploy-probe.yml` + `build-manifest.json` SHA parity, `docs/saas-context-boundary.md` | [`52750274954`](https://github.com/scorpfromhell/tryavarta/actions/runs/52750274954) · [`52750584980`](https://github.com/scorpfromhell/tryavarta/actions/runs/52750584980) |
| **Structure 4 Views, Radar, Staging Parity & Transcript Spool** | [`ADR-0024`](adrs/ADR-0024-structure-4-role-gated-explainer-and-radar.md) · `UGT-TRV-033`/`019` C5/`005` | `?view=exec\|dev\|full` modes, offline `docs/radar.html`, `_check_pages_staging_parity()`, stdlib `enum`-`if` fix (`UGT-TRV-024` C2), spool-then-flush `.tryavarta/transcript-spool/` + `tests/test_capture_transcript_spool.py` (`8/8`, `33/33` UGTs promoted) | [`52770408522`](https://github.com/scorpfromhell/tryavarta/actions/runs/52770408522) · [`52770814757`](https://github.com/scorpfromhell/tryavarta/actions/runs/52770814757) · [`52809585318`](https://github.com/scorpfromhell/tryavarta/actions/runs/52809585318) |
| **NeSyOps Deadlock, Contradiction & Translation** | [`ADR-0025`](adrs/ADR-0025-nesyops-deadlock-contradiction-rail-and-translation.md) · `UGT-TRV-034` | `exp_n` `4/4` (ring deadlock `14/1` vs. ordered `12/0`), canonical `handoff.py` `resources`, orthogonal `capa.rca.policy_finding`, `25` Lean `4.37.1` theorems (`2` axiom-free, `14/14` NL back-translations), `radar.html` + `OQ-9` (`34/34` UGTs promoted) | [`52964251014`](https://github.com/scorpfromhell/tryavarta/actions/runs/52964251014) · [`52964534267`](https://github.com/scorpfromhell/tryavarta/actions/runs/52964534267) |

#### Caveats
- **Clean-room pilots (`ADR-0019`/`0020`):** Same model family (`inherit`), two small stdlib modules; orchestrator saw `session_context.py` earlier (subagents stayed blind). Claim level is **`tested`**, *not* `independently_verified`.
- **`wirelab` study (`ADR-0018`):** Zero code copied (no license declared; repo does not accept contributions).
- **`cognition` (`ADR-0021`):** Stdlib simulations and a small synthetic packet; paper notes ~3× sequential-transduction latency and probabilistic errors (`6/1000` in §4.1).
- **WIP handoff (`ADR-0022`):** Unpushed edits in a paused remote VM stay invisible until pushed to a branch or Draft PR.
- **Outer-loop pack (`ADR-0023`):** Green-lane auto-approval is formally modeled in Lean 4 only (automated PR merge enforcement remains deferred to adopters / RFC `0.1.0+`); SaaS context boundary is a positioning note (no connectors built).
- **Remote devbox transcripts (`UGT-TRV-005`):** Live native `Stop`/`agentStop` capture is proven on both `github-copilot` (`TRN-2026-12-30-002`) and `antigravity-local` (`TRN-2026-12-30-004`); remote devbox VMs (`jetski_remote_agents_3p_devbox`) still do not mount host `.system_generated/logs/transcript.jsonl` and use honest `in_session_summary` fallback.

#### Deferred (RFC `0.1.0`+)
- Signed SCITT / COSE receipts · KCL policy checks · Tree-sitter `.wasm` AST extractors · Runtime Verification OTel Collector · Signed `SHA256SUMS` / release attestations

---

## Versioning & Release Plan (SemVer)

Tryāvarta follows a stage-gated Semantic Versioning plan ([ADR-0008](adrs/ADR-0008-semver-release-lifecycle.md)):

| Stage | SemVer | Milestone |
| :--- | :--- | :--- |
| **RFD** *(current)* | `0.0.x` (`v0.0.1` → `v0.0.11`) | Open discussion, interactive explainers (incl. `intent_first_development.html` + Brooks 1987 iterative-spec lineage), **Sūtrapāta** zero-dep setup wizard (`docs/setup.html`, `REQ-062`), root `REVIEW.md` & `code-review-skill` watchlist, Structure 4 role-gated views & offline `radar.html` (`ADR-0024`, `REQ-047..048`), harness-conjugacy research crosswalk (`ADR-0027`), ungated `assessment.html`, `saas-context-boundary.md` & `post-deploy-probe.yml` live manifest SHA parity (`ADR-0023`, `UGT-TRV-032`, `REQ-043..046`), Pages staging parity & stdlib `enum`-`if` fix (`UGT-TRV-033`, `UGT-TRV-024` C2), spool-then-flush transcript capture & CI tests (`UGT-TRV-019` C5, `UGT-TRV-005` promoted, `33/33` UGTs at that milestone), Human Owner trigger lanes & SDLC Specs in diagrams, pithy Honest Scope table, 3-minute RFD summary, agent implementation guide, Draft 2020-12 schemas, formal specs, Playwright E2E, CAPA & ROI Observatory (`capa_history` + `regen_tier`), Structural Burden & comprehension tax, `signal_source` DRE isolation, strict Spec-Vacuity / Boundary / Lean 4.37.1 (`39` public theorems, `6` axiom-free, `17/17` NL groups) / Red-Team (`16/16`) CI gates, strict Lean AST formal audit & isolation rules (`ADR-0027` Accepted, `ADR-0028` Accepted, `UGT-TRV-036` C2, `REQ-055..058`, `exp_p` `6/6`), enterprise-tiered project-reality adoption guide (`ADR-0029` Accepted, `UGT-TRV-041`, `REQ-059..060`, `exp_q`), active `main` ruleset (`30502224`), pre-`HEAD` World Graph parity, C# `pulse-csharp` Shadow-Mode pilot, transcript honesty (`UGT-TRV-026`), clean-room `wirelab` verification pack (`ADR-0018`, `exp_e..i`, `conformance/` `6/6`), clean-room module regeneration Pilots #1 & #2 (`ADR-0019`/`0020`, `UGT-TRV-028`/`029`, `exp_j` `39/39`, `exp_k` `14/14`, AST `exp_e` `24/24`, `regen_tier: "clean_room_ready"`, `clean-room-regen-drill.yml`), `cognition` neurosymbolic boundaries (`ADR-0021`, `UGT-TRV-030`, `exp_l`, `error_layer`, `--strict-exact`), multi-agent WIP handoff ledger (`ADR-0022`, `UGT-TRV-031`, `exp_m`, `handoff/active.jsonl`, `.githooks/pre-push`), hardened doc/spec capability-marker parity (`UGT-TRV-017` C8), `SECURITY.md`, NeSyOps deadlock/contradiction/`NL Back-Translation:` checks (`ADR-0025`, `UGT-TRV-034`, `exp_n`), dim-factory `earliest_catch_point` & stop-the-line boundaries (`ADR-0026`, `UGT-TRV-035`, `exp_o`, 41/41 promoted UGTs including PR-required-check rerun reconciliation script (`UGT-TRV-037` C2, `REQ-061`, `scripts/reconcile_pr_checks.py`); `15` pinned PA hashes), NIST Dec 30 2026 PQC timeline refresh (`crypto-transitions` superseding `NIST IR 8547`), and full `claim_level` backfill |
| **RFC** | `0.1.0` (`0.x.y`) | Normative Markdown RFC specs (`MUST`/`SHOULD` invariants), versioned schemas, CI templates |
| **Formalized** | `1.0.0`+ | Stable framework, policy packs, conformance fixtures, signed release provenance |

---

## How to Contribute (RFD Feedback)

This RFD is open for practitioner critique and co-design—**no EARS specs, MADR templates, or CI setup required to challenge ideas in [GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions)**. Feedback is especially welcome on:

* **Brownfield & SaaS Stack Adapters:** Lightweight deterministic receipts for legacy estates and low-code/SaaS platforms.
* **UGT Taxonomy Evolution:** Capturing upstream architecture, UI fidelity, and cross-system data contract gaps without creating metric gaming.
* **SCITT / SDLC Receipt Profiles:** Binding composite verification evidence and auto-expiring HITL waivers to standard receipt envelopes.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the three-channel RFD feedback loop (**[GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions)**, structured [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) forms, and verified PRs) that triages external input into `REQ-*`, `UGT-*`, `ADR-*`, and [`world-graph/graph.json`](world-graph/graph.json).

---

## License

Licensed under the [Apache License, Version 2.0](LICENSE).