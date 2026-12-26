# Clean-Room Adoption Spec — Tryāvarta Dogfooding Setup

> **Purpose:** Everything a team or coding agent needs to implement a **clean-room** version of Tryāvarta's Three-Loop dogfooding setup in *any* repository (Python, TypeScript, Go, Rust, C#, Java, etc.) in ~10 minutes — without copying Tryāvarta's scripts.  
> **Verify any implementation:** Run [`run_conformance.py`](run_conformance.py) from this directory against your own repo:
> ```bash
> python3 /path/to/tryavarta/conformance/run_conformance.py --repo /path/to/your-repo --strict
> ```

---

## 1. Minimum Viable File Contract (8 Files)

Every conformant repo provides these 8 repo-relative artifacts (using whatever language/CI fits your stack):

| Path | Role |
| :--- | :--- |
| `agents.md` | Lowercase repository contract (avoid colliding `AGENTS.md` on macOS/Windows). Declares: no `--no-verify`, honest absence, Intent-First specs, and multi-agent lease expiry (`Expires: YYYY-MM-DDTHH:MMZ`). |
| `SECURITY.md` | Embargoed-finding stop rule **overriding** immediate public gap logging when a finding is an undisclosed security vulnerability. |
| `schemas/ugt-record.schema.json` | Machine-readable schema defining UGT records (Draft 2020-12 recommended). |
| `ugt/ledger.jsonl` | Append-only gap & Intent-First tracker with `signal_source` isolation (`internal_defect`, `security_vulnerability` vs. non-defect streams) and CAPA fields. |
| `world-graph/rtm.jsonl` | Requirement Traceability Matrix linking `REQ-*` IDs → code/specs → ADRs/UGTs → verifying checks. |
| `adrs/index.jsonl` | 1:1 SHA-256 index of Architecture Decision Records (`accepted` ADRs immutable). |
| `transcripts/index.jsonl` | Index of session logs with honest `capture_mode` (`native_runtime_jsonl`, `in_session_verbatim`, or `in_session_summary`) and secret scanning. |
| `scripts/verify_repo.py` | Single shared verifier run identically in local hooks and CI (fail closed, zero LLM-as-a-Judge promotion authority). |

---

## 2. Normative Invariants (Language-Agnostic)

Re-implement these 5 invariants in your own verifier:

1. **Honest Absence:** Open/unverified UGT records MUST set `"honest_absence_flag": true` and `"attestation_ref": null`. Promoted records MUST set `"honest_absence_flag": false` and a real, verifiable `"attestation_ref"` (e.g., `"git:commit:sha256:<64-hex>"` or your VCS/CI URI). Never fabricate receipts.
2. **CAPA Closure Gate & Reopen History:** No UGT record may set `"status": "promoted"` unless `capa.verification_of_effectiveness.status == "verified"` with a non-empty `evidence_ref`. Reopening a promoted record for the same root cause updates it in place (no duplicate sibling IDs) **and** appends the prior cycle (RCA/CA/PA/VoE/`attestation_ref`/`reopened_reason`) to `capa_history` before overwriting `capa`.
3. **Defect Metric Isolation (`signal_source`):** Compute DRE %, Production Leakage %, and Repeat-Defect Rate **only** over `internal_defect` and `security_vulnerability` records — never let `business_enhancement`, `infra_change`, `external_inspiration`, or `red_team_experiment` entries distort defect metrics.
4. **Honest Transcript Provenance:** Never label summarized assistant responses `verbatim: true`. If native runtime logs are unavailable, use `capture_mode: "in_session_summary"`, `verbatim_scope: "user_verbatim_assistant_summary"`, and `native_transcript_available: false`.
5. **Claim Ladder & Oracle-Rot Detection (Optional, Recommended):** Annotate promoted records with an honest `claim_level` (`specified` → `implemented` → `tested` → `model_checked` → `proved` → `connected` → `independently_verified`), explicit `remaining_assumptions`, and SHA-256 `evidence_hashes` for your preventive checks so silent 1-line test weakening fails CI.

---

## 3. Minimal JSONL Starter Shapes (Examples Only)

**`ugt/ledger.jsonl` (1 line per record):**
```json
{"id":"UGT-001","status":"shadow_trial","signal_source":"external_inspiration","honest_absence_flag":true,"attestation_ref":null,"claim_level":"specified","remaining_assumptions":["Initial bootstrap; CI run pending."],"capa":{"rca":{"proximate_trigger":"Bootstrap","systemic_root_cause":"No deterministic agent gate","escaped_gate":"none"},"corrective_action":"Add verifier","preventive_action":"Run verifier in CI","verification_of_effectiveness":{"status":"pending","evidence_ref":null}}}
```

**`transcripts/index.jsonl` (1 line per session):**
```json
{"session_id":"TRN-2026-01-01-001","capture_mode":"in_session_summary","verbatim_scope":"user_verbatim_assistant_summary","native_transcript_available":false,"status":"completed"}
```

---

## 4. Required Discriminating Negative Controls

Before trusting your verifier, prove it **fails for the right reason** on mutated temp copies (never mutate your live repo):

1. **Forged Honest Absence:** A `promoted` UGT record with `honest_absence_flag: true` MUST fail.
2. **Unverified Promotion:** A `promoted` UGT record with `verification_of_effectiveness.status: "pending"` MUST fail.
3. **Transcript Honesty Lie:** An `in_session_summary` entry claiming `native_transcript_available: true` MUST fail.
4. **Silent PA Weakening (Oracle Rot):** Editing 1 byte of a check file pinned in `evidence_hashes` MUST fail.

*(Recommended Tier 2 upgrades once Tier 1 is green in CI: targeted mutation testing on your guard script, cross-runtime differential fuzzing if policy logic spans 2+ languages, and a bounded concurrency check on your lease/waiver rules.)*

---

## 5. Copy-Paste Coding-Agent Bootstrap Prompt

Paste this directly into Claude Code, GitHub Copilot, Codex, Cursor, or Antigravity inside **your own repository**:

```text
Implement a clean-room version of the Tryāvarta Three-Loop dogfooding setup in this repo:
1. Read this spec (or docs/agent-implementation-guide.md) as a behavioral contract only — write idiomatic code for our stack (no copied files).
2. Create the 8 minimal artifacts: lowercase agents.md (no --no-verify, honest absence, Intent-First specs, multi-agent Expires: UTC leases), SECURITY.md (embargoed-finding stop rule overriding public UGT logging), schemas/ugt-record.schema.json, ugt/ledger.jsonl (with signal_source DRE isolation and CAPA), world-graph/rtm.jsonl, adrs/index.jsonl, transcripts/index.jsonl (honest capture_mode/verbatim_scope), and scripts/verify_repo.py (or our stack's equivalent wired identically into local hooks and CI).
3. Add discriminating negative controls proving your verifier rejects: (a) promoted UGT with honest_absence_flag=true, (b) promoted UGT with pending VoE, (c) in_session_summary claiming native_transcript_available=true, and (d) a 1-line edit to any pinned evidence_hashes check.
4. Wire the verifier as a required CI check on PRs, run it locally, and cite exact output. Never fabricate receipts, hashes, or passing checks.
```
