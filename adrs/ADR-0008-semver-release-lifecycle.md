# ADR-0008: Semantic Versioning & Stage-Gated Release Lifecycle

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `[]`
- **Related Commit(s):** `17c1d8be4afbebca5fd059a90509a1ccdd2121b6c40c0a353601259a938b3169`

## Context

The repository now contains a verified RFD technical explainer, normative Draft 2020-12 schemas, sample UGT records, a live dogfooding UGT ledger with CAPA workflow, ADRs, verbatim session transcripts, and a connected App World Graph. Contributors and adopters need a clear signal separating early RFD exploration from RFC specifications and a formalized framework.

## Decision

Adopt a stage-gated Semantic Versioning (SemVer) release lifecycle documented in [`README.md`](../README.md) and [`agents.md`](../agents.md):

| Stage | SemVer Range | Scope |
| :--- | :--- | :--- |
| **RFD** *(current)* | `0.0.x` (starting at `v0.0.1`) | Open practitioner discussion, evolving explainer, initial schemas, dogfooding hooks & CAPA |
| **RFC** | `0.1.0` (`0.x.y`) | Normative Markdown RFC specs (`MUST`/`SHOULD` invariants), versioned schemas, CI templates |
| **Formalized** | `1.0.0`+ | Stable framework, policy packs, conformance fixtures, signed release provenance |

Each tagged GitHub Release attaches the key RFD/RFC artifacts plus a `SHA256SUMS` file so integrity can be verified deterministically.

## Consequences

- `v0.0.1` clearly communicates pre-RFC RFD maturity while establishing a reproducible release baseline.
- Future transitions (`0.0.x` → `0.1.0` → `1.0.0`) map directly to specification stability rather than ad-hoc numbering.
