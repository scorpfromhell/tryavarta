# ADR-0026: Add Pre-Build Assumption Catch-Point Telemetry, Stop-the-Line Boundaries, and Dim Factory Framing

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-31
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-31-002`
- **Related UGTs:** `UGT-TRV-035`
- **Governed Artifacts:** `schemas/ugt-record.schema.json`, `tests/exp_o_earliest_catch_point.py`, `.github/workflows/verify.yml`, `.github/ISSUE_TEMPLATE/ugt-gap-report.yml`, `agents.md`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `docs/intent_first_development.html`, `docs/enterprise_verification_engineering.html`, `docs/radar.html`, `tests/test_pages_e2e.py`, `specs/srs/requirements.ears.jsonl`, `specs/srs/SRS-tryavarta.md`, `specs/tp/test-cases.jsonl`, `specs/tp/TP-tryavarta.md`, `specs/ui/ia.md`, `world-graph/rtm.jsonl`, `README.md`

## Context and Problem Statement

Manish Kapur's The New Stack essay (*"Why the most successful software factories in 2027 will be dim"*, Dec 30, 2026; referencing Sonar CEO Tariq Shaukat's "dim" factory framing and Demirer, Musolff, & Yang, NBER Working Paper 35275: +240% commits vs. +30% releases) highlights a core agentic failure mode: an agent can make a wrong assumption, implement it, and write tests confirming its own assumption so *"the code and the tests agree. Both can be wrong."* Its guiding diagnostic question — *"Where in the development process could we have caught that assumption before the agent built on it?"* — bridges Intent-First Development (preventive) and Tryāvarta's verification and CAPA loops (diagnostic and retrospective).

Tryāvarta already captures `capa.rca.escaped_gate` (free text), `capa.rca.error_layer` (`ADR-0021`), and `capa.rca.policy_finding` (`ADR-0025`), but lacked:
1. A structured, queryable `capa.rca.earliest_catch_point` enum isolating *how far left* a flawed assumption could have been caught deterministically (orthogonal to existing pinned enums).
2. Explicit documentation of the **"dim" vs. "dark" factory** framing, **mutable tests vs. protected acceptance criteria**, and the 3-column **"Decide what stops the line"** boundary across the RFD, agent implementation guide, HTML explainers, radar, issue template, and `agents.md`.

## Decision Drivers

* Keep existing pinned `capa.rca.error_layer` (`exp_l`) and `capa.rca.policy_finding` (`exp_n`) enums completely unchanged.
* Keep `earliest_catch_point` optional and backward-compatible across both `capa.rca` and `capa_history[].rca` so historical UGT records remain valid without fabricated backfills.
* Follow Rule 13 (*Rule-Base Fix Over Prompt Patch*): pair prose guidance with deterministic Draft 2020-12 schema constraints, contract tests (`tests/exp_o_earliest_catch_point.py`), and Playwright E2E checks.
* Keep external industry commentary strictly behind the Airlock as non-binding context, never as a promotion oracle.

## Considered Options

1. **Add optional `capa.rca.earliest_catch_point` enum + contract test + concise RFD/HTML/radar/guide/template alignment — Chosen**
2. **Prose-only addition in `agents.md` and `docs/rfd-summary.md` (no structured schema field)**
3. **Replace free-text `capa.rca.escaped_gate` with an enum (breaking existing records and losing gate nuance)**

## Decision Outcome

Chosen option: **"Add optional `capa.rca.earliest_catch_point` enum + contract test + concise RFD/HTML/radar/guide/template alignment"**, because it preserves backward compatibility and pinned `exp_l`/`exp_n` invariants while giving both humans and the Observatory a clean left-shift axis (`elicitation` through `production`) alongside explicit stop-the-line governance.

### Consequences

* **Good:** CAPA triage can record both *where a gap escaped* (`escaped_gate`) and *the earliest stage where the assumption was catchable* (`earliest_catch_point`), directly operationalizing the dim-factory question across Intent-First and Middle/Outer Loops.
* **Good:** Agents and adopters gain an explicit 3-column boundary distinguishing what an agent can fix alone, what it cannot edit (acceptance criteria, public API contracts, security policies), and when to stop and escalate.
* **Neutral / Trade-off:** Adds one lightweight contract test (`tests/exp_o_earliest_catch_point.py`) to `verify.yml` and keeps `UGT-TRV-035` in `shadow_trial` (`honest_absence_flag: true`) until isolated CI runs on `main`.
* **Bad / Follow-up:** Historical UGT records do not backfill `earliest_catch_point` automatically; an optional Observatory chart grouping `earliest_catch_point` is deferred until sufficient records populate it.

## Confirmation

* **Verifying Oracle(s):** [`tests/exp_o_earliest_catch_point.py`](../tests/exp_o_earliest_catch_point.py) (`REQ-053` / `TC-053`), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py) + [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`REQ-054` / `TC-054`).
* **CI Evidence:** Pending PR creation and GitHub Actions verification on `main` (`UGT-TRV-035` remains `shadow_trial` with `honest_absence_flag: true` until verified).
