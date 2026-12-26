# Experiment Plan: Clean-Room Module Regeneration (Hybrid MDSD + Intent-First + UGT/CAPA)

> **Status:** Executed & Graduated (Pass 2 — `ADR-0019` Accepted, `UGT-TRV-028` promoted, `claim_level: "tested"`, Pass 1 CI run [`51963364116`](https://github.com/scorpfromhell/tryavarta/actions/runs/51963364116))  
> **Target Repository:** `scorpfromhell/tryavarta`  
> **Related Upstream Skill:** [`scorpfromhell/SDD`](https://github.com/scorpfromhell/SDD) (*"Code is Ephemeral; The Spec is Durable"*)  
> **Related Governance:** [`agents.md`](../agents.md), [`adrs/ADR-0014-intent-first-and-spec-sync-gate.md`](../adrs/ADR-0014-intent-first-and-spec-sync-gate.md), [`adrs/ADR-0017-spec-completeness-boundary-exhaustion-and-lean-invariants.md`](../adrs/ADR-0017-spec-completeness-boundary-exhaustion-and-lean-invariants.md), [`adrs/ADR-0018-wirelab-claim-ladder-mutation-fuzz-conformance-and-disclosure.md`](../adrs/ADR-0018-wirelab-claim-ladder-mutation-fuzz-conformance-and-disclosure.md)

---

## 1. Purpose & Falsifiable Hypothesis

Modern AI coding agents make rewriting code cheap, which raises a practical alternative to pure Model-Driven Software Development (MDSD/UML/DSL codegen):

- **Layer A — Pure MDSD (deterministic codegen):** Derived artifacts (`world-graph/graph.json`, `metrics/*.jsonl`) stay 100% deterministically compiled from canonical sources (zero hand-edits).
- **Layer B — Durable Contract & Oracle Layer:** Requirements (`specs/srs/`), ADRs (`adrs/`), schemas (`schemas/`), `ugt/ledger.jsonl` (including `capa_history`), and executable checks (`exp_a`–`exp_i`, `conformance/run_conformance.py`).
- **Layer C — Regenerable Implementation Layer:** Small, isolated code modules bounded by Layer B.

**Hypothesis (falsifiable):** If a bounded Tryāvarta module (`scripts/check_commit_msg.py`, 78 lines, zero external dependencies) is deleted and regenerated **cold** by a coding agent given *only* its durable specs, relevant `UGT`/`CAPA` records (including `capa_history`), and public function signature — **without** seeing the original source code or Git history — then:
1. Any missing specification detail or forgotten past bug fix will **fail closed** against existing regression/mutation/red-team gates (`exp_b`, `exp_d`, `exp_e`).
2. Once the spec/oracle captures every invariant (after any CAPA remediation), a fresh regeneration passes **100%** of the exact same gates — proving *practical code ephemerality* without rigid MDSD codegen DSLs.

---

## 2. Target Module & Clean-Room Boundary

- **Target:** [`scripts/check_commit_msg.py`](../scripts/check_commit_msg.py)
  - Public API contract: `validate_commit_message(message: str) -> str | None`, `DRIFT_OR_FIX_RE`, `main()` CLI (`<commit-msg-file>`, exit codes `0`/`1`/`2`).
- **Allowed inputs for the regenerating agent (clean-room context pack):**
  - Relevant `REQ-*` / `TC-*` entries in `specs/srs/requirements.ears.jsonl` and `specs/tp/test-cases.jsonl`.
  - Relevant `UGT-TRV-018`, `UGT-TRV-020` (and `capa_history` if any) in `ugt/ledger.jsonl`.
  - `agents.md` Rule 5 & Rule 3.7 summary.
  - Public interface signature above (`validate_commit_message`, `DRIFT_OR_FIX_RE`, CLI exit codes).
- **Forbidden inputs (must be isolated/blinded during generation):**
  - Existing `scripts/check_commit_msg.py`.
  - `git log` / `git show` on `scripts/check_commit_msg.py`.
  - Test implementation source (`tests/exp_b_boundary_exhaustion.py`, `tests/exp_d_contract_gaming_redteam.py`, `tests/exp_e_mutation_testing.py`) **during generation** — tests run *only* as the independent Middle Loop verifier afterward!

---

## 3. Execution Protocol (For the Future Session)

1. **Intent-First Checkpoint (before running):**
   - Create branch `exp/clean-room-regen-check-commit-msg` from latest `main` (after `git fetch --tags origin`).
   - Upsert a new `UGT` record (`signal_source: "red_team_experiment"`, `status: "shadow_trial"`, `honest_absence_flag: true`, `attestation_ref: null`, `claim_level: "specified"`), plus `ADR-0019` (`Proposed`) and the next sequential `REQ-*` / `TC-*` (`proposed`).
   - Record the session transcript honestly (`in_session_summary` / `verbatim: false` on summarized assistant turns per `UGT-TRV-026`).
2. **Baseline Snapshot:**
   - Run and record baseline outputs of `python3 tests/exp_b_boundary_exhaustion.py --strict`, `python3 tests/exp_d_contract_gaming_redteam.py --strict`, and `python3 tests/exp_e_mutation_testing.py --strict --max-survivors 0` (note: `exp_e` matches targeted snippets, so record any snippet mismatch separately as a *test-coupling finding*!).
3. **Cold Clean-Room Regeneration (Isolated Subagent / Temp Dir):**
   - Generate a fresh `check_commit_msg.py` inside a clean temp directory (or isolated subagent with **zero access** to `scripts/check_commit_msg.py` and `tests/exp_*.py`).
   - Repeat with at least **2 independent runs** (ideally cross-family models if available) to expose nondeterminism vs. spec ambiguity.
4. **Independent Verification (Do Not Edit Regenerated Output First!):**
   - Swap the regenerated file into a **temp repo copy** (leave `main` untouched) and run:
     - `python3 tests/exp_b_boundary_exhaustion.py --strict`
     - `python3 tests/exp_d_contract_gaming_redteam.py --strict`
     - **Behavioral** mutation checks (note: if `exp_e` fails only because an exact line/formatting snippet changed while behavior is equivalent, log that as a **brittle-mutant-coupling finding** — a huge bonus lesson!).
     - Held-out adversarial probes (e.g., empty file, `#` comment-only file, `14`/`15`-char subject boundary, `29`/`30`-char body boundary, `CI run 1234567 [chore]`, `Update stale doc` without UGT, missing blank line, CRLF line endings).
5. **Triage Every Failure as a Spec/Oracle Gap (CAPA):**
   - If a fresh regeneration fails **behavioral** checks despite following the spec pack, do **not** hand-patch the generated code — update the **spec** (`REQ-*` / `UGT-*` / `capa_history`) and regenerate again from scratch!
   - If `exp_e` fails purely on snippet string matching, document the upgrade path to **AST-based mutation testing** (so mutation testing never depends on exact whitespace/variable names!).

---

## 4. Objective Success / Failure Criteria

| Criterion | Pass Threshold |
| :--- | :--- |
| **Behavioral parity (`exp_b` + `exp_d` + held-out probes)** | `100%` pass on **both** clean-room runs with zero hand edits |
| **Past CAPA memory retention (`UGT-TRV-018`, `UGT-TRV-020`)** | Regenerated code rejects `[chore]` on CI-run commits and rejects drift/fix/`stale`/`sync` subjects without UGT/waiver |
| **Spec-completeness discovery** | Every ambiguity uncovered is logged in `ugt/ledger.jsonl` (with `capa_history` if reopening) and resolved in specs *before* regenerating |
| **Mutation test compatibility** | Either passes `exp_e` `24/24` as-is OR explicitly logs AST-mutation upgrade as a follow-up CAPA item |

---

## 5. Rollout Into Tryāvarta Dogfooding Setup (If Experiment Succeeds)

If the experiment passes (either on Run 1 or after tightening specs/oracles via CAPA):

1. **Add a Regenerable-Module Contract Pattern to `agents.md` & `specs/`:**
   - Tag small pure-logic modules (e.g., `scripts/check_commit_msg.py`, `scripts/session_context.py`) with `regen_tier: "clean_room_ready"` in `world-graph/rtm.jsonl` (optional schema field → triggers Intent-First `REQ-*` + Schema Spec-Sync!).
2. **Add a Non-Blocking Periodic / Manual Regeneration Workflow:**
   - Add `.github/workflows/clean-room-regen-drill.yml` (`workflow_dispatch`, Shadow Mode first — never blocking PRs until calibrated) that verifies a module's contract pack + held-out behavioral suite + AST mutation checks.
3. **Upgrade `tests/exp_e_mutation_testing.py` to AST-based mutation (if snippet coupling surfaced):**
   - Replace exact string replacement with Python `ast` node mutations so **any** behaviorally equivalent regeneration is mutation-tested cleanly (re-pinning `exp_e`'s SHA-256 in `UGT-TRV-027`'s `evidence_hashes`!).
4. **Update `conformance/CLEAN_ROOM_SPEC.md` & Cross-Link `scorpfromhell/SDD`:**
   - Add an optional **Tier 3 (Selective Regeneration)** note showing how `SDD`'s durable specs (`skill.md`) combine with Tryāvarta's executable oracles + `capa_history` to make targeted modules genuinely regenerable.
5. **Pass 1 → Green CI → Pass 2 Graduation:**
   - Keep `ADR-0019` `Proposed` and the experiment `UGT` in `shadow_trial` (`honest_absence_flag: true`) until CI passes green; graduate to `accepted`/`promoted` with real `attestation_ref`, `VoE` CI run URL, and honest `claim_level` (`tested` or `connected`, **not** `independently_verified`).
   - Update all affected `.md`/`.html` docs (`README.md`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `docs/enterprise_verification_engineering.html`, and the hybrid MDSD + Intent-First + UGT/CAPA explainer if created).

---

## 6. If the Experiment Fails

A failure is still a **high-value empirical result**:
- Record exact failure modes (which invariant the spec omitted, which oracle was brittle, how two runs diverged).
- Leave the rollout deferred (`ADR-0019` stays `Proposed` or `Superseded`, `UGT` records honest findings with `claim_level: "tested"`).
- Publish the failure transparently in the RFD docs as evidence of where pure spec-driven regeneration breaks down in practice.

---

## 7. Next-Session Kickoff Prompt

```text
Execute experiments/clean-room-regen-plan.md on scorpfromhell/tryavarta:
1. Fetch latest main and tags (git fetch --tags origin), create branch exp/clean-room-regen-check-commit-msg,
   and record the Intent-First checkpoint (UGT red_team_experiment, ADR-0019 Proposed, next REQ/TC proposed).
2. Strictly blind the clean-room generator from scripts/check_commit_msg.py, git history, and tests/exp_*.py;
   run 2 independent regenerations from the spec/UGT pack alone.
3. Verify both in isolated temp copies against exp_b, exp_d, held-out probes, and exp_e (noting any snippet vs.
   behavioral coupling). Triage any real failure as a spec/oracle gap via UGT/CAPA before regenerating.
4. Report exact empirical results; if successful, follow Section 5 to roll it into the dogfooding setup via
   Pass 1 -> green CI -> Pass 2.
```

---

## 8. Empirical Execution Results (2026-12-26, `TRN-2026-12-26-002`, `ADR-0019`, `UGT-TRV-028`, `REQ-035`)

Executed on branch `exp/clean-room-regen-check-commit-msg` using strictly blinded subagents (`define_subagent` with `enable_write_tools=false`, `enable_mcp_tools=false`, `enable_subagent_tools=false`, zero tool calls permitted). Both runs per wave used `Model: "inherit"` (same model family; remote subagent transcript logs are not mounted locally inside the devbox per `UGT-TRV-005`).

| Variant | `exp_b` (31) | `exp_d` (13) | `exp_e` (24) | 35 Probes | CLI `(0, 1, 2, 2)` | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Original (`scripts/check_commit_msg.py`)** | `31/31` | `13/13` | `24/24` (AST) | `35/35` | `(0, 1, 2, 2)` | Baseline reference |
| **Wave 1 Run 1** *(pre-CAPA specs)* | `30/31` → `31/31` | `12/13` → `13/13` | `14/24` (10 invalid) → `23/24` → `24/24` (AST, post-`M04` 3-line fix) | `26/35` | `(0, 1, 2, 2)` | Missed `gap`/`bug`/`escape`/`omit`/`missed`; over-rejected `dry-run 12345`, `run 12 tests`, `run 12345`, `actions/runs` |
| **Wave 1 Run 2** *(pre-CAPA specs)* | `30/31` → `31/31` | `12/13` → `13/13` | `14/24` (10 invalid) → `23/24` → `24/24` (AST, post-`M04` 3-line fix) | `27/35` | `(0, 1, 2, 2)` | Missed `gap`/`bug`/`escape`/`omit`/`missed`/`regress`; over-rejected `run 12345`, `actions/runs` |
| **Wave 2 Run 1** *(post-LLD §3 spec)* | `31/31` | — | `24/24` (AST) | `35/35` | `(0, 1, 2, 2)` | Clean pass |
| **Wave 2 Run 2** *(post-LLD §3 spec)* | `31/31` | — | `24/24` (AST) | `35/35` | **`(1, 1, 2, 2)`** | Caught real Py 3.12 bug: `Path.read_text(newline="")` (`TypeError`; added in Py 3.13) |
| **Wave 3 Run 1** *(post-Py 3.12 CLI CAPA)* | **`31/31`** | **`13/13`** | **`24/24` (AST)** | **`35/35`** | **`(0, 1, 2, 2)`** | Zero hand edits |
| **Wave 3 Run 2** *(post-Py 3.12 CLI CAPA)* | **`31/31`** | **`13/13`** | **`24/24` (AST)** | **`35/35`** | **`(0, 1, 2, 2)`** | Zero hand edits |

### Key Findings (CAPA Remediations Applied Before Wave 3)
1. **Spec gaps caught cold (Wave 1):** Durable specs lacked the exact 15-word `DRIFT_OR_FIX_RE` list (`gap`, `bug`, `escape`, `escaped`, `omit`, `omitted`, `missed` were missed by both runs) and the exact `CI_RUN_RE` digit threshold (`>= 6` digits / `/<digits>` on `actions/runs/`). Fixed in [`specs/lld/LLD-verifier-and-observatory.md`](../specs/lld/LLD-verifier-and-observatory.md) §3.
2. **Oracle-coupling bugs caught (Wave 1):**
   - `exp_b` asserted literal phrasing `"Commit subject too short"` (decoupled to `"subject"`).
   - `exp_e` mutants `M01`–`M10` matched literal snippets/variable names (`10/10` invalid on both Wave 1 runs; upgraded to Python `ast` node mutations, restoring `24/24` across Original and Wave 3 and `23/24` on Wave 1).
   - `exp_d` hardcoded `"ADR-0001..0018-*.md"` (made dynamic via regex on `README.md`).
3. **Runtime-version CLI gap caught (Wave 2):** All 35 in-process probes passed on Wave 2 Run 2, yet subprocess CLI testing caught `Path.read_text(newline="")` failing on Python 3.12. Clarified Python 3.12 compatibility in LLD §3 and added [`tests/exp_j_clean_room_contract.py`](../tests/exp_j_clean_room_contract.py) (35 probes + 4 subprocess CLI checks) plus [`.github/workflows/clean-room-regen-drill.yml`](../.github/workflows/clean-room-regen-drill.yml).

