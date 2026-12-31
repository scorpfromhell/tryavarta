# Low-Level Design (LLD) — Shared Verifier, Ledgers & Observatory

**Standard Alignment:** ISO/IEC/IEEE 1016 (Software Design Descriptions)  
**Contracts:** [`../../schemas/`](../../schemas/)

---

## 1. Module Decomposition

| Module | Responsibility | Inputs | Outputs / Exit Codes |
|---|---|---|---|
| [`scripts/verify_repo.py`](../../scripts/verify_repo.py) | Shared Gate 2A/2B kernel across hooks and CI (incl. transcript `capture_mode`/`verbatim` parity, pre-`HEAD` World Graph fallback, and single-step SemVer bump) | Schemas, JSONL ledgers, specs, HTML, hooks | `0` pass, non-zero fail-closed |
| [`scripts/build_world_graph.py`](../../scripts/build_world_graph.py) | Deterministic World Graph synthesizer, typed edge `attrs`, ground-atom snapshots (`--snapshot`), `(F-, F+)` fact-delta diffing (`--diff-rev`), nested-merge-safe `pre_head_history_rev()` (`UGT-TRV-019` Cycle 3 promoted, run `52470573274`), & drift detector | `rtm.jsonl`, `adrs/index.jsonl`, `ugt/ledger.jsonl`, `transcripts/index.jsonl`, `specs/` | `world-graph/graph.json`, snapshot SHA-256 |
| [`scripts/cognition_contracts.py`](../../scripts/cognition_contracts.py) | Zero-dep stdlib neurosymbolic primitives (`arXiv:2612.15388` / `ADR-0021`): `EnumClassifier`, `ModelPopulator`, `FactDescriber`, `KADPProcess` (`P = ∅`, rank ties), acyclic `CompoundOperator` allow-lists, BFS `plan_from_snapshot`, Wilson CIs | Fact sets, schemas, operator specs | Verified plans / `UnsolvableResult`, eval summaries |
| [`tests/exp_l_cognition_contracts.py`](../../tests/exp_l_cognition_contracts.py) | Blocking CI suite covering `REQ-037..041` (`TC-037..041`): snapshot/delta parity, Node `classifyDashboardIntent()`, KADP/error_layer, BFS unsolvability, 6-trap × 5-trial Wilson CI benchmark, doc parity | Repo graph, `dashboard.html`, schemas, docs | `--strict` blocking in `verify.yml` |
| [`scripts/handoff.py`](../../scripts/handoff.py) | Zero-dep stdlib multi-agent WIP handoff & UTC-expiry lease CLI (`ADR-0022` Accepted / `REQ-042`): `list`, `claim`, `release`, `verify` | `handoff/active.jsonl` | Exit `0` pass, `1` lease conflict or invalid record |
| [`tests/exp_m_handoff_contract.py`](../../tests/exp_m_handoff_contract.py) | Blocking CI suite covering `REQ-042` (`TC-042`): Draft 2020-12 `allOf` negatives, lease exclusivity/expiry takeover, cwd-scoped ASCII-safe `session_context.py` surfacing | `handoff/active.jsonl`, `schemas/handoff-record.schema.json`, `scripts/handoff.py`, `scripts/session_context.py` | `--strict` blocking in `verify.yml` |
| [`scripts/build_metrics.py`](../../scripts/build_metrics.py) | Deterministic git-history surface & PA exposure extractor (supports `--strict-exact` pre-commit parity, `UGT-TRV-019` Cycle 2) | `git log --reverse`, `ugt/ledger.jsonl` | `metrics/change-events.jsonl` |
| [`scripts/build_agent_runs.py`](../../scripts/build_agent_runs.py) | Deterministic OTel-aligned agent session & LOC effort extractor (supports `--strict-exact` pre-commit parity, `UGT-TRV-019` Cycle 2) | `transcripts/index.jsonl`, `git log --reverse` | `metrics/agent-runs.jsonl` |
| [`scripts/guard_commit.py`](../../scripts/guard_commit.py) | Shared PreToolUse/preToolUse commit guard: blocks `--no-verify` bypasses, enforces `_ledger_diff_touches_capa()` (`UGT-TRV-018` C3), `capa_history` on reopen/re-pin, sibling-UGT Jaccard check, and unstaged derived-artifact check | Tool command, staged git diff, `ugt/ledger.jsonl` | Exit `0` allow, non-zero block |
| [`.githooks/pre-push`](../../.githooks/pre-push) | Local post-commit/pre-push seatbelt catching post-commit World Graph or ledger drift before `git push` (`UGT-TRV-019` Cycle 3) | Committed `HEAD` repo state | `verify_repo.py` exit code |
| [`scripts/capture_transcript.py`](../../scripts/capture_transcript.py) | Hook transcript capture & fail-closed secret scanner: spools live `transcriptPath` events to gitignored `.tryavarta/transcript-spool/` (`UGT-TRV-019` C5) and promotes atomically via `--flush-spool` (honest `in_session_summary` vs `in_session_verbatim`) | Host/in-session messages | `.tryavarta/transcript-spool/*` (hook), `transcripts/sessions/*.jsonl`, `transcripts/index.jsonl` (on `--flush-spool` / `--import-file`) |
| [`tests/test_capture_transcript_spool.py`](../../tests/test_capture_transcript_spool.py) | CI unit tests (`8/8`) for spool-then-flush, secret fail-closed, traversal confinement, World Graph exclusion, and missing-`transcriptPath` `in_session_summary` fallback (`UGT-TRV-019` C5, `UGT-TRV-005`) | Temp repo + mocked hook stdin | Exit `0` when all 8 tests pass in `verify.yml` |
| [`tests/test_pages_e2e.py`](../../tests/test_pages_e2e.py) | Headless Chromium E2E oracle for static Pages UI (`--base-url`/`--expected-sha` live manifest parity) | Local HTTP server or live Pages + `docs/*.html` | `0` pass, assertion failure on errors |
| [`.github/workflows/post-deploy-probe.yml`](../../.github/workflows/post-deploy-probe.yml) | Post-deploy (`workflow_run`) & nightly live Pages smoke probe drafting `detected_at_gate: "production"` UGT issues on failure (`ADR-0023`, caught Issue #32 / `UGT-TRV-033`) | `build-manifest.json` + live `scorpfromhell.github.io/tryavarta` | Pass/fail + draft issue (never auto-patches `main`) |
| [`specs/formal/TryavartaPolicy.lean`](../../specs/formal/TryavartaPolicy.lean) | Independent Lean 4 specification for UGT/CAPA, DRE isolation, PAC-2026 (`ADR-0017`), `cognition` (`ADR-0021`), green lane (`ADR-0023`), deadlock/contradiction (`ADR-0025`), and Airlock/Product/Flattening + `StatementCheck` (`ADR-0028`) | Core Lean 4 theorem prover (`lean-toolchain` `v4.37.1`; `lean -DwarningAsError=true specs/formal/TryavartaPolicy.lean`) | `exp_c` and strict AST audit check all `39` public theorems (`6` axiom-free, `33` standard allowlist) with exact `#print axioms` parity and `17/17` NL groups |
| [`tests/exp_a_spec_vacuity.py`](../../tests/exp_a_spec_vacuity.py) .. `exp_d_*` | CI-enforced regression & red-team suites (`--strict` in `verify.yml`: Spec-Vacuity `11/11`, Boundary Exhaustion `31/31`, Lean Differential `39` theorems + gate/KADP/policy `#eval`, Contract-Gaming `16/16` incl. `_ledger_diff_touches_capa()` & `--strict-exact`) | Repo specs, parsers, hooks, Lean `#eval` | Exit `0` when all guards hold |
| [`scripts/audit_lean_formal.py`](../../scripts/audit_lean_formal.py) + [`scripts/lean_formal_inspector.lean`](../../scripts/lean_formal_inspector.lean) | Strict Lean 4.37.1 AST & compiler audit (`Parser.testParseModule`, exhaustive `env.header.moduleData`, `Init`/`Std` import allowlist, `-DwarningAsError=true`, section-scoped NL coverage, `#print axioms` parity, checked-in `specs/formal/isolation-rules.json`) | `specs/formal/**/*.lean`, `specs/formal/isolation-rules.json`, `lean-toolchain` | `--strict` exits `0` only on PASS; blocking `tests/test_lean_audit.py` (`12/12`) exercises positive and negative fixtures |
| [`tests/exp_p_harness_conjugacy.py`](../../tests/exp_p_harness_conjugacy.py) | Blocking CI suite (`ADR-0028`, `UGT-TRV-038..040`): BFS `unknown_budget_exhausted` Honest Absence, Lean groups `15..17` + `StatementCheck`, rectangular/flattening swap controls, `lean-toolchain` + SHA-256 tarball pinning, minimal handoff slot & CAPA distinctness audit, and clean detached-HEAD recovery drill | `scripts/cognition_contracts.py`, `lean-toolchain`, `verify.yml`, `handoff/active.jsonl`, `ugt/ledger.jsonl` | `--strict` `6/6` blocking in `verify.yml` |
| [`tests/exp_q_enterprise_adoption_guide.py`](../../tests/exp_q_enterprise_adoption_guide.py) | Blocking CI parity suite (`ADR-0029`, `UGT-TRV-041`): enforces project-reality adoption guidance (Greenfield, Brownfield, SaaS customizations, cross-system integrations, 2 Intent-First questions, 4 lightweight Verification Loop habits, C1–C2-only Lean boundary) across RFD docs, HTML explainers, clean-room spec, and agent rules | `docs/*.md`, `docs/*.html`, `agents.md`, `.agents/rules/tryavarta.md`, `.github/copilot-instructions.md`, `conformance/CLEAN_ROOM_SPEC.md` | `--strict` blocking in `verify.yml` |
| [`tests/exp_e_mutation_testing.py`](../../tests/exp_e_mutation_testing.py) .. `exp_i_*` & [`conformance/run_conformance.py`](../../conformance/run_conformance.py) | CI-enforced clean-room suites (`ADR-0018` Accepted, `UGT-TRV-027`, run `51897700782`): mutation testing (`exp_e` 24/24), live JS/Python/Lean differential fuzzing (`exp_f` 4,000 cases), 7-level claim ladder & PA hash freshness (`exp_g` + `verify_repo.py`), portable conformance kit (`6/6`), and bounded concurrency model (`exp_i` 51 states / 0 violations) | Repo scripts, `dashboard.html`, `ugt/ledger.jsonl`, `world-graph/rtm.jsonl` | `--strict` blocking in `verify.yml` |
| [`experiments/pdd-kit-csharp-pilot/`](../../experiments/pdd-kit-csharp-pilot/README.md) | Non-blocking C# `pulse-csharp` (`palcs` + F\*) Shadow-Mode pilot with `[assembly: TranslateAnnotatedOnly]` & `.github/pdd-kit/trust-gate.mjs` (`UGT-TRV-025`) | `pdd-kit 0.0.18 --minimal` + `.github/workflows/pdd-kit-shadow.yml` | Report-only; outside `main` ruleset `30502224` |
| [`docs/dashboard.html`](../../docs/dashboard.html) | Static DuckDB-WASM Observatory + AG-UI/A2UI/WebMCP drawer (paired with `radar.html`, `assessment.html`, `saas-context-boundary.md`) | `./ugt/ledger.jsonl`, `./metrics/change-events.jsonl`, `./world-graph/*`, `./adrs/*`, `./transcripts/*` | Interactive charts, SQL tables, A2UI cards |

## 2. Deterministic Counterfactual & ROI Computation

1. `scripts/build_metrics.py` walks `git log --reverse --no-merges` and tags each commit with touched surfaces (`docs_ui`, `ci_workflows`, `schemas`, `verifier_and_tests`, `ledgers_and_graph`, `agent_hooks_and_rules`, `specs`, `repo_docs`), `ugts_resolved`, and cumulative `active_pa_count`.
2. **Defect Metric Filtering (`signal_source`):** Only UGT records with `signal_source` equal to `"internal_defect"` (default when omitted) or `"security_vulnerability"` enter **DRE %**, **Production Leakage %**, **Repeat-Defect Rate**, and **Counterfactual Escapes Avoided**. Proactive `"business_enhancement"`, `"infra_change"`, `"external_inspiration"`, and `"red_team_experiment"` records remain visible in the UGT ledger, World Graph, and CAPA views without inflating defect metrics.
3. For each promoted defect/vulnerability UGT with a `resolved_at_commit` and `affected_surfaces`:
   - `changes_since_pa` = count of subsequent commits in `metrics/change-events.jsonl` touching any surface in `affected_surfaces`.
   - `baseline_escape_rate` = empirical pre-PA escape rate on that surface (explicitly displayed as `pre_pa_escapes / pre_pa_commits`).
   - `est_escapes_avoided = baseline_escape_rate * changes_since_pa`.
   - `est_rework_minutes_saved = est_escapes_avoided * (prod_fix_minutes - local_catch_minutes)`.
4. All formulas, numerators, denominators, and benchmark assumptions (`45m` production hotfix vs. `5m` local catch) are rendered transparently in the Observatory ROI panel.

## 3. Clean-Room Module Contract: `scripts/check_commit_msg.py` (`regen_tier: "clean_room_ready"`)

> Added via CAPA remediation after Wave 1 of [`experiments/clean-room-regen-plan.md`](../../experiments/clean-room-regen-plan.md) (`UGT-TRV-028` / `ADR-0019` / `REQ-035`) revealed that durable specs omitted exact `DRIFT_OR_FIX_RE` keywords and `CI_RUN_RE` digit thresholds, causing blinded regenerations to miss 7 drift keywords and diverge on short `run <N>` / `dry-run` strings.

- **Public API:**
  - `DRIFT_OR_FIX_RE`: compiled `re.Pattern[str]` (case-insensitive, whole-word) imported by both `check_commit_msg.py` and `guard_commit.py`.
  - `validate_commit_message(message: str) -> str | None`: returns `None` when valid, or a non-empty descriptive error string when invalid.
  - `main() -> int`: CLI accepting exactly 1 positional argument (`<commit-msg-file>`). Exit `0` (valid), `1` (validation failure, reason printed to `stderr`), `2` (usage error when `len(sys.argv) != 2` or path is not an existing regular file / unreadable). Must run on **Python 3.12** (do not pass `newline=` to `Path.read_text()`, which was added in Python 3.13; use `path.read_text(encoding="utf-8")` or `open(path, encoding="utf-8", newline="")`).
- **Normalization & Comment Stripping:**
  1. Split input lines handling `\n`, `\r\n`, and `\r` (`splitlines()`), trim trailing whitespace on each line (`rstrip()`), and drop any line whose left-stripped text begins with `#`.
  2. Drop leading blank lines. If no lines remain, reject with a message noting the commit message is empty.
- **Rule 5 — Subject, Separator, and Body:**
  1. `subject = lines[0].strip()`. If `len(subject) < 15`, reject with an error containing `"subject"` and `15` (and the actual length).
  2. `rest = lines[1:]`. If `rest` is non-empty and `rest[0].strip()` is non-empty, reject for missing blank line separating subject from body.
  3. `body_text = "\n".join(rest).strip()`. If `len(body_text) < 30`, reject with an error containing `"body"` and `30` (and the actual length).
  4. Construct `full_text = f"{subject}\n{body_text}"`.
  5. Do **not** exempt `Merge`, `Revert`, `fixup!`, or `squash!` commits (fail-closed parity).
- **Rule 3.7 / `UGT-TRV-020` — CI Run Reference Requires `UGT-TRV-XXX` (No Waiver Bypass):**
  - `CI_RUN_RE` (case-insensitive): matches `\bCI\s+run\s+\d{6,}`, `\bactions/runs/\d+`, or `\brun\s+\d{6,}` anywhere in `full_text`.
  - Must **not** trigger on `< 6` digits (e.g., `run 12 tests`, `dry-run 12345`, `run 12345`) or bare `actions/runs` without trailing `/<digits>`.
  - When `CI_RUN_RE` matches, `full_text` MUST contain case-sensitive `UGT-TRV-\d{3,}`. Tags `[chore]` and `[no-ugt]` do **not** bypass this rule.
- **Rule 3.7 / `UGT-TRV-018` — Drift/Fix/Sync Subject Requires `UGT-TRV-XXX` or Waiver:**
  - `DRIFT_OR_FIX_RE` (case-insensitive, whole-word `\b...\b`) matches **exact vocabulary** on `subject` only: `fix`, `fixes`, `fixed`, `drift`, `gap`, `stale`, `bug`, `regress`, `regression`, `escape`, `escaped`, `omit`, `omitted`, `missed`, `sync`.
  - When `DRIFT_OR_FIX_RE` matches `subject`, `full_text` MUST match case-insensitive `(UGT-TRV-\d{3,}|\[(no-ugt|chore)\])`.
  - Placeholder text such as `UGT-TRV-XXX` does **not** satisfy the citation requirement.
- **Verifying Oracles:** [`tests/exp_b_boundary_exhaustion.py`](../../tests/exp_b_boundary_exhaustion.py), [`tests/exp_d_contract_gaming_redteam.py`](../../tests/exp_d_contract_gaming_redteam.py), AST-based [`tests/exp_e_mutation_testing.py`](../../tests/exp_e_mutation_testing.py), and the held-out behavioral probe suite.

## 4. Clean-Room Module Contract: `scripts/session_context.py` (`regen_tier: "clean_room_ready"`)

> Added via CAPA remediation after Wave 1 of Pilot #2 (`UGT-TRV-029` / `ADR-0020` / `REQ-036`) revealed that durable specs omitted the Antigravity/Copilot JSON output envelopes, process-`cwd` shallow-repo detection semantics, shallow warning placement, and ASCII-safe JSON serialization (`ensure_ascii=True`), causing Wave 1 Run 1 to score `9/14` (guessing `hookSpecificOutput`, appending warning, crashing with `UnicodeEncodeError` under `LC_ALL=C`) and Wave 1 Run 2 to score `10/14` (guessing `hookSpecificOutput`, checking script parent instead of process `cwd`).

- **Public Interface & CLI:**
  - Python 3.12 standard library only, zero external dependencies.
  - Hook invocations:
    - Antigravity (`.agents/hooks.json`, `SessionStart`, timeout 10s): `python3 ../scripts/session_context.py --agent antigravity`
    - GitHub Copilot (`.github/hooks/tryavarta-hooks.json`, `sessionStart`, timeoutSec 10): `python3 scripts/session_context.py --agent copilot`
  - Uses `argparse` requiring `--agent` with choices `("antigravity", "copilot")`. Missing or invalid `--agent` MUST exit `2`.
  - Reads and drains `stdin` unconditionally (ignoring empty, non-JSON, or arbitrary payloads without error) and exits `0` on success. Do not fail on missing/nonexistent payload fields such as `cwd`.
- **JSON Output Envelopes (ASCII-Safe):**
  - Serialize output to `stdout` using `json.dumps(...)` with default `ensure_ascii=True` so non-ASCII characters (e.g., `Tryāvarta`) never raise `UnicodeEncodeError` under `LC_ALL=C` / ASCII stdout locales.
  - `--agent antigravity` MUST emit exact shape:
    `{"injectSteps": [{"systemMessage": {"systemMessage": "<msg>"}}]}`
  - `--agent copilot` MUST emit exact shape:
    `{"additionalContext": "<msg>"}`
- **Shallow-Repository Guard (`_is_shallow_repo()`, `UGT-TRV-006`):**
  - Runs `git rev-parse --is-shallow-repository` in the **process current working directory** (`cwd` NOT overridden to `Path(__file__).parent.parent`, so callers and isolated test repos control target repo via `cwd`).
  - Returns `True` **only** when the command succeeds (`returncode == 0`) and trimmed stdout equals `"true"`. On any non-zero exit, missing `git` binary, `OSError`, or subprocess error/timeout, fail gracefully and return `False` (script still exits `0` with valid JSON and no shallow warning).
  - When `True`, **prepend** a shallow-clone warning containing `"WARNING"`, `"shallow"`, and `"git fetch --unshallow --tags origin"` **before** the main `"Tryāvarta ..."` reminder message. When `False`, omit any `"WARNING"` / shallow-clone prefix.
- **Required Dogfooding Reminder Markers (`agents.md`):**
  - The main message MUST contain `"Tryāvarta"` and cover all 6 rules with these exact literal markers:
    1. `transcripts/sessions/`, `transcripts/index.jsonl`, `capture_transcript.py`
    2. `adrs/ADR-XXXX`
    3. `ugt/ledger.jsonl`, `honest_absence_flag`, `attestation_ref`
    4. `build_world_graph.py --write`, `verify_repo.py`
    5. `--no-verify`, `checkout@v7`
    6. `git fetch --unshallow --tags origin`, `git fetch --tags origin`, `--check-remote-tags`, `UGT-TRV-006`, `UGT-TRV-014`
- **Verifying Oracle:** [`tests/exp_k_session_context_contract.py`](../../tests/exp_k_session_context_contract.py) (`14/14` subprocess CLI checks including `cwd`-scoped git shim, missing/error `git`, and `LC_ALL=C` / ASCII locale safety).
- **Optional WIP Handoff Surfacing (`ADR-0022` Accepted / `REQ-042`):** When `Path.cwd() / "handoff" / "active.jsonl"` exists and parses cleanly, prepend a concise `ACTIVE WIP HANDOFFS (...)` summary for non-`done` records (`CLAIMABLE NOW`, `CLAIMABLE NOW (expired lease)`, `CLAIMED by ...`, `BLOCKED`) **after** any shallow `WARNING:` and **before** `"Tryāvarta ..."`. Missing or malformed files emit no banner and exit `0`, keeping `exp_k` `14/14` unchanged. Verified by [`tests/exp_m_handoff_contract.py`](../../tests/exp_m_handoff_contract.py).
