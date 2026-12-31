# ADR-0027: Add a Compiler-Aware Lean Audit and Harness-Conjugacy Radar Crosswalk

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-31
- **Decision Makers:** scorpfromhell, GitHub Copilot
- **Session:** `TRN-2026-12-31-003`
- **Related UGTs:** `UGT-TRV-017`, `UGT-TRV-036`
- **Governed Artifacts:** `README.md`, `docs/radar.html`, `docs/enterprise_verification_engineering.html`, `.github/workflows/verify.yml`, `scripts/audit_lean_formal.py`, `scripts/lean_formal_inspector.lean`, `scripts/verify_repo.py`, `tests/exp_c_lean_differential.py`, `tests/test_lean_audit.py`, `tests/test_pages_e2e.py`, `specs/formal/TryavartaPolicy.lean`, `specs/lld/LLD-verifier-and-observatory.md`, `specs/srs/SRS-tryavarta.md`, `specs/srs/requirements.ears.jsonl`, `specs/tp/TP-tryavarta.md`, `specs/tp/test-cases.jsonl`, `specs/ui/ia.md`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl`, `world-graph/graph.json`, `metrics/agent-runs.jsonl`, `transcripts/index.jsonl`, `transcripts/sessions/TRN-2026-12-31-003.jsonl`

## Context and Problem Statement

The radar lacks a research crosswalk to harness-conjugacy's computability result, and the existing Lean differential check uses a textual `#print axioms` report that permits compiler escape hatches and does not establish source reachability, unused-private-source hygiene, or transitive declaration isolation. The repository needs an offline, public-safe radar entry and a reproducible Lean 4.37.1 audit without treating local proof output as Middle Loop evidence.

## Decision Drivers

* Preserve all existing formal, CI, and documentation checks while failing closed on unverified source and proof assumptions.
* Use Lean 4.37.1 environment APIs for declaration/axiom/dependency inspection, with a comment-aware source scan as defense in depth.
* Keep all enforcement authority and Middle Loop Gate 2A/2B outside the agent-writable snapshot.
* Keep the radar offline-capable, vendor-agnostic, and explicit about research limitations.

## Considered Options

1. **Add an isolated strict Lean auditor, negative fixtures, CI gate, and radar crosswalk — Chosen**
2. **Extend the existing textual differential check only**
3. **Leave proof hygiene and the research crosswalk as reviewer-only concerns**

## Decision Outcome

Chosen option: **"Add an isolated strict Lean auditor, negative fixtures, CI gate, and radar crosswalk"**, because source reachability and declaration dependencies require independent checks beyond the existing proof build and textual axiom report.

### Consequences

* **Good:** CI checks compiler-reported axioms and dependencies, all reachable formal sources, forbidden source constructs, and NL back-translation coverage.
* **Good:** The radar connects harness-completeness results to Tryāvarta's Airlock and Honest Absence while stating the boundary and open assumptions.
* **Neutral / Trade-off:** The auditor is pinned to Lean 4.37.1 APIs and requires a dedicated inspector, fixture suite, and deterministic JSON receipt.
* **Bad / Follow-up:** Local audit output remains claimant evidence; independent CI remains the promotion authority.

## Confirmation

* **Verifying Oracle(s):** `python3 scripts/audit_lean_formal.py --strict`, `python3 tests/test_lean_audit.py`, `python3 tests/test_pages_e2e.py`, `REQ-055` / `TC-055`.
* **CI Evidence:** Merged as `de910890e6e4872856df5dfee9ac83b311eb72b86f782bf2a9babd8f725d295c`; main-branch Verify run [53017001741](https://github.com/scorpfromhell/tryavarta/actions/runs/53017001741) passed the Lean 4.37.1 proofs, strict audit, negative tests, E2E, and complete CI gates. `UGT-TRV-036` VoE is verified against this run.
