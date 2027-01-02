# agents.md — Tryāvarta Dogfooding Contract

This file is the repository-local **App World Graph** contract and operating specification for **every coding agent** (Antigravity, GitHub Copilot, Claude Code, Codex, Gemini CLI, Cursor, and any other Inner Loop agent) working in `scorpfromhell/tryavarta`.

> **Trust boundary:** Everything produced in the Inner Loop (local edits, agent claims, hook outputs, verbatim transcripts) is *untrusted claimant work*. Only the isolated Middle Loop runner ([`.github/workflows/verify.yml`](.github/workflows/verify.yml)) validates promotion readiness.

---

## Repository Map (Single Source of Truth)

| Path | Role |
| :--- | :--- |
| [`README.md`](README.md) | Public RFD entry point, repository structure, and dogfooding summary |
| [`docs/enterprise_verification_engineering.html`](docs/enterprise_verification_engineering.html) | Interactive RFD technical explainer with `?view=exec\|dev\|full` role modes (`ADR-0024`) |
| [`docs/radar.html`](docs/radar.html) | Standalone offline research, standards & non-binding tooling radar (`ADR-0024`) |
| [`docs/assessment.html`](docs/assessment.html) | Ungated client-side Verification Readiness self-assessment (`ADR-0023`) |
| [`docs/setup.html`](docs/setup.html) | **Sūtrapāta (सूत्रपातः)** — zero-dependency offline setup wizard & AI-interview prompt generator (`REQ-062`) |
| [`docs/saas-context-boundary.md`](docs/saas-context-boundary.md) | Airlock boundary note for external SaaS/Company Brain context (`ADR-0023`) |
| [`SECURITY.md`](SECURITY.md) | Embargoed-finding / private-disclosure stop rule (overrides Rule 3.7) |
| [`REVIEW.md`](REVIEW.md) | Default-branch-pinned pre-PR Inner Loop review rules (claimant-side hygiene; never replaces CI) |
| [`conformance/README.md`](conformance/README.md) | Portable external-adopter conformance kit documentation |
| [`conformance/run_conformance.py`](conformance/run_conformance.py) | Standalone zero-dependency conformance runner with negative controls |
| [`schemas/ugt-record.schema.json`](schemas/ugt-record.schema.json) | Normative Draft 2020-12 JSON Schema for UGT records |
| [`schemas/transcript-session.schema.json`](schemas/transcript-session.schema.json) | Normative Draft 2020-12 JSON Schema for [`transcripts/index.jsonl`](transcripts/index.jsonl) |
| [`schemas/adr-record.schema.json`](schemas/adr-record.schema.json) | Normative Draft 2020-12 JSON Schema for [`adrs/index.jsonl`](adrs/index.jsonl) |
| [`schemas/rtm-entry.schema.json`](schemas/rtm-entry.schema.json) | Normative Draft 2020-12 JSON Schema for [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) |
| [`schemas/world-graph.schema.json`](schemas/world-graph.schema.json) | Normative Draft 2020-12 JSON Schema for [`world-graph/graph.json`](world-graph/graph.json) |
| [`examples/sample_ugt.json`](examples/sample_ugt.json) | Illustrative 7-category sample records (JSON array) |
| [`examples/sample_ugt.jsonl`](examples/sample_ugt.jsonl) | Exact JSONL mirror of `sample_ugt.json` |
| [`ugt/ledger.jsonl`](ugt/ledger.jsonl) | **Live dogfooding UGT ledger** tracking real repository gaps |
| [`adrs/index.jsonl`](adrs/index.jsonl) | Machine-readable ledger of ADRs (`adrs/ADR-XXXX-*.md`) and links |
| [`transcripts/index.jsonl`](transcripts/index.jsonl) | Index of **verbatim agent chat sessions** stored in `transcripts/sessions/` |
| [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) | Requirement Traceability Matrix (RTM) connecting specs to code & checks |
| [`world-graph/graph.json`](world-graph/graph.json) | Deterministic App World Graph compiled by [`scripts/build_world_graph.py`](scripts/build_world_graph.py) |
| [`scripts/verify_repo.py`](scripts/verify_repo.py) | Shared deterministic verifier run locally, by hooks, and in CI |
| [`scripts/build_world_graph.py`](scripts/build_world_graph.py) | App World Graph generator & drift checker (`--write` / `--check`) |
| [`scripts/capture_transcript.py`](scripts/capture_transcript.py) | Verbatim transcript hook/CLI archiver with spool-then-flush (`.tryavarta/transcript-spool/`) & fail-closed secret scanner |
| [`tests/test_capture_transcript_spool.py`](tests/test_capture_transcript_spool.py) | CI unit tests for spool-then-flush, secret fail-closed, traversal confinement & missing-`transcriptPath` fallback |
| [`scripts/check_commit_msg.py`](scripts/check_commit_msg.py) | Detailed commit-message validator |
| [`scripts/guard_commit.py`](scripts/guard_commit.py) | `PreToolUse` / `preToolUse` commit guard (Antigravity & GitHub Copilot) |
| [`scripts/session_context.py`](scripts/session_context.py) | `SessionStart` / `sessionStart` dogfooding context emitter |
| [`.agents/hooks.json`](.agents/hooks.json) | Antigravity lifecycle hooks (`SessionStart`, `PreToolUse`, `Stop`) |
| [`.agents/rules/tryavarta.md`](.agents/rules/tryavarta.md) | Always-active Antigravity rule bridging to this file |
| [`.github/hooks/tryavarta-hooks.json`](.github/hooks/tryavarta-hooks.json) | GitHub Copilot v1 hooks (`sessionStart`, `preToolUse`, `preCompact`, `agentStop`, `sessionEnd`) |
| [`.github/copilot-instructions.md`](.github/copilot-instructions.md) | GitHub Copilot repository instruction bridge to this file |
| [`.githooks/pre-commit`](.githooks/pre-commit) | Optional local Git `pre-commit` hook calling `scripts/verify_repo.py` |
| [`.githooks/commit-msg`](.githooks/commit-msg) | Optional local Git `commit-msg` hook (`git config core.hooksPath .githooks`) |
| [`.github/workflows/verify.yml`](.github/workflows/verify.yml) | Middle Loop CI gate (`fetch-depth: 0`, `--require-jsonschema`) |
| [`.github/workflows/pages.yml`](.github/workflows/pages.yml) | GitHub Pages deployment for explainers, radar, assessment & `build-manifest.json` |
| [`.github/workflows/post-deploy-probe.yml`](.github/workflows/post-deploy-probe.yml) | Post-deploy & nightly live Pages smoke probe drafting production UGT issues on failure (`ADR-0023`) |

