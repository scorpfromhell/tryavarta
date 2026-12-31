# Clean-Room Adoption Spec — Tryāvarta Dogfooding Setup

> **For humans & coding agents alike:** Read this 2-minute contract, or paste the prompt in **§5** into *any* coding agent inside *any* repo (Python, TypeScript, Go, Rust, C#, Java, Shell) — zero copied files required.  
> **Check conformance (polyglot):**
> ```bash
> python3 /path/to/tryavarta/conformance/run_conformance.py --repo /path/to/your-repo --strict
> # Optional custom verifier path: --verifier-path cmd/verify/main.go
> ```

---

## 1. Minimum Viable File Contract (8 Artifacts)

| Path | Role |
| :--- | :--- |
| `agents.md` | Lowercase repo contract (avoid `AGENTS.md` collisions on macOS/Windows). States: no `--no-verify`, honest absence, Intent-First specs, `Expires: YYYY-MM-DDTHH:MMZ` multi-agent leases (or optional `handoff/active.jsonl`), and `git fetch --tags origin` before reading release tags. |
| `SECURITY.md` | Embargoed-finding stop rule **overriding** immediate public gap logging for undisclosed security vulnerabilities. |
| `schemas/ugt-record.schema.json` | Machine-readable schema for UGT records (Draft 2020-12 recommended). |
| `ugt/ledger.jsonl` | Append-only gap & Intent-First ledger with `signal_source` isolation, CAPA fields, and append-only `capa_history`. |
| `world-graph/rtm.jsonl` | Requirement Traceability Matrix linking `REQ-*` → code/specs → ADRs/UGTs → verifying checks. |
| `adrs/index.jsonl` | 1:1 SHA-256 index of Architecture Decision Records (`accepted` ADRs immutable). |
| `transcripts/index.jsonl` | Session-log index with honest `capture_mode` (`native_runtime_jsonl`, `in_session_verbatim`, or `in_session_summary`) and secret scanning. |
| **Shared verifier** | One deterministic command run identically in local hooks (`pre-commit` + optional `pre-push`, e.g., `.githooks/pre-push`) and CI (auto-detected: `scripts/verify_repo.py`, `scripts/verify.sh`, `verify.ts`, `verify.mjs`, `verify.go`, `verify.rs`, `verify.ps1`, `Makefile`, or pass `--verifier-path`). Zero LLM-as-a-Judge promotion authority. |

---

## 2. Six Normative Invariants (Language-Agnostic)

1. **Honest Absence:** Open/unverified UGT records MUST set `"honest_absence_flag": true` and `"attestation_ref": null`. Promoted records MUST set `"honest_absence_flag": false` and a real verifiable `"attestation_ref"` (e.g., `"git:commit:sha256:<64-hex>"`). Never fabricate receipts.
2. **CAPA Closure & `capa_history`:** No UGT record may set `"status": "promoted"` unless `capa.verification_of_effectiveness.status == "verified"` with a non-empty `evidence_ref`. Reopening a promoted record updates it in place (no duplicate sibling IDs) **and** appends the prior cycle to `capa_history` before overwriting `capa`.
3. **Defect Metric Isolation (`signal_source`):** Compute DRE %, Leakage %, and Repeat-Defect Rate **only** over `internal_defect` and `security_vulnerability` — never `business_enhancement`, `infra_change`, `external_inspiration`, or `red_team_experiment`.
4. **Honest Transcript Provenance:** Never mark summarized assistant responses `verbatim: true`. Without native logs, use `capture_mode: "in_session_summary"`, `verbatim_scope: "user_verbatim_assistant_summary"`, and `native_transcript_available: false`.
5. **Claim Ladder & Oracle-Rot Detection:** Label promoted items honestly with `claim_level` (`specified` → `implemented` → `tested` → `model_checked` → `proved` → `connected` → `independently_verified`), explicit `remaining_assumptions`, and SHA-256 `evidence_hashes` so even a 1-line check edit fails CI.
6. **Intent–Spec–Code–Graph Sync (Anti-Drift):** Write `REQ-*` (`proposed`) and/or `ADR-*` **before** editing code or schemas. Enforce a CI **Spec-Sync Gate** rejecting code/schema PRs that omit `specs/`, `adrs/`, or `world-graph/rtm.jsonl` updates (forbidding `[chore]`/`[no-spec]` waivers on `schemas/`). Validate that every `rtm.jsonl` `implementing_artifacts` path, `adr_ids`, and `ugt_ids` link resolves cleanly — and treat any compiled graph (`world-graph/graph.json`) as a **zero-drift generated artifact**, never hand-edited.

---

## 3. Minimal JSONL Starter Shapes (1 Line Per Entry)

**`ugt/ledger.jsonl`** *(includes optional `capa_history` shape for reopened items)*:
```json
{"id":"UGT-001","status":"shadow_trial","signal_source":"external_inspiration","honest_absence_flag":true,"attestation_ref":null,"claim_level":"specified","remaining_assumptions":["Bootstrap pending CI."],"evidence_hashes":{"scripts/verify.sh":"<64-hex-sha256>"},"capa":{"rca":{"proximate_trigger":"Bootstrap","systemic_root_cause":"No shared gate","escaped_gate":"none","error_layer":"process_governance"},"corrective_action":"Add verifier","preventive_action":"Run verifier in CI","verification_of_effectiveness":{"status":"pending","evidence_ref":null}},"capa_history":[]}
```

**`world-graph/rtm.jsonl`:**
```json
{"id":"REQ-001","title":"Run deterministic verifier in CI","status":"partial","lifecycle_state":"proposed","claim_level":"specified","remaining_assumptions":["CI wiring pending."],"implementing_artifacts":["scripts/verify.sh"],"adr_ids":["ADR-0001"],"ugt_ids":["UGT-001"],"verifying_checks":["ci:verify"]}
```

**`adrs/index.jsonl`:**
```json
{"id":"ADR-0001","title":"Adopt Three-Loop verification","status":"proposed","file":"adrs/ADR-0001-three-loop.md","file_sha256":"<64-hex-sha256>"}
```

**`transcripts/index.jsonl`:**
```json
{"session_id":"TRN-2026-01-01-001","capture_mode":"in_session_summary","verbatim_scope":"user_verbatim_assistant_summary","native_transcript_available":false,"status":"completed"}
```

---

## 4. Six Discriminating Controls (Verified 6/6 by `run_conformance.py`)

Run these against mutated temp copies (never your live repo) to prove your verifier fails for the **right reason**:

1. **Positive baseline:** Valid polyglot repo (even with non-Python `scripts/verify.sh`) passes cleanly.
2. **Forged honest absence:** `promoted` UGT with `honest_absence_flag: true` MUST fail.
3. **Unverified promotion:** `promoted` UGT with `verification_of_effectiveness.status: "pending"` MUST fail.
4. **Transcript honesty lie:** `in_session_summary` claiming `native_transcript_available: true` MUST fail.
5. **Oracle rot (`evidence_hashes`):** 1-line edit to a check file pinned in `evidence_hashes` MUST fail.
6. **Dangling RTM link:** `world-graph/rtm.jsonl` referencing a missing `implementing_artifacts` path MUST fail.

*(Tier 2 upgrades once Tier 1 is green: targeted mutation testing on your commit/policy guard, cross-runtime differential fuzzing if logic spans 2+ languages, and a bounded concurrency check on leases/waivers.)*

*(Tier 3 — Selective Clean-Room Regeneration, optional: inspired by [`scorpfromhell/SDD`](https://github.com/scorpfromhell/SDD) and empirically validated in [`experiments/clean-room-regen-plan.md`](../experiments/clean-room-regen-plan.md) / `ADR-0019` / `UGT-TRV-028`. Tag small pure-logic modules `regen_tier: "clean_room_ready"` in `world-graph/rtm.jsonl`, specify exact regex/boundary/CLI/runtime-version contracts in durable specs + `capa_history`, test via **subprocess CLI on the exact target runtime version** (catching runtime-only bugs such as Python 3.13's `Path.read_text(newline=)` on 3.12) plus AST-based mutation testing instead of snippet matching, block silent `evidence_hashes` re-pinning on promoted records without `capa_history`, and triage regeneration failures as spec/oracle gaps before regenerating. For neurosymbolic agent boundaries inspired by [`cognition` (`arXiv:2612.15388`)](https://arxiv.org/abs/2612.15388) (`ADR-0021` Accepted, CI run `52000138533`), constrain LLM I/O to typed transduction with `⊥` abstention, use hashable `(F-, F+)` snapshot diffs, isolate blind child `in_o` allow-lists, classify `capa.rca.error_layer`, enforce `--strict-exact` pre-commit metric parity plus real `capa`/`capa_history` mutation on drift/fix commits, and track `review_load` / `leaks` / `over_blocks` on cross-artifact trap fixtures. For multi-agent quota/limit resilience (`ADR-0022` Accepted / `UGT-TRV-031`, CI run `52469357997`), maintain an optional `handoff/active.jsonl` lease ledger with UTC expiry takeover (`scripts/handoff.py`) and cwd-scoped `SessionStart` surfacing (`scripts/session_context.py`).)*

*(Project-Reality Right-Sizing — `ADR-0029`: keep Lean 4 proofs strictly inside C1–C2 policy cores and verification control planes. For **Greenfield**, **Brownfield**, **SaaS customizations**, and **cross-system integrations**, answer two Intent-First questions before coding — (1) what state lives outside Git (`0`/`1+`/`∞`)? (2) which boundary labels are pinned externally vs. free to refactor? — and apply four lightweight Verification Loop habits: external-state budget, pinned-boundary split, finite replayable failing witnesses, and short multi-step sequence tests. Skip Lean 4 for SaaS UI/metadata administration.)*

---

## 5. Standalone Coding-Agent Bootstrap Prompt (Any Agent, Any Stack)

Copy and paste this single block into Claude Code, GitHub Copilot, Codex, Cursor, or Antigravity inside **your own repository**:

```text
Implement a clean-room version of the Tryāvarta Three-Loop dogfooding setup in this repo:
1. Fetch and read https://raw.githubusercontent.com/scorpfromhell/tryavarta/main/conformance/CLEAN_ROOM_SPEC.md
   (optional deeper blueprint: https://raw.githubusercontent.com/scorpfromhell/tryavarta/main/docs/agent-implementation-guide.md)
   as a behavioral contract only — write idiomatic code for our stack (no copied files).
2. Create the 8 minimal artifacts: lowercase agents.md (no --no-verify, honest absence, Intent-First specs,
   multi-agent Expires: UTC leases or optional handoff/active.jsonl, git fetch --tags origin before release checks),
   SECURITY.md (embargoed-finding stop rule overriding public UGT logging), schemas/ugt-record.schema.json,
   ugt/ledger.jsonl (signal_source DRE isolation, CAPA with optional error_layer, append-only capa_history),
   world-graph/rtm.jsonl, adrs/index.jsonl, transcripts/index.jsonl (honest capture_mode/verbatim_scope), and ONE shared
   verifier matching our stack (e.g., scripts/verify_repo.py, scripts/verify.sh, scripts/verify.ts, scripts/verify.go,
   scripts/verify.rs, or Makefile) wired into pre-commit/pre-push hooks.
3. Enforce all 6 invariants from §2 (including a CI Spec-Sync Gate blocking [chore]/[no-spec] waivers on schemas/
   and validating RTM links) and prove your verifier passes §4's 6 controls (including oracle rot and dangling RTM).
4. Wire the verifier as a required PR check in CI, run it locally, and cite exact output. If available, also run:
   python3 /path/to/tryavarta/conformance/run_conformance.py --repo . --verifier-path <your-verifier> --strict
   Never fabricate receipts, hashes, or passing checks.
```
