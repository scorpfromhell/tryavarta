# Test Plan & Verification Matrix (TP) — Tryāvarta

**Standard Alignment:** ISO/IEC/IEEE 29119-3 (Test Documentation)  
**Machine-Readable Cases:** [`test-cases.jsonl`](test-cases.jsonl) · **Requirements:** [`../srs/requirements.ears.jsonl`](../srs/requirements.ears.jsonl)

---

## 1. Test Levels & Environments

| Level | Runner / Environment | Entry Criteria | Exit Criteria |
|---|---|---|---|
| **Inner Loop Pre-Commit** | Local `.githooks/pre-commit` & `.agents/hooks.json` | Staged files ready | `verify_repo.py`, `build_world_graph.py --check`, `build_metrics.py --check` exit `0` |
| **Middle Loop Static & Schema** | GitHub Actions `ubuntu-latest` (`verify.yml`, `fetch-depth: 0`) | Push or PR to `main` | `python scripts/verify_repo.py --require-jsonschema` exits `0` |
| **Middle Loop Browser E2E** | Headless Chromium via Playwright (`tests/test_pages_e2e.py`) | Local HTTP server serving repo | Zero `pageerror`, zero SQL/chat `Error:` lines, KPI & ROI elements populated |

## 2. Verification Oracles & Traceability

Every `REQ-001`..`REQ-020` in [`../srs/requirements.ears.jsonl`](../srs/requirements.ears.jsonl) is bound 1:1 to `TC-001`..`TC-020` in [`test-cases.jsonl`](test-cases.jsonl). CI blocks any orphan requirement or untested requirement.
