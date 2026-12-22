# ADR-0011: BABOK v3 RLM, RFD Intake Templates, Agent Effort Telemetry & Kellogg Logic Model

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session:** `TRN-2026-12-22-001`
- **Related UGTs:** `UGT-TRV-005`
- **Governed Artifacts:** `schemas/rtm-entry.schema.json`, `world-graph/rtm.jsonl`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/config.yml`, `.github/ISSUE_TEMPLATE/rfd-feedback.yml`, `.github/ISSUE_TEMPLATE/spec-change-proposal.yml`, `.github/ISSUE_TEMPLATE/ugt-gap-report.yml`, `schemas/agent-run.schema.json`, `scripts/build_agent_runs.py`, `metrics/agent-runs.jsonl`, `docs/dashboard.html`, `specs/srs/requirements.ears.jsonl`, `specs/tp/test-cases.jsonl`, `scripts/verify_repo.py`, `tests/test_pages_e2e.py`

## Context

1. Using BABOK v3 requires explicit Requirements Lifecycle Management (prioritization, release targeting, change impact, approval, and lifecycle state) rather than static status snapshots.
2. External RFD reviewers need structured GitHub Discussions/Issues/PR intake paths that feed back into `REQ-*`, `UGT-*`, `ADR-*`, and `world-graph/graph.json`.
3. Leadership needs visibility into coding-agent effort vs. modeled manual effort, plus a Kellogg Logic Model (`Inputs -> Activities -> Outputs -> Outcomes -> Impact`) in `docs/dashboard.html`.

## Decision

1. Extend `schemas/rtm-entry.schema.json` and `world-graph/rtm.jsonl` with BABOK v3 RLM fields (`lifecycle_state`, `priority`, `release_target`, `version`, `approved_by`, `change_impact`).
2. Add `CONTRIBUTING.md` and `.github/ISSUE_TEMPLATE/*.yml` for structured RFD feedback, spec proposals, and UGT gap reports.
3. Add `schemas/agent-run.schema.json`, `scripts/build_agent_runs.py`, and `metrics/agent-runs.jsonl` aligned with OTel GenAI Semantic Conventions (`gen_ai_system`, `gen_ai_request_model`, `gen_ai_usage_*_tokens`), enforcing `honest_absence_flag: true` when remote sandboxes do not expose token counts (`UGT-TRV-005`), while deferring full OTel Collector infrastructure until live pilot apps are connected in Stage 3.
4. Add the Kellogg Logic Model and interactive Agent-vs-Manual Counterfactual panel to `docs/dashboard.html`.
