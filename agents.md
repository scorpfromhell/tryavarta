# agents.md — Tryāvarta Dogfooding Contract

This file is the repository-local **App World Graph** and operating contract for AI coding agents (Antigravity, GitHub Copilot, and any other Inner Loop agent) working in `scorpfromhell/tryavarta`.

> **Trust boundary:** Everything produced in the Inner Loop (local edits, agent claims, hook outputs) is *untrusted claimant work*. Only the isolated Middle Loop runner ([`.github/workflows/verify.yml`](.github/workflows/verify.yml)) validates promotion readiness.

---

## Repository Map (Single Source of Truth)

| Path | Role |
| :--- | :--- |
| [`README.md`](README.md) | Public RFD entry point, repository structure, and dogfooding summary |
| [`docs/enterprise_verification_engineering.html`](docs/enterprise_verification_engineering.html) | Interactive RFD technical explainer (vendor-agnostic) |
| [`schemas/ugt-record.schema.json`](schemas/ugt-record.schema.json) | Normative Draft 2020-12 JSON Schema for UGT records |
| [`examples/sample_ugt.json`](examples/sample_ugt.json) | Illustrative 7-category sample records (JSON array) |
| [`examples/sample_ugt.jsonl`](examples/sample_ugt.jsonl) | Exact JSONL mirror of `sample_ugt.json` |
| [`ugt/ledger.jsonl`](ugt/ledger.jsonl) | **Live dogfooding UGT ledger** tracking real gaps in this repository |
| [`scripts/verify_repo.py`](scripts/verify_repo.py) | Shared deterministic verifier run locally, by hooks, and in CI |
| [`scripts/check_commit_msg.py`](scripts/check_commit_msg.py) | Detailed commit-message validator |
| [`scripts/guard_commit.py`](scripts/guard_commit.py) | `PreToolUse` / `preToolUse` commit guard (Antigravity & GitHub Copilot) |
| [`scripts/session_context.py`](scripts/session_context.py) | `SessionStart` / `sessionStart` dogfooding context emitter |
| [`.agents/hooks.json`](.agents/hooks.json) | Antigravity lifecycle hooks (`SessionStart`, `PreToolUse`) |
| [`.github/hooks/tryavarta-hooks.json`](.github/hooks/tryavarta-hooks.json) | GitHub Copilot lifecycle hooks (`sessionStart`, `preToolUse`) |
| [`.github/copilot-instructions.md`](.github/copilot-instructions.md) | GitHub Copilot repository instruction bridge to this file |
| [`.githooks/commit-msg`](.githooks/commit-msg) | Optional Git `commit-msg` hook (`git config core.hooksPath .githooks`) |
| [`.github/workflows/verify.yml`](.github/workflows/verify.yml) | Middle Loop CI gate (`--require-jsonschema`) |
| [`.github/workflows/pages.yml`](.github/workflows/pages.yml) | GitHub Pages deployment for the explainer |

---

## Mandatory Dogfooding Rules

### 1. Verify Deterministically — Never Overclaim
- Run `python3 scripts/verify_repo.py` before committing and before reporting checks as passing.
- Never claim CI, tests, or schema checks passed without actually running them and citing the output.
- Never bypass checks with `git commit --no-verify` / `-n` (enforced by [`scripts/guard_commit.py`](scripts/guard_commit.py)).
- Note that CI runs with `--require-jsonschema` (full `Draft202012Validator`); if `jsonschema` is missing locally, say so explicitly instead of claiming full Draft 2020-12 validation ran locally.

### 2. Detailed Commit Messages (Required)
Every commit must contain:
- **Subject line:** Clear imperative summary, **>= 15 characters**.
- **Blank line.**
- **Body:** **>= 30 characters** explaining *what* changed, *why*, *verification performed* (exact commands/results), and any `UGT-TRV-NNN` records upserted or resolved.

Enforced automatically by:
- Antigravity & GitHub Copilot `PreToolUse` / `preToolUse` hooks ([`scripts/guard_commit.py`](scripts/guard_commit.py)) for inline `-m` / `-F` commits.
- Local Git hook (optional one-time opt-in): `git config core.hooksPath .githooks`.

