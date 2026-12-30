# Test Plan & Verification Matrix (TP) — Tryāvarta

**Standard Alignment:** ISO/IEC/IEEE 29119-3 (Test Documentation)  
**Machine-Readable Cases:** [`test-cases.jsonl`](test-cases.jsonl) · **Requirements:** [`../srs/requirements.ears.jsonl`](../srs/requirements.ears.jsonl)

---

## 1. Test Levels & Environments

| Level | Runner / Environment | Entry Criteria | Exit Criteria |
|---|---|---|---|
| **Inner Loop Pre-Commit & Pre-Push** | Local `.githooks/pre-commit`, `.githooks/pre-push` & `.agents/hooks.json` | Staged files / committed `HEAD` ready | `build_metrics.py --check --strict-exact`, `build_agent_runs.py --check --strict-exact`, `verify_repo.py` exit `0` |
| **Middle Loop Static & Schema** | GitHub Actions `ubuntu-latest` (`verify.yml`, `fetch-depth: 0`) | Push or PR to `main` | `python scripts/verify_repo.py --require-jsonschema` exits `0` |
| **Middle Loop Browser E2E** | Headless Chromium via Playwright (`tests/test_pages_e2e.py`) | Local HTTP server serving repo | Zero `pageerror`, zero SQL/chat `Error:` lines, KPI & ROI elements populated |
| **Formal, Boundary & Red-Team CI Gates** | GitHub Actions `verify.yml` running `tests/exp_*.py --strict` + Lean `v4.37.1` (`specs/formal/TryavartaPolicy.lean`) | Promoted under `ADR-0017`, `UGT-TRV-012/022/023/024`; extended under `ADR-0021` Accepted | Zero findings/escapes (`exp_a` 11/11, `exp_b` 31/31, `exp_c --require-lean` 16/16 theorems incl. 2 axiom-free + gate & KADP `#eval` parity, `exp_d` 17/17) |
| **Mutation, Fuzz, Freshness, Conformance & Concurrency CI Gates** | GitHub Actions `verify.yml` running `tests/exp_e..i --strict` + `conformance/run_conformance.py --strict` | Promoted under `ADR-0018` Accepted, `UGT-TRV-027` (`REQ-026..033`) | `exp_e` 24/24 AST+snippet killed, `exp_f` 4,000 cases / 0 mismatches, `exp_g` + `verify_repo.py` (`13` pinned hashes), `conformance` 6/6 (polyglot, oracle rot, RTM links), `exp_i` 51 states / 0 violations, `exp_d` 17/17 |
| **Clean-Room Regeneration Contract & Drill** | Blocking `tests/exp_j_clean_room_contract.py --strict` in `verify.yml` + manual Shadow-Mode `.github/workflows/clean-room-regen-drill.yml` | Promoted under `ADR-0019` Accepted, `UGT-TRV-028` (`REQ-035`) | `exp_j` 39/39 (35 probes + 4 Python 3.12 CLI exit checks), AST `exp_e` 24/24 across Original + Wave 1 + Wave 3, `exp_b` 31/31, `exp_d` 17/17 |
| **Cognition (`arXiv:2612.15388`) Neurosymbolic Contracts** | Blocking `tests/exp_l_cognition_contracts.py --strict` + Lean 4 `specs/formal/TryavartaPolicy.lean` in `verify.yml` | Promoted under `ADR-0021` Accepted, `UGT-TRV-030` (`REQ-037..041`, CI run `52000138533`) | Snapshot SHA-256 & `(F-, F+)` deltas, `EnumClassifier`/`ModelPopulator`/`FactDescriber` + Node `classifyDashboardIntent` (`6/6`), KADP `P = ∅`/tie/allow-list/cycle checks, BFS unsolvability (`< 100 ms`), 12 new Lean 4 theorems (16 total in `exp_c`), 6-trap × 5-trial Wilson CI (`0` linked leaks), doc parity (`6/6`) |
| **Multi-Agent WIP Handoff & Lease Ledger** | Blocking `tests/exp_m_handoff_contract.py --strict` + `verify_repo.py` step `10b` in `verify.yml` | Promoted under `ADR-0022` Accepted, `UGT-TRV-031` (`REQ-042`, CI run `52469357997`) | Live `handoff/active.jsonl` valid (`HND-001` released `done`), Draft 2020-12 `allOf`/duplicate/secret negatives rejected, `scripts/handoff.py` `list`/`claim`/`release`/`verify` lease exclusivity & expired takeover, cwd-scoped ASCII-safe `scripts/session_context.py` surfacing (`CLAIMABLE NOW`, `CLAIMED`, `BLOCKED`, ignores `done`, safe on missing/malformed file) while preserving `exp_k` 14/14 |
| **Post-Merge Probe, Green Lane, Assessment & SaaS Boundary** | `tests/test_pages_e2e.py` (local + `--base-url`/`--expected-sha`), `tests/exp_c_lean_differential.py --require-lean --strict`, `.github/workflows/post-deploy-probe.yml`, `verify_repo.py` | Promoted under `ADR-0023` Accepted, `UGT-TRV-032` (`REQ-043`–`REQ-046`, CI runs `52750274954` & `52750584980`) | `docs/assessment.html` renders 6 axes + radar SVG + Discussions URL without email gate; Lean 4 green-lane theorems (`21` total, `2` axiom-free) reject commit mismatch, protected path, honest absence/waiver, non-`c4LowRisk`, and tripped guardrail; `post-deploy-probe.yml` matched live `build-manifest.json` SHA `81002ff4...` and drafts `detected_at_gate: "production"` UGT issues on failure; `docs/saas-context-boundary.md` links verified |

## 2. Verification Oracles & Traceability

Every `REQ-001`..`REQ-046` in [`../srs/requirements.ears.jsonl`](../srs/requirements.ears.jsonl) is bound 1:1 to `TC-001`..`TC-046` in [`test-cases.jsonl`](test-cases.jsonl). CI blocks any orphan requirement or untested requirement.
