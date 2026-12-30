# High-Level Architecture Description (HLD) — Tryāvarta

**Standard Alignment:** ISO/IEC/IEEE 42010 (Architecture Description)  
**Governing ADRs:** [`../../adrs/index.jsonl`](../../adrs/index.jsonl)

---

## 1. Stakeholders & Concerns (ISO/IEC/IEEE 42010 §5.3)

| Stakeholder | Core Concerns | Primary Views |
|---|---|---|
| **Platform / Verification Engineers** | Independent CI gates, zero-drift ledgers, SHA-256 Git compatibility, honest absence. | Middle Loop & Data Contract View |
| **Coding Agents & Developers** | Fast local feedback, clear seatbelt rules, non-destructive pre-commit checks. | Inner Loop View |
| **Enterprise Architects / Leadership** | Traceability (`REQ` → `ADR` → `Artifact` → `TC`), CAPA closure, counterfactual ROI & DRE. | Outer Loop & Observatory View |
| **Public Readers / Reviewers** | Interactive RFD clarity, offline-capable static Observatory on GitHub Pages. | Presentation & UI View |

## 2. Three-Loop Architectural Viewpoint

```mermaid
flowchart LR
  H(["Human Owner (HITL / HOTL)"])
  S["Specs & Contracts (SRS · HLD/LLD · ADRs · Schemas · TP/RTM)"]
  subgraph Inner["Inner Loop (Local Authoring)"]
    A["agents.md + Hooks (.agents/, .github/, .githooks/ pre-commit & pre-push) + handoff/active.jsonl"] --> B["Shared Verifier (scripts/verify_repo.py)"]
  end
  subgraph Middle["Middle Loop (Independent CI)"]
    B --> C[".github/workflows/verify.yml (--require-jsonschema, --require-lean)"]
    C --> D["Playwright E2E + exp_a..exp_m --strict + conformance 6/6"]
  end
  subgraph Outer["Outer Loop (Compounding Memory & ROI)"]
    D --> E["UGT + CAPA (ugt/ledger.jsonl + capa_history + error_layer)"]
    E --> F["World Graph & Metrics (world-graph/graph.json, metrics/*.jsonl)"]
    F --> G["GitHub Pages (Explainers + DuckDB-WASM Observatory)"]
  end
  H -.->|"Intent & Sign-off"| S
  S --> A
  S -.->|"Spec-Sync & Oracles"| C
  style H fill:#eef2ff,stroke:#4f46e5,stroke-width:2px,stroke-dasharray:5 3,color:#312e81
  style S fill:#f0f9ff,stroke:#0284c7,stroke-width:2px,color:#0c4a6e
```

## 3. Trust Boundaries & Invariants