---

## Mandatory Dogfooding Rules

### 1. Verbatim Chat Transcripts (Every Agent Session)
Every chat session with **any coding agent** (Antigravity, GitHub Copilot, Claude Code, Codex, Gemini CLI, Cursor, etc.) **must** be persisted verbatim in the repository:
1. **Automated hook capture (preferred when runtime exposes `transcriptPath`):**
   - Antigravity `Stop` ([`.agents/hooks.json`](.agents/hooks.json)) and GitHub Copilot `preCompact` / `agentStop` / `sessionEnd` ([`.github/hooks/tryavarta-hooks.json`](.github/hooks/tryavarta-hooks.json)) invoke [`scripts/capture_transcript.py`](scripts/capture_transcript.py).
   - When `transcriptPath` is readable on disk, the hook runs fail-closed secret scanning and stages the raw `.jsonl` verbatim in the gitignored spool directory `.tryavarta/transcript-spool/` so active turns never dirty tracked files (`UGT-TRV-019` Cycle 5).
   - Run `python3 scripts/capture_transcript.py --flush-spool` (or inspect with `--spool-status`) before committing to promote spooled captures atomically to `transcripts/sessions/TRN-YYYY-MM-DD-NNN.jsonl` (`capture_mode: "native_runtime_jsonl"`, `verbatim_scope: "full_runtime_events"`, `native_transcript_available: true`), update [`transcripts/index.jsonl`](transcripts/index.jsonl), and rebuild `metrics/agent-runs.jsonl` and `world-graph/graph.json`.
