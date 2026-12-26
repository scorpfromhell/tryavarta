# Low-Level Design (LLD) — Shared Verifier, Ledgers & Observatory

**Standard Alignment:** ISO/IEC/IEEE 1016 (Software Design Descriptions)  
**Contracts:** [`../../schemas/`](../../schemas/)

---

## 1. Module Decomposition

| Module | Responsibility | Inputs | Outputs / Exit Codes |
|---|---|---|---|
| [`scripts/verify_repo.py`](../../scripts/verify_repo.py) | Shared Gate 2A/2B kernel across hooks and CI (incl. transcript `capture_mode`/`verbatim` parity, pre-`HEAD` World Graph fallback, and single-step SemVer bump) | Schemas, JSONL ledgers, specs, HTML, hooks | `0` pass, non-zero fail-closed |
| [`scripts/build_world_graph.py`](../../scripts/build_world_graph.py) | Deterministic World Graph synthesizer & drift detector (`--no-merges`, `pre_head_history_rev()`, ignores `bin/`/`obj/`) | `rtm.jsonl`, `adrs/index.jsonl`, `ugt/ledger.jsonl`, `transcripts/index.jsonl`, `specs/` | `world-graph/graph.json` |
| [`scripts/build_metrics.py`](../../scripts/build_metrics.py) | Deterministic git-history surface & PA exposure extractor | `git log --reverse`, `ugt/ledger.jsonl` | `metrics/change-events.jsonl` |
| [`scripts/capture_transcript.py`](../../scripts/capture_transcript.py) | Stop-hook transcript capture & secret scanner (honest `in_session_summary` vs `in_session_verbatim`) | Host/in-session messages | `transcripts/sessions/*.jsonl`, `transcripts/index.jsonl` |
| [`tests/test_pages_e2e.py`](../../tests/test_pages_e2e.py) | Headless Chromium E2E oracle for static Pages UI | Local HTTP server + `docs/*.html` | `0` pass, assertion failure on errors |
| [`specs/formal/TryavartaPolicy.lean`](../../specs/formal/TryavartaPolicy.lean) | Independent Lean 4 specification for UGT/CAPA, DRE isolation & PAC-2026 arbitrary-sequence invariants (`ADR-0017`) | Core Lean 4 theorem prover (`v4.37.1` in CI) | Kernel-checked proof exit `0` |
| [`tests/exp_a_spec_vacuity.py`](../../tests/exp_a_spec_vacuity.py) .. `exp_d_*` | CI-enforced regression & red-team suites (`--strict` in `verify.yml`: Spec-Vacuity `11/11`, Boundary Exhaustion `31/31`, Lean Differential, Contract-Gaming `11/11`) | Repo specs, parsers, hooks, Lean `#eval` | Exit `0` when all guards hold |
| [`tests/exp_e_mutation_testing.py`](../../tests/exp_e_mutation_testing.py) .. `exp_i_*` & [`conformance/run_conformance.py`](../../conformance/run_conformance.py) | CI-enforced clean-room suites (`ADR-0018` Accepted, `UGT-TRV-027`, run `51897700782`): mutation testing (`exp_e` 24/24), live JS/Python/Lean differential fuzzing (`exp_f` 4,000 cases), 7-level claim ladder & PA hash freshness (`exp_g` + `verify_repo.py`), portable conformance kit (`4/4`), and bounded concurrency model (`exp_i` 51 states / 0 violations) | Repo scripts, `dashboard.html`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl` | `--strict` blocking in `verify.yml` |
| [`experiments/pdd-kit-csharp-pilot/`](../../experiments/pdd-kit-csharp-pilot/README.md) | Non-blocking C# `pulse-csharp` (`palcs` + F\*) Shadow-Mode pilot with `[assembly: TranslateAnnotatedOnly]` & `.github/pdd-kit/trust-gate.mjs` (`UGT-TRV-025`) | `pdd-kit 0.0.18 --minimal` + `.github/workflows/pdd-kit-shadow.yml` | Report-only; outside `main` ruleset `30502224` |
| [`docs/dashboard.html`](../../docs/dashboard.html) | Static DuckDB-WASM Observatory + AG-UI/A2UI/WebMCP drawer | `./ugt/ledger.jsonl`, `./metrics/change-events.jsonl`, `./world-graph/*`, `./adrs/*`, `./transcripts/*` | Interactive charts, SQL tables, A2UI cards |

## 2. Deterministic Counterfactual & ROI Computation

1. `scripts/build_metrics.py` walks `git log --reverse --no-merges` and tags each commit with touched surfaces (`docs_ui`, `ci_workflows`, `schemas`, `verifier_and_tests`, `ledgers_and_graph`, `agent_hooks_and_rules`, `specs`, `repo_docs`), `ugts_resolved`, and cumulative `active_pa_count`.
2. **Defect Metric Filtering (`signal_source`):** Only UGT records with `signal_source` equal to `"internal_defect"` (default when omitted) or `"security_vulnerability"` enter **DRE %**, **Production Leakage %**, **Repeat-Defect Rate**, and **Counterfactual Escapes Avoided**. Proactive `"business_enhancement"`, `"infra_change"`, `"external_inspiration"`, and `"red_team_experiment"` records remain visible in the UGT ledger, World Graph, and CAPA views without inflating defect metrics.
3. For each promoted defect/vulnerability UGT with a `resolved_at_commit` and `affected_surfaces`:
   - `changes_since_pa` = count of subsequent commits in `metrics/change-events.jsonl` touching any surface in `affected_surfaces`.
   - `baseline_escape_rate` = empirical pre-PA escape rate on that surface (explicitly displayed as `pre_pa_escapes / pre_pa_commits`).
   - `est_escapes_avoided = baseline_escape_rate * changes_since_pa`.
   - `est_rework_minutes_saved = est_escapes_avoided * (prod_fix_minutes - local_catch_minutes)`.
4. All formulas, numerators, denominators, and benchmark assumptions (`45m` production hotfix vs. `5m` local catch) are rendered transparently in the Observatory ROI panel.
