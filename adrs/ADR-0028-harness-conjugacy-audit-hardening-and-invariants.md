# ADR-0028: Harness-Conjugacy AST Audit Hardening, BFS Honest Absence, Toolchain Pinning, and Formal Invariants

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Proposed
- **Date:** 2026-12-31
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-31-004`
- **Related UGTs:** `UGT-TRV-036`, `UGT-TRV-038`, `UGT-TRV-039`, `UGT-TRV-040`
- **Governed Artifacts:** `lean-toolchain`, `.github/workflows/verify.yml`, `README.md`, `docs/radar.html`, `scripts/audit_lean_formal.py`, `scripts/lean_formal_inspector.lean`, `scripts/cognition_contracts.py`, `specs/formal/TryavartaPolicy.lean`, `specs/formal/isolation-rules.json`, `specs/lld/LLD-verifier-and-observatory.md`, `specs/srs/SRS-tryavarta.md`, `specs/srs/requirements.ears.jsonl`, `specs/tp/TP-tryavarta.md`, `specs/tp/test-cases.jsonl`, `tests/exp_c_lean_differential.py`, `tests/exp_p_harness_conjugacy.py`, `tests/test_lean_audit.py`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl`, `world-graph/graph.json`, `metrics/agent-runs.jsonl`, `transcripts/index.jsonl`, `transcripts/sessions/TRN-2026-12-31-004.jsonl`

## Context and Problem Statement

Post-merge comparison of PRs #47–#49 against `LispMachineLab/harness-conjugacy` (`scripts/Audit.lean`, `scripts/audit.py`, `State.lean`, `Product.lean`, `Flattening.lean`, `Demo.lean`, `RECOVERY.md`, `WIDTH.md`, and `ConjugacyCheck.lean`) identified three defect gaps and a set of formalization opportunities:

1. **`UGT-TRV-036` (Cycle 2 — `internal_defect`):** `scripts/audit_lean_formal.py` used a file-global `NL Back-Translation` prefix check (passing any theorem appended after line 110), regex-only declaration matching (missing `example`/`instance`/`class`/`inductive`/`run_cmd`), silently skipped non-local imports, omitted `-DwarningAsError=true`, passed no `--isolation-rules` in `verify.yml`, and left `exp_c` checking 25 of 34 theorems.
2. **`UGT-TRV-038` (`internal_defect`):** `scripts/cognition_contracts.py` `plan_from_snapshot` returned `PlanResult(solvable=False, ...)` when `max_states` truncated a non-empty queue, conflating bounded cutoff with exhaustive unsolvability (`Demo.lean` bounded execution ≠ divergence).
3. **`UGT-TRV-039` (`internal_defect`):** `.github/workflows/verify.yml` extracted `lean-4.37.1-linux.tar.zst` without SHA-256 verification and duplicated hardcoded version strings with no root `lean-toolchain`.
4. **`UGT-TRV-040` (`external_inspiration`):** `docs/radar.html` described `State.lean`, `Product.lean`, `Flattening.lean`, `ConjugacyCheck.lean`, `RECOVERY.md`, and `WIDTH.md` in prose without corresponding executable theorems, swap controls, recovery drills, or handoff slot checks.

## Decision Drivers

* Keep `specs/formal/TryavartaPolicy.lean` standalone-runnable while tightening compiler-verified AST, import, warning, isolation, and `#print axioms` parity controls.
* Distinguish bounded search truncation (`unknown_budget_exhausted`, `honest_absence_flag=True`) from exhaustive unsolvability (`unsolvable_exhausted`).
* Pin Lean toolchain version in a single root `lean-toolchain` and verify tarball SHA-256 before extraction.
* Avoid mutating pinned `evidence_hashes` on unrelated promoted UGTs (`UGT-TRV-027..035`) by placing new checks in `tests/exp_p_harness_conjugacy.py`.

## Considered Options

1. **Harden the AST inspector/auditor, fix BFS truncation, pin Lean + SHA-256, and add groups 15–17 + `exp_p` — Chosen**
2. **Keep regex scanning and prose-only radar crosswalk**
3. **Modify existing `exp_l`/`exp_f` pinned scripts and reopen unrelated promoted UGTs**

## Decision Outcome

Chosen option: **"Harden the AST inspector/auditor, fix BFS truncation, pin Lean + SHA-256, and add groups 15–17 + `exp_p`"**.

### Consequences

* **Good:** Lean 4.37.1 AST checks (`Parser.testParseModule`) and exhaustive `env.header.moduleData` inspection eliminate regex blind spots; `verify.yml` enforces `-DwarningAsError=true`, SHA-256 tarball verification, `specs/formal/isolation-rules.json`, and exact `#print axioms` parity across all `39` public theorems (`6` axiom-free) and `17/17` NL back-translation groups.
* **Good:** `plan_from_snapshot` preserves Honest Absence under search budget exhaustion, and `exp_p_harness_conjugacy.py` executes the Airlock/Product/Flattening checks, minimal handoff slot audit, reopened CAPA behavioral-distinctness check, and clean detached-HEAD recovery drill.
* **Neutral / Trade-off:** `exp_p` requires a git repository with clean `HEAD` for its detached worktree recovery check; external platform state (e.g., GitHub required-check `action_required` rollups in `UGT-TRV-037`) remains outside repo-only recovery.
* **Bad / Follow-up:** Promote `ADR-0028`, `UGT-TRV-036/038/039/040`, and `REQ-056..058` only after independent main-branch CI passes.

## Confirmation

* **Verifying Oracle(s):** `python3 scripts/audit_lean_formal.py --strict --isolation-rules specs/formal/isolation-rules.json --require-print-axioms-parity`, `python3 tests/test_lean_audit.py` (`12/12`), `python3 tests/exp_p_harness_conjugacy.py --strict` (`6/6`), `REQ-056`–`REQ-058` / `TC-056`–`TC-058`.
* **CI Evidence:** Pending main-branch Verify run after PR merge (`honest_absence_flag: true`).