2. **CLI / In-session verbatim capture (for other agents or remote sandboxes without `transcriptPath`):**
   - Any external transcript file can be imported via:
     `python3 scripts/capture_transcript.py --import-file <path> --agent-kind <kind> --runtime-surface <surface> --conversation-id <id>`
   - In remote devbox sandboxes where native logs are not mounted (`UGT-TRV-005`), record every user message **verbatim** in `transcripts/sessions/TRN-YYYY-MM-DD-NNN.jsonl` with `native_transcript_available: false`, and update [`transcripts/index.jsonl`](transcripts/index.jsonl) with exact `transcript_sha256` (`python3 scripts/capture_transcript.py --rehash <SESSION_ID>`). Use `capture_mode: "in_session_verbatim"` + `verbatim_scope: "user_and_assistant_messages"` **only** when assistant messages are copied word-for-word; if assistant messages are summarized (`UGT-TRV-026`), honestly set `capture_mode: "in_session_summary"`, `verbatim_scope: "user_verbatim_assistant_summary"`, and `"verbatim": false` on every summarized entry (`verify_repo.py` enforces parity).
3. **Fail-Closed Secret Scanning (Mandatory):**
   - Never commit credentials, API keys, bearer headers, private keys, or platform tokens inside transcripts. Both `capture_transcript.py` and `verify_repo.py` scan every byte under `transcripts/` and fail closed on matches.
4. **Honest Commit Coverage:**
   - Do not fabricate or pre-compute the SHA-256 hash of a commit inside that same commit. Record prior session commits in `related_commits` (or finalize `completed` status / trailing turn summary in a follow-up sync).

### 2. Architecture Decision Records (`adrs/`)
Whenever a chat session introduces or revises an architectural, schema, governance, workflow, or tooling decision:
1. Create a new ADR in `adrs/ADR-XXXX-<slug>.md` using [`adrs/adr-template.md`](adrs/adr-template.md) (**MADR 4.0 Minimal** + World Graph metadata: `Status`, `Date`, `Session`, `Related UGTs`, `Governed Artifacts`, `Decision Drivers`, `Considered Options`, `Decision Outcome`, `Consequences`, `Confirmation`). Treat accepted ADRs as **immutable** (supersede via `supersedes` / `superseded_by`).
2. Upsert the corresponding metadata entry in [`adrs/index.jsonl`](adrs/index.jsonl) with exact `file_sha256`, `session_ids`, `ugt_ids`, `artifacts`, and `commits`.
3. Never leave unindexed `adrs/ADR-*.md` files or broken `file_sha256` digests (`verify_repo.py` enforces 1:1 parity and `Considered Options` + `Confirmation` on `ADR-0012+`).

### 3. Upsert Every Discovered Gap into `ugt/ledger.jsonl`
Whenever you encounter a bug, spec drift, CI/infra failure, broken binding, missing documentation, or recurring friction:
1. Check [`ugt/ledger.jsonl`](ugt/ledger.jsonl) for an existing record covering the same root cause.
2. **Upsert (no duplicate IDs or sibling root-cause splits):**
   - Update an existing matching `id` in place (advancing `status`: `signal_capture` -> `proposal_review` -> `shadow_trial` -> `promoted`, updating `outer_loop_fix`, `attestation_ref`, `session_ids`, `related_adrs`, `related_artifacts`). **Even if a matching record is already `promoted`, if a new failure exposes an incomplete Preventive Action for the same systemic root cause, reopen and update that existing record in place (`status: "shadow_trial"`) rather than inserting a sibling ID — and append the prior cycle (RCA/CA/PA/VoE/`attestation_ref`/`reopened_reason`) to `capa_history` before overwriting `capa` (enforced by [`scripts/guard_commit.py`](scripts/guard_commit.py)).**
   - Otherwise append the next sequential ID (`UGT-TRV-007`, ...) with `app_id: "APP-TRYAVARTA-REPO"`.