1. **Inner → Middle:** Local agents never self-certify. Local hooks enforce `--strict-exact` parity on `metrics/change-events.jsonl` and `metrics/agent-runs.jsonl` (`.githooks/pre-commit`) plus post-commit parity before push (`.githooks/pre-push`, `UGT-TRV-019` C2/C3). GitHub Actions (`fetch-depth: 0`) re-runs `scripts/verify_repo.py --require-jsonschema`, `tests/test_pages_e2e.py`, `--strict` spec-vacuity, boundary, Lean `4.37.1` (`specs/formal/TryavartaPolicy.lean`, `21` checked theorems incl. `2` axiom-free, `0` `sorryAx`), and red-team (`16/16`) suites (`ADR-0017`), plus mutation (`exp_e` `24/24`), live JS/Python/Lean differential fuzzing (`exp_f` `4,000` cases), PA hash freshness (`exp_g`, `13` hashes), portable conformance (`conformance/run_conformance.py`, `6/6`), and bounded concurrency (`exp_i`, `51` states) suites (`ADR-0018`), plus `tests/test_capture_transcript_spool.py` (`8/8`).
2. **Middle → Outer:** `pages.yml` (`workflow_run`) only stages `_site/` after `verify.yml` succeeds.
3. **Honest Absence, Claim Ladder & Metric Integrity:** Missing evidence sets `honest_absence_flag: true` and `attestation_ref: null`; `status: "promoted"` is blocked until `capa.verification_of_effectiveness.status == "verified"`. Optional `claim_level` (`specified` .. `independently_verified`) and SHA-256 `evidence_hashes` distinguish tested/model-checked/connected evidence and catch silent preventive-check weakening (`oracle rot`). Defect KPIs (`DRE %`, `Production Leakage %`, `Repeat-Defect Rate`) count only `internal_defect` and `security_vulnerability` `signal_source` entries, isolating `business_enhancement`, `infra_change`, `external_inspiration`, and `red_team_experiment` work streams.
4. **Embargoed-Finding Boundary:** Undisclosed security vulnerabilities pause under [`SECURITY.md`](../../SECURITY.md) before public `ugt/ledger.jsonl`, PR, or transcript publication.
5. **Regenerable-Module Clean-Room Boundary (`ADR-0019` / `REQ-035`, `ADR-0020` / `REQ-036`):** Layer A derived graphs/metrics remain 100% deterministic compilers; Layer B holds durable specs, `capa_history`, and blind behavioral/AST/subprocess oracles (`exp_b`, `exp_d`, AST `exp_e`, `exp_j` `39/39`, `exp_k` `14/14`); Layer C modules tagged `regen_tier: "clean_room_ready"` in `world-graph/rtm.jsonl` (`check_commit_msg.py`, `session_context.py`) are regenerated cold without access to old source, git history, or test code. Re-pinning `evidence_hashes` on promoted UGTs requires archiving the prior cycle in `capa_history` (`guard_commit.py`).
6. **Neurosymbolic Boundary (`ADR-0021` / `REQ-037..041`, `arXiv:2612.15388`):** LLM I/O stays isolated behind typed constrained transduction with `⊥` abstention (`scripts/cognition_contracts.py`, Observatory `classifyDashboardIntent()`), hashable World Graph snapshots with `(F-, F+)` deltas and typed edge `attrs`, KADP `P = ∅` / rank-tie control flow, acyclic `in_o` allow-lists, optional `capa.rca.error_layer` attribution, BFS unsolvability proofs, and blocking `tests/exp_l_cognition_contracts.py`.
7. **Multi-Agent WIP Handoff & Quota Resilience (`ADR-0022` / `REQ-042`):** Active/paused workstreams live in `handoff/active.jsonl` (8th Draft 2020-12 schema `schemas/handoff-record.schema.json`), managed via stdlib `scripts/handoff.py` (`list`/`claim`/`release`/`verify`), surfaced cwd-scoped in `scripts/session_context.py` (preserving `exp_k` `14/14`), and enforced by `verify_repo.py` step `10b` and blocking `tests/exp_m_handoff_contract.py` (`4/4`).
8. **Post-Merge Live Probe, Commit-Bound Green Lane, Readiness Self-Assessment & External SaaS Boundary (`ADR-0023` Accepted / `UGT-TRV-032` `promoted` / `REQ-043..046`, CI runs `52750274954` & `52750584980`):**
   - *Post-merge runtime probe:* `pages.yml` emits `build-manifest.json` (with `commit_sha` and artifact SHA-256 digests); `.github/workflows/post-deploy-probe.yml` runs `tests/test_pages_e2e.py --base-url` (+ `--expected-sha` post-deploy) after deployment and nightly, opening draft `detected_at_gate: "production"` UGT issues on failure without ever auto-patching `main`.
   - *Commit-bound green lane:* `specs/formal/TryavartaPolicy.lean` models `greenLaneEligible` (21 total theorem checks including 5 new theorems) proving low-risk auto-approval applies only to `c4LowRisk`, matches a single `verifiedSha == targetSha`, excludes protected paths, rejects `honestAbsence = true` or active waivers, and fails closed when the revert-rate guardrail trips.
   - *Ungated readiness diagnostic & SaaS boundary:* `docs/assessment.html` scores 6 verification axes client-side (zero email gate, zero backend) linking straight into GitHub Discussions; `docs/saas-context-boundary.md` keeps external Slack/Jira/Zendesk/Drive/Company Brain indices strictly left of the Airlock until promoted into versioned, SHA-256-pinned artifacts before Gate 2A.
9. **Structure 4 Role-Gated Explainer, Research Radar & Transcript Spool (`ADR-0024` Accepted / `UGT-TRV-033`, `UGT-TRV-019` C5, `UGT-TRV-005` / `REQ-047..048`, CI runs `52770408522`, `52770814757` & `52809585318`):**
   - *Role views & standalone radar:* `docs/enterprise_verification_engineering.html` exposes URL-synced `?view=exec|dev|full` modes while `docs/radar.html` hosts zero-dependency research foundations, target standards, and non-binding tooling watchlist; `verify_repo.py` (`_check_pages_staging_parity()`) ensures every `docs/*.html` and E2E route is staged and manifest-hashed in `pages.yml`.
   - *Spool-then-flush transcript capture:* Live hooks stage secret-scanned `transcriptPath` captures in gitignored `.tryavarta/transcript-spool/` (promoted via `--flush-spool`), proven on both `github-copilot` (`TRN-2026-12-30-002`) and `antigravity-local` (`TRN-2026-12-30-004`) and tested in CI by `tests/test_capture_transcript_spool.py` (`8/8`, incl. missing-`transcriptPath` `in_session_summary` fallback for remote devbox VMs).
