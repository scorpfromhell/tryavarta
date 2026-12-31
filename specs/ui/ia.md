# Information Architecture (`ia.md`) — Tryāvarta Static Web Surfaces

**Scope:** [`docs/enterprise_verification_engineering.html`](../../docs/enterprise_verification_engineering.html) (RFD Explainer), [`docs/radar.html`](../../docs/radar.html) (Research & Tooling Radar), [`docs/intent_first_development.html`](../../docs/intent_first_development.html) (Intent-First Development RFD), [`docs/assessment.html`](../../docs/assessment.html) (Verification Readiness Self-Assessment), [`docs/saas-context-boundary.md`](../../docs/saas-context-boundary.md) (External SaaS Boundary), and [`docs/dashboard.html`](../../docs/dashboard.html) (Observatory & Generative UI).

## 1a. RFD Role-Gated Reading Modes

The explainer remains the primary URL and exposes three directly shareable modes:

| Mode | Query | Primary audience | Visible depth |
|---|---|---|---|
| Executive Brief | `?view=exec` | CIO, CISO, VP Engineering, risk leadership | Plain-language summary, shared architecture visuals, and executive-filtered open questions |
| Developer Start | `?view=dev` | Software engineers and technical leads | Bad-PR walkthrough, adoption ladder, quickstart, and additive-test guidance |
| Full Reference Spec | `?view=full` | Architects, AppSec, platform engineering, audit | Complete technical reference and appendices, with dense subsections collapsed in native disclosures |

The selector synchronizes the URL and accessible selected-tab state. Missing or invalid query values fall back to a valid locally saved mode and then `dev`. Hidden sections and their navigation links use the same `data-views` mapping. The independent [`docs/radar.html`](../../docs/radar.html) page is linked from every mode and from the RFD summary and README. Its Research filter includes the `LispMachineLab/harness-conjugacy` computability result and four scoped Tryāvarta crosswalks, with explicit non-goals and the deliberately non-complete Middle Loop boundary.

---

## 1. Site Map & Cross-Surface Navigation

```mermaid
flowchart LR
  Explainer["/index.html (RFD Explainer)"] <-->|"Observatory & AI / Back to RFD"| Observatory["/dashboard.html (Observatory)"]
  Explainer <-->|"Research & Tooling Radar"| Radar["/radar.html"]
  Explainer <-->|"Intent-First Dev RFD"| Hybrid["/intent_first_development.html"]
  Explainer <-->|"Readiness Score"| Assessment["/assessment.html (Self-Assessment)"]
  Explainer -->|"SaaS Boundary"| SaaSBoundary["/saas-context-boundary.md"]
  Assessment -->|"Pre-filled Score"| Discussions["GitHub Discussions"]
  Hybrid -->|"Upstream Skill"| SDD["scorpfromhell/SDD"]
  Explainer -->|"3-Min Summary"| Summary["/rfd-summary.md"]
  Explainer -->|"Critique RFD / OQ Links"| Discussions
  Observatory -->|"Critique RFD"| Discussions
  Observatory --> TabROI["Tab 1: UGT, CAPA & ROI"]
  Observatory --> TabWG["Tab 2: World Graph"]
  Observatory --> TabADR["Tab 3: ADRs & Specs"]
  Observatory --> TabRTM["Tab 4: RTM"]
  Observatory --> TabTRN["Tab 5: Transcripts"]
  Observatory --> TabSQL["Tab 6: DuckDB SQL Console"]
  Observatory --> Drawer["Slide-Over: Generative UI (AG-UI / A2UI / WebMCP)"]
```

## 2. Observatory Progressive Disclosure Hierarchy

1. **Level 1 — Executive ROI & Health Strip (Always Visible):**
   - Observed Gate Health: `UGT Gaps`, `Promoted`, `CAPA Verified`, `DRE %` (strictly counting `internal_defect` and `security_vulnerability` `signal_source` entries, excluding `business_enhancement`, `infra_change`, `external_inspiration`, and `red_team_experiment`), `Production Leakage %`.
   - Verification & CAPA Benefit: `Est. Escapes Avoided` (with exposed-commits denominator), `Est. Rework Hours Saved`, `Repeat-Defect Rate`.
2. **Level 2 — Visual Analytical Views (Active Tab):**
   - **UGT, CAPA & ROI Tab (Default):**
     - *Counterfactual & Left-Shift Charts:* (1) Cumulative Commits & PA Milestones vs. Observed/Counterfactual Escapes; (2) Gate Catch Shift (`local` vs `ci` vs `production`); (3) UGTs by Category.
     - *PA Effectiveness & Counterfactual Table:* Per-UGT `preventive_check_id`, `changes_since_pa`, `baseline_rate`, `est_escapes_avoided`, `est_minutes_saved`, `VoE status`.
     - *Full UGT & CAPA Ledger Table:* Searchable and filterable by category, status, CAPA VoE gate, and `signal_source` (`#ugt-signal-filter`), with archived `capa_history` cycle count/details in the inspector, plus verified `#chat-input` NL routing (`UGT-TRV-012`, `UGT-TRV-022`).
   - **World Graph Tab:** Interactive Cytoscape network + node/edge counts.
   - **ADRs & Specs Tab:** Indexed ADRs + formal `specs/` (`SRS`, `HLD`, `LLD`, `TP`, `UI`) traceability.
   - **RTM Tab:** `REQ-001`..`REQ-061` with linked ADRs, UGTs, verifying checks, and optional `regen_tier` (`clean_room_ready`) badge.
   - **Transcripts Tab:** Verbatim session index and turn counts.
   - **DuckDB SQL Console Tab:** Preloaded queries (including DRE & counterfactual SQL) + freeform read-only SQL over `ugt_ledger`, `change_events`, `adrs_index`, `rtm_entries`, `transcripts_index`.
3. **Level 3 — Conversational & Tool-Driven Drill-Down (Generative UI Drawer):**
   - **AG-UI Stream:** User prompt + assistant A2UI response cards.
   - **WebMCP Tools:** `query_sql`, `get_summary_and_capa`, `get_roi_metrics`, `list_ugts`, `inspect_entity`.
   - **Optional Browser LLM:** WebLLM / Chrome Built-in AI (`window.ai`) with deterministic offline `js-fallback` planner.