3. Use one of the 7 schema categories (`architecture_design_gap`, `ui_design_fidelity_gap`, `data_contract_gap`, `harness_verification_gap`, `pipeline_infra_gap`, `security_compliance_gap`, `brownfield_undocumented_behavior`).
4. **Honest Absence Rule — Never Fabricate Receipts:**
   - Unverified/open gaps must set `"honest_absence_flag": true` and `"attestation_ref": null`.
   - Resolved gaps in this repository bind to real 64-hex commit URIs (`"git:commit:sha256:<64-hex>"`). Never invent `scitt:receipt:...` or `cose:receipt:...` strings.
5. Keep `examples/sample_ugt.json` / `examples/sample_ugt.jsonl` strictly for *illustrative* examples.
6. **CAPA Closure Workflow (RCA -> CA -> PA -> VoE):** For every real gap in `ugt/ledger.jsonl`, populate the optional `capa` object (`rca.proximate_trigger`, `rca.systemic_root_cause`, `rca.escaped_gate`, optional `rca.earliest_catch_point` from `elicitation` through `production`, `corrective_action`, `preventive_action`, and `verification_of_effectiveness`). When filling `escaped_gate` and `earliest_catch_point`, ask: *"Where in the development process could we have caught that assumption before the agent built on it?"* Do not mark a record `promoted` until `verification_of_effectiveness.status` is `"verified"` with a non-null `evidence_ref` (enforced by [`scripts/verify_repo.py`](scripts/verify_repo.py)). See [`adrs/ADR-0007-capa-workflow-for-ugt-closure.md`](adrs/ADR-0007-capa-workflow-for-ugt-closure.md) and [`adrs/ADR-0026-dim-factory-assumption-catch-point-and-stop-line.md`](adrs/ADR-0026-dim-factory-assumption-catch-point-and-stop-line.md).
7. **Drift- & CI-Failure-to-UGT Self-Trigger:** Whenever an agent or user catches stale docs, spec ranges, missing checklist items, skipped governance steps, or **CI failures (`verify.yml` / `pages.yml`)**, **proactively upsert a UGT record + CAPA (with a deterministic PA in `scripts/verify_repo.py`, `guard_commit.py`, or hooks)** immediately—never wait for the user to ask whether it belongs in `ugt/ledger.jsonl`.
8. **Embargoed-Finding Boundary (Overrides Rule 3.7 for Undisclosed Security Vulnerabilities):** If you discover a previously unpublished security vulnerability in this repository or an upstream dependency (including exploit PoCs or unpatched bypasses affecting live users), **STOP** before committing it to public `ugt/ledger.jsonl`, PRs, commits, or transcripts. Follow [`SECURITY.md`](SECURITY.md) (private advisory / coordinated disclosure first; public UGT upsert only after patch/embargo lift).

### 4. Connected App World Graph (`world-graph/`)
Before committing **any** change:
1. Update [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) if requirements or verifying checks changed.
2. Run `python3 scripts/build_world_graph.py --write` to regenerate [`world-graph/graph.json`](world-graph/graph.json) deterministically so every artifact, requirement (`REQ-NNN`), ADR (`ADR-XXXX`), UGT gap (`UGT-TRV-NNN`), chat session (`TRN-...`), commit, and check stays connected.
3. Run `python3 scripts/verify_repo.py` and confirm zero drift and zero dangling references.

