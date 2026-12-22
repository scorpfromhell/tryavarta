# ADR-0010: Formal Specs (`SRS`, `HLD`, `LLD`, `TP`), UI `design.md` / `ia.md`, and CAPA Counterfactual ROI Metrics

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session:** `TRN-2026-12-22-001`
- **Related UGTs:** `UGT-TRV-012`, `UGT-TRV-013`
- **Governed Artifacts:** `specs/srs/SRS-tryavarta.md`, `specs/srs/requirements.ears.jsonl`, `specs/hld/HLD-tryavarta.md`, `specs/lld/LLD-verifier-and-observatory.md`, `specs/tp/TP-tryavarta.md`, `specs/tp/test-cases.jsonl`, `specs/ui/design.md`, `specs/ui/ia.md`, `schemas/change-event.schema.json`, `scripts/build_metrics.py`, `metrics/change-events.jsonl`, `docs/dashboard.html`, `agents.md`, `scripts/verify_repo.py`

## Context

1. After resolving `UGT-TRV-012` and `UGT-TRV-013` with headless Chromium E2E testing, the repository needed deterministic metrics proving the compounding benefit of verification gates and CAPA Preventive Actions (DRE, Defect Leakage, Repeat-Defect Rate, and Counterfactual Escapes Avoided across subsequent commits).
2. As the RFD matures toward RFC (`0.1.0`), formal requirements, architecture, design, test plans, and UI design/information architecture specifications are required under recognized standards (EARS, INCOSE GtWR, BABOK v3, ISO/IEC/IEEE 29148/42010/1016/29119-3, and Google Material Design 3 principles).

## Decision

1. **Deterministic ROI & Counterfactual Ledger:**
   - Extend `schemas/ugt-record.schema.json` with optional `metrics` (`resolved_at_commit`, `affected_surfaces`, `preventive_check_id`, `prod_fix_minutes`, `local_catch_minutes`).
   - Add `scripts/build_metrics.py` and `metrics/change-events.jsonl` (validated by `schemas/change-event.schema.json`) to extract per-commit surface exposure from `git log`.
   - Surface DRE, Production Leakage, Repeat-Defect Rate, Gate Catch Shift, and Counterfactual Escapes Avoided (with visible numerators, denominators, and formula labels) in `docs/dashboard.html`.
2. **Formal Specs & UI Design/IA:**
   - Add `specs/srs/`, `specs/hld/`, `specs/lld/`, `specs/tp/`, and `specs/ui/` (`design.md`, `ia.md`).
   - Enforce EARS pattern compliance, INCOSE GtWR ambiguity linting, and 1:1 `SRS REQ-*` ↔ `RTM REQ-*` ↔ `TP TC-*` traceability in `scripts/verify_repo.py`.

## Consequences

- Every future capability or UI change must update `specs/` + `world-graph/rtm.jsonl` and pass EARS/GtWR + Playwright E2E checks before merge.
- Counterfactual ROI metrics remain clearly labeled as modeled estimates backed by exact commit denominators.
