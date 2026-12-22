# ADR-0001: Three-Loop Neurosymbolic Public RFD & Concentric/Adjacent Topologies

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-002`
- **Related Commit(s):** `3170d31bfbd45fefed4417a413d073bdae9b777ad7bf7141f24dfd7d47087743`

## Context

Earlier drafts of the Tryāvarta technical explainer blended strong visual topologies (concentric loops pinned at a shared UGT tangent and explicit adversarial separation of duties) with vendor-specific labels (`ADO`, `EnterpriseVerifyGate@1`, `promptfoo/DeepEval`), while the public RFD draft shifted Model 1 to a flat hub-and-spoke layout without flow animations.

## Decision

Publish [`docs/enterprise_verification_engineering.html`](../docs/enterprise_verification_engineering.html) as a vendor-agnostic interactive RFD explainer combining:

1. **Model 1 (`Concentric Loops (Shared UGT)`):** Concentric ellipses showing cadence nesting (Inner: Seconds/Minutes, Middle: PR/Hours, Outer: Weeks/Portfolio) pinned at a single common tangent on the Shared Enterprise UGT, preserving interactive `svg-clickable` / `data-node` inspection.
2. **Model 2 (`Adjacent Loops (Separation of Duties)`):** Left-to-right adversarial separation across the Neurosymbolic Airlock between untrusted claimant work (Inner Loop) and independent verification (Middle Loop), fed back via the Outer Loop.
3. **Pure CSS Animations:** `@keyframes flowDash`, `flowDashReverse`, and `ugtPulse` applied cleanly to both models.

## Consequences

- The public RFD communicates both the Sanskrit *Tryāvartaḥ* three-cycle nesting intuition and the hard Airlock trust boundary without coupling the architecture to any single vendor or CI platform.
- Automated SVG tag balance, `data-node` → `NODES` lookup, and `data-copy-target` checks in [`scripts/verify_repo.py`](../scripts/verify_repo.py) prevent visual/interactive regressions like `UGT-TRV-002`.
