# ADR-XXXX: [Short Title in the Form "Use X for Y"]

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed | Accepted | Deprecated | Superseded by ADR-XXXX
- **Date:** YYYY-MM-DD
- **Decision Makers:** [roles or handles]
- **Session:** `TRN-YYYY-MM-DD-NNN`
- **Related UGTs:** `UGT-TRV-NNN`
- **Governed Artifacts:** `path/to/artifact`

## Context and Problem Statement

[Describe the context, forces at play, and the explicit architectural question to be decided.]

## Decision Drivers

* [Driver 1, e.g., SHA-256 Git repository compatibility]
* [Driver 2, e.g., Zero-backend static GitHub Pages execution]

## Considered Options

1. **[Option 1 — Chosen]**
2. **[Option 2 — Alternative]**
3. **[Option 3 — Do nothing / status quo]**

## Decision Outcome

Chosen option: **"[Option 1]"**, because [concise rationale showing how it satisfies the Decision Drivers].

### Consequences

* **Good:** [positive outcome]
* **Neutral / Trade-off:** [acceptable cost or constraint]
* **Bad / Follow-up:** [technical debt or UGT/RTM item opened]

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) / [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py) / `REQ-NNN` / `TC-NNN`
* **CI Evidence:** GitHub Actions run URL or commit SHA-256 once merged.