### 5. Verify Deterministically & Detailed Commit Messages
- Never claim checks passed without running `python3 scripts/verify_repo.py` and citing exact output (note locally when `jsonschema` is absent vs. CI's `--require-jsonschema`).
- Never bypass hooks with `git commit --no-verify` / `-n`.
- Every commit requires an **imperative subject >= 15 characters**, a blank line, and a **detailed body >= 30 characters** stating *what* changed, *why*, *verification run*, and any `TRN-*`, `ADR-*`, `UGT-TRV-*`, or `REQ-*` IDs updated.

### 6. Keep Explainer, Schemas, and Docs in Sync
- Keep [`schemas/ugt-record.schema.json`](schemas/ugt-record.schema.json), `examples/sample_ugt.json`, `examples/sample_ugt.jsonl`, and `#ugt-jsonl-block` in [`docs/enterprise_verification_engineering.html`](docs/enterprise_verification_engineering.html) synchronized.
- Preserve SVG tag balance, `svg-clickable` / `node-shape` classes, `data-node` -> `NODES` bindings, and `data-copy-target` IDs.
- Keep [`README.md`](README.md) and its **Honest Scope** list accurate and vendor-agnostic.

### 7. SHA-256 Git Repository Constraint
- `scorpfromhell/tryavarta` uses Git's **SHA-256 object format** (64-character commit hashes).
- Pin GitHub Actions to SHA-256-capable Node 24 majors (`actions/checkout@v7` with `fetch-depth: 0` in `verify.yml`, `setup-python@v7`, `configure-pages@v6`, `upload-pages-artifact@v5`, `deploy-pages@v5`).

### 8. Case-Sensitivity & Hook Boundaries
- Keep `agents.md` strictly lowercase (never add a parallel `AGENTS.md` that collides on macOS/Windows).
- Remember: **repo-level hooks are seatbelts, not locks.** Protected CI ([`.github/workflows/verify.yml`](.github/workflows/verify.yml)) and human PR review enforce promotion authority across the Neurosymbolic Airlock.

### 9. Versioning & Release Plan (SemVer)
- **RFD stage (current):** `0.0.x` (initial release `v0.0.1`, current `v0.0.10`). Always run `git fetch --tags origin` (or `python3 scripts/verify_repo.py --check-remote-tags`) before checking the latest `v*` tag or proposing a release bump (`UGT-TRV-014`).
- **RFC stage:** `0.1.0` (`0.x.y`) once normative RFC specs start.
- **Formalized stage:** `1.0.0`+ when schemas and framework are formalized.
- See [`adrs/ADR-0008-semver-release-lifecycle.md`](adrs/ADR-0008-semver-release-lifecycle.md).

### 10. Formal Specs, UI Design/IA & ROI Metrics
- **Intent-First Checkpointing (ADR-0014 / REQ-019):** For any new capability or behavioral change, write the `REQ-*` (with `lifecycle_state: "proposed"` in `specs/srs/requirements.ears.jsonl` + `world-graph/rtm.jsonl`) and/or `ADR-XXXX` **first, before editing code/UI/schemas**, so any token limit or interruption still preserves the intent on disk. PRs touching `docs/`, `scripts/`, `schemas/`, or `tests/` must include `specs/`, `world-graph/rtm.jsonl`, or `adrs/` updates unless the PR explicitly declares `[no-spec]` or `[chore]`.
- **Tests vs. Acceptance Criteria (`ADR-0026` / `REQ-054`):** Agents may add or extend tests to exercise agreed behavior, but must **not** weaken existing acceptance criteria (`REQ-*`), public API contracts, security policies, or protected verifier oracles to make a failing check pass—stop and escalate when requirements conflict or repeated fixes fail the same gate.
- Maintain [`specs/srs/SRS-tryavarta.md`](specs/srs/SRS-tryavarta.md) & [`specs/srs/requirements.ears.jsonl`](specs/srs/requirements.ears.jsonl) (ISO/IEC/IEEE 29148, BABOK v3, EARS, INCOSE GtWR), [`specs/hld/HLD-tryavarta.md`](specs/hld/HLD-tryavarta.md) (ISO/IEC/IEEE 42010), [`specs/lld/LLD-verifier-and-observatory.md`](specs/lld/LLD-verifier-and-observatory.md) (ISO/IEC/IEEE 1016), [`specs/tp/TP-tryavarta.md`](specs/tp/TP-tryavarta.md) & [`specs/tp/test-cases.jsonl`](specs/tp/test-cases.jsonl) (ISO/IEC/IEEE 29119-3), and UI specs [`specs/ui/design.md`](specs/ui/design.md) & [`specs/ui/ia.md`](specs/ui/ia.md).
- Every `REQ-*` must use an EARS pattern with zero INCOSE GtWR ambiguity terms and map 1:1 to `world-graph/rtm.jsonl` and `specs/tp/test-cases.jsonl` (enforced by [`scripts/verify_repo.py`](scripts/verify_repo.py)).
- Run `python3 scripts/build_metrics.py --write`, `python3 scripts/build_agent_runs.py --write`, and `python3 scripts/build_world_graph.py --write` before committing so change events, agent-run telemetry, and graph references stay synchronized.

### 11. Multi-Agent Claim/Lease, WIP Handoff & "Run What CI Runs"
- **Machine-Readable WIP Handoff & Leases (`handoff/active.jsonl`, `ADR-0022` / `REQ-042`):** Track every active or paused multi-session workstream in [`handoff/active.jsonl`](handoff/active.jsonl) (validated against [`schemas/handoff-record.schema.json`](schemas/handoff-record.schema.json)) using [`scripts/handoff.py`](scripts/handoff.py) (`list`, `claim`, `release`, `verify`). Statuses are `claimable` (`holder: null`, `expires_utc: null`), `claimed` (non-empty `holder` + UTC `expires_utc`), `blocked`, or `done`. Never overwrite an active unexpired lease held by another agent; once `now_utc > expires_utc`, `scripts/handoff.py list` and `scripts/session_context.py` flag the record `CLAIMABLE NOW (expired lease)` for takeover.
- **Push Early for Quota/Limit Resilience:** Uncommitted edits inside a paused remote VM are invisible to other humans or agents. Push checkpoints to a branch/Draft PR and update `handoff/active.jsonl` (`completed_steps`, `next_steps`, `verify_cmd`, `last_commit`, `last_ci_run`) before pausing or hitting usage limits.
- **Run What CI Runs:** Local spot-checks are insufficient before opening or updating a PR. Run every verification gate declared in [`.github/workflows/verify.yml`](.github/workflows/verify.yml) (plus [`conformance/run_conformance.py`](conformance/run_conformance.py)) so CI-only checks do not surprise promotion.
- **Optional Inner Loop Pre-PR Review (`REVIEW.md`):** Before opening or updating a PR, agents may run a multi-angle `/code-review` pass (e.g., [`eamodio/code-review-skill`](https://github.com/eamodio/code-review-skill)) reading [`REVIEW.md`](REVIEW.md) strictly from the default branch (`git show <40-char-sha>:REVIEW.md`) to catch deleted invariants (Angle B) and convention drift early. Treat `/code-review` findings as claimant-side HITL prep only—never as a Gate 2A/2B substitute.
- **PR Merge Stop-Line (`UGT-TRV-037` / `REQ-061`):** Before merging any PR, run `python3 scripts/reconcile_pr_checks.py --pr <N>` (optional `--rerun` to re-trigger `action_required` runs without merging) and require exit `0` (`READY_TO_MERGE`: open PR, exact head SHA, zero un-superseded `action_required` runs, passing required check rollup, and `mergeStateStatus == "CLEAN"`).

### 12. Regenerable-Module Contract Pattern (`clean_room_ready`, `ADR-0019` / `REQ-035`, `ADR-0020` / `REQ-036`)
- Small bounded modules tagged `"regen_tier": "clean_room_ready"` in [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) (Pilot #1: [`scripts/check_commit_msg.py`](scripts/check_commit_msg.py); Pilot #2: [`scripts/session_context.py`](scripts/session_context.py)) MUST maintain:
  1. Complete behavioral specs (exact regex vocabularies, numeric thresholds, JSON output envelopes, error/fallback contracts, locale/encoding safety, target Python version, and CLI exit codes) in `specs/lld/` (see [`specs/lld/LLD-verifier-and-observatory.md`](specs/lld/LLD-verifier-and-observatory.md) §3 and §4).
  2. Behavioral (not literal-phrasing) boundary/red-team checks, AST-based mutation checks (never tied to variable names or line formatting), and subprocess CLI exit-code checks ([`tests/exp_j_clean_room_contract.py`](tests/exp_j_clean_room_contract.py), [`tests/exp_k_session_context_contract.py`](tests/exp_k_session_context_contract.py)).
  3. On any clean-room regeneration failure, triage the gap as a **spec/oracle defect via UGT/CAPA first** — never hand-patch generated output. Periodic/manual non-blocking verification runs via [`.github/workflows/clean-room-regen-drill.yml`](.github/workflows/clean-room-regen-drill.yml).

### 13. NeSyOps Dogfooding Guardrails (`ADR-0025` / `UGT-TRV-034` / `REQ-049..052`)
- **Rule-Base Fix Over Prompt Patch:** When a new edge case escapes, add or refine a deterministic rule/check (Gate 2A/2B, schema, Lean theorem), never only prose inside `agents.md`.
- **Canonical Lock Ordering (`handoff/active.jsonl`):** List optional shared `resources` in strictly ascending lexicographic order (`scripts/handoff.py` `canonicalize_resources()`) to break circular-wait deadlocks (`tests/exp_n_nesyops_contracts.py`).
- **Orthogonal Policy Contradiction Triad:** Use optional `capa.rca.policy_finding` (`sound`, `uncovered`, `ambiguous_tie`, `impossible_contradiction`, `agent_error`) alongside unchanged `capa.rca.error_layer`; never blame an agent claim for contradictory policy rules.
- **Stage 4 NL Back-Translation:** Every theorem group in [`specs/formal/TryavartaPolicy.lean`](specs/formal/TryavartaPolicy.lean) must carry a plain `NL Back-Translation:` comment verified by [`tests/exp_n_nesyops_contracts.py`](tests/exp_n_nesyops_contracts.py) so human reviewers audit semantic fidelity against `REQ-*` prose.

### 14. Project-Reality Right-Sizing for Adopting Agents (`ADR-0029` / `UGT-TRV-041` / `REQ-059..060`)
- **Do Not Force Formal Proofs Everywhere:** Keep Lean 4 proofs, `isolation-rules.json`, AST auditing, `StatementCheck`, and SHA-256 artifact manifests strictly inside **C1–C2 policy cores and verification control planes**. Never push them onto C3–C4 product apps, everyday Brownfield edits, or SaaS metadata administration.
- **Ask Two Intent-First Questions Before Coding:**
  1. *What state needed to reproduce or roll back this change lives outside Git?* Label it `0` (Git-only), `1+` (explicit tenant toggle, env var, manual flag, platform rollup), or `∞` (tribal knowledge — stop and capture or escalate first).
  2. *Which boundary labels are pinned externally vs. free to rename or refactor?* Pin external API schemas, webhook keys, error codes, idempotency keys, and CLI exit codes; leave internal helpers and vendor-internal IDs/DOM free to change.
- **Apply the Four Lightweight Verification Loop Habits:** (1) external-state / recovery-route budget (`0`/`1+`/`∞`), (2) pinned-boundary vs. free-internal contract split, (3) finite replayable failing witnesses (never conflating budget cutoffs with impossibility), and (4) short multi-step sequence tests for **cross-system integrations** and **SaaS workflows** (plus CI-template clean-checkout determinism on **Greenfield** / regulated **Brownfield**). See [`docs/agent-implementation-guide.md`](docs/agent-implementation-guide.md) §1.1.

---

## Local Opt-In Setup

```bash
# Enable shared Git pre-commit & commit-msg hooks locally
git config core.hooksPath .githooks

# Rebuild metrics, App World Graph & verify all contracts, specs, ADRs, UGTs, and E2E UI
python3 scripts/build_metrics.py --write
python3 scripts/build_agent_runs.py --write
python3 scripts/build_world_graph.py --write
python3 scripts/verify_repo.py
python3 tests/test_pages_e2e.py
python3 conformance/run_conformance.py --repo .
```
