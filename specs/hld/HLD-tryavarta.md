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
  subgraph Inner["Inner Loop (Local Authoring)"]
    A["agents.md + Hooks (.agents/, .github/, .githooks/)"] --> B["Shared Verifier (scripts/verify_repo.py)"]
  end
  subgraph Middle["Middle Loop (Independent CI)"]
    B --> C[".github/workflows/verify.yml (--require-jsonschema)"]
    C --> D["Playwright Chromium E2E (tests/test_pages_e2e.py)"]
  end
  subgraph Outer["Outer Loop (Compounding Memory & ROI)"]
    D --> E["UGT + CAPA (ugt/ledger.jsonl)"]
    E --> F["World Graph & Metrics (world-graph/graph.json, metrics/change-events.jsonl)"]
    F --> G["GitHub Pages (Explainer + DuckDB-WASM Observatory)"]
  end
```

## 3. Trust Boundaries & Invariants

1. **Inner → Middle:** Local agents never self-certify. GitHub Actions (`fetch-depth: 0`) re-runs `scripts/verify_repo.py --require-jsonschema`, `tests/test_pages_e2e.py`, and `--strict` spec-vacuity, boundary, Lean 4 (`specs/formal/TryavartaPolicy.lean`), and red-team suites in a clean runner, keeping code-coupled contracts separated from independent behavioral specifications.
2. **Middle → Outer:** `pages.yml` (`workflow_run`) only stages `_site/` after `verify.yml` succeeds.
3. **Honest Absence & Metric Integrity:** Missing evidence sets `honest_absence_flag: true` and `attestation_ref: null`; `status: "promoted"` is blocked until `capa.verification_of_effectiveness.status == "verified"`. Defect KPIs (`DRE %`, `Production Leakage %`, `Repeat-Defect Rate`) count only `internal_defect` and `security_vulnerability` `signal_source` entries, isolating `business_enhancement`, `infra_change`, `external_inspiration`, and `red_team_experiment` work streams.
