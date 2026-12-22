# Low-Level Design (LLD) — Shared Verifier, Ledgers & Observatory

**Standard Alignment:** ISO/IEC/IEEE 1016 (Software Design Descriptions)  
**Contracts:** [`../../schemas/`](../../schemas/)

---

## 1. Module Decomposition

| Module | Responsibility | Inputs | Outputs / Exit Codes |
|---|---|---|---|
| [`scripts/verify_repo.py`](../../scripts/verify_repo.py) | Shared Gate 2A/2B kernel across hooks and CI | Schemas, JSONL ledgers, specs, HTML, hooks | `0` pass, non-zero fail-closed |
| [`scripts/build_world_graph.py`](../../scripts/build_world_graph.py) | Deterministic World Graph synthesizer & drift detector | `rtm.jsonl`, `adrs/index.jsonl`, `ugt/ledger.jsonl`, `transcripts/index.jsonl`, `specs/` | `world-graph/graph.json` |
| [`scripts/build_metrics.py`](../../scripts/build_metrics.py) | Deterministic git-history surface & PA exposure extractor | `git log --reverse`, `ugt/ledger.jsonl` | `metrics/change-events.jsonl` |
| [`scripts/capture_transcript.py`](../../scripts/capture_transcript.py) | Stop-hook transcript capture & secret scanner | Host/in-session messages | `transcripts/sessions/*.jsonl`, `transcripts/index.jsonl` |
| [`tests/test_pages_e2e.py`](../../tests/test_pages_e2e.py) | Headless Chromium E2E oracle for static Pages UI | Local HTTP server + `docs/*.html` | `0` pass, assertion failure on errors |
| [`docs/dashboard.html`](../../docs/dashboard.html) | Static DuckDB-WASM Observatory + AG-UI/A2UI/WebMCP drawer | `./ugt/ledger.jsonl`, `./metrics/change-events.jsonl`, `./world-graph/*`, `./adrs/*`, `./transcripts/*` | Interactive charts, SQL tables, A2UI cards |

## 2. Deterministic Counterfactual & ROI Computation

1. `scripts/build_metrics.py` walks `git log --reverse` and tags each commit with touched surfaces (`docs_ui`, `ci_workflows`, `schemas`, `verifier_and_tests`, `ledgers_and_graph`, `agent_hooks_and_rules`, `specs`, `repo_docs`), `ugts_resolved`, and cumulative `active_pa_count`.
2. For each promoted UGT with a `resolved_at_commit` and `affected_surfaces`:
   - `changes_since_pa` = count of subsequent commits in `metrics/change-events.jsonl` touching any surface in `affected_surfaces`.
   - `baseline_escape_rate` = empirical pre-PA escape rate on that surface (explicitly displayed as `pre_pa_escapes / pre_pa_commits`).
   - `est_escapes_avoided = baseline_escape_rate * changes_since_pa`.
   - `est_rework_minutes_saved = est_escapes_avoided * (prod_fix_minutes - local_catch_minutes)`.
3. All formulas, numerators, denominators, and benchmark assumptions (`45m` production hotfix vs. `5m` local catch) are rendered transparently in the Observatory ROI panel.