### 3. Upsert Every Discovered Gap into `ugt/ledger.jsonl`
Whenever you encounter a bug, spec drift, CI/infra failure, broken binding, missing documentation, or recurring friction in this repository:
1. Check [`ugt/ledger.jsonl`](ugt/ledger.jsonl) for an existing record covering the same root cause.
2. **Upsert (no duplicate IDs):**
   - If a matching record exists, **update it in place** (e.g., advance `status` from `signal_capture` -> `proposal_review` -> `shadow_trial` -> `promoted`, refine `outer_loop_fix`, or bind the fixing commit's `attestation_ref`).
   - Otherwise, **append a new line** with the next sequential ID (`UGT-TRV-005`, `UGT-TRV-006`, ...) and `app_id: "APP-TRYAVARTA-REPO"`.
3. Use one of the 7 schema categories (`architecture_design_gap`, `ui_design_fidelity_gap`, `data_contract_gap`, `harness_verification_gap`, `pipeline_infra_gap`, `security_compliance_gap`, `brownfield_undocumented_behavior`).
4. **Honest Absence Rule — Never Fabricate Receipts:**
   - If a gap is open or lacks verifiable evidence, set `"honest_absence_flag": true` and `"attestation_ref": null`.
   - When resolved by a real commit in this repo, use `"honest_absence_flag": false` and the real 64-character SHA-256 commit hash: `"git:commit:sha256:<64-hex>"`.
   - Never fabricate `scitt:receipt:...`, `cose:receipt:...`, or `sigstore:bundle:...` URIs unless a real transparency/signing artifact exists.
5. Keep `examples/sample_ugt.json` / `examples/sample_ugt.jsonl` strictly for *illustrative* examples; real repo gaps belong in `ugt/ledger.jsonl`.

### 4. Keep Contracts, Examples, and Explainer in Sync
- Any change to [`schemas/ugt-record.schema.json`](schemas/ugt-record.schema.json) must keep `examples/sample_ugt.json`, `examples/sample_ugt.jsonl`, `ugt/ledger.jsonl`, and `#ugt-jsonl-block` in [`docs/enterprise_verification_engineering.html`](docs/enterprise_verification_engineering.html) valid and aligned.
- Any edit to SVG diagrams in `docs/enterprise_verification_engineering.html` must preserve balanced `<svg>` tags, `svg-clickable` / `node-shape` classes, valid `data-node` keys matching JS `NODES`, and valid `data-copy-target` IDs.
- Keep public explainer, README, and schema language **vendor-agnostic** (avoid hardcoding single-vendor pipelines or proprietary products as mandatory).

### 5. SHA-256 Git Repository Constraint
- `scorpfromhell/tryavarta` uses Git's **SHA-256 object format** (`extensions.objectformat = sha256`, 64-character commit hashes).
- In GitHub Actions workflows, always use Node 24 / SHA-256-capable majors (e.g., `actions/checkout@v7`, `actions/setup-python@v7`, `actions/configure-pages@v6`, `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5`). Never downgrade to `actions/checkout@v4` or assume 40-char commit SHAs.

### 6. Update Documentation Honestly
- If a change alters repository layout, workflows, or what is actually dogfooded, update [`README.md`](README.md) in the same commit.
- Keep the **Honest Scope** note accurate: never list unimplemented capabilities (SCITT log servers, blind mutation testing, KCL policy gates, signed release attestations) as live.

### 7. Anti-Bloat & Scope Guardrails
- Keep changes minimal and RFD-appropriate. Do not introduce heavy dependencies, custom signing infrastructure, or multi-language SDKs until the RFC invariants stabilize.
- Remember: **repo-level hooks are seatbelts, not locks.** Agents can inspect or edit hook files; real enforcement relies on protected CI (`verify.yml`) and human review on PRs.

---

## Local Opt-In Setup

```bash
# Enable shared Git commit-msg hook (optional, recommended for local humans & agents)
git config core.hooksPath .githooks

# Run the exact verification suite (install jsonschema for full Draft 2020-12 parity with CI)
python3 scripts/verify_repo.py
```
