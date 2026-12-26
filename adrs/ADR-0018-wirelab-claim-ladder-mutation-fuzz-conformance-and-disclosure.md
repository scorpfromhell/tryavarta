# ADR-0018: Claim-Level Evidence Ladder, Mutation Testing, Cross-Runtime Differential Fuzzing, Conformance Kit, and Embargoed-Finding Policy

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-26-001`
- **Related UGTs:** `UGT-TRV-027`
- **Governed Artifacts:** `SECURITY.md`, `agents.md`, `schemas/ugt-record.schema.json`, `schemas/rtm-entry.schema.json`, `scripts/verify_repo.py`, `scripts/guard_commit.py`, `scripts/check_commit_msg.py`, `docs/dashboard.html`, `docs/enterprise_verification_engineering.html`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `README.md`, `tests/exp_e_mutation_testing.py`, `tests/exp_f_cross_runtime_fuzz.py`, `tests/exp_g_evidence_freshness.py`, `conformance/README.md`, `conformance/run_conformance.py`, `tests/exp_i_concurrency_model.py`

## Context and Problem Statement

David Fowler's public [`wirelab`](https://github.com/davidfowl/wirelab) repository (clean-room pattern study only — `wirelab` declares no OSS license and explicitly states it is not accepting contributions) demonstrated five verification-engineering gaps beyond Tryāvarta `v0.0.4` (`ADR-0017`):

1. **No Systematic Mutation Testing:** Hand-picked repo mutations (`exp_a`) do not measure surviving mutants across `scripts/guard_commit.py` and `scripts/check_commit_msg.py` (analogous to `wirelab/evidence/mutate.py`).
2. **No True Cross-Runtime Differential / Seeded Fuzzing:** `exp_c` checks a Python mirror helper rather than extracting and executing the actual `docs/dashboard.html` JavaScript functions (`isDefectUgt`, `isDirectSqlPrompt`, `computeRoiMetrics`) against Python and Lean 4 across seeded randomized inputs.
3. **No Claim-Level Evidence Ladder or PA Freshness (`Oracle Rot`):** `ugt/ledger.jsonl` records `status: "promoted"` + `VoE: "verified"` without distinguishing `specified` vs. `tested` vs. `model_checked` vs. `proved` vs. `connected` vs. `independently_verified`, and without pinning `preventive_check_sha256` to detect silently weakened Preventive Actions over time.
4. **No Portable Conformance Kit for External Adopters:** Teams following `docs/agent-implementation-guide.md` lack a standalone zero-dependency harness with discriminating positive and negative controls to confirm their own hooks, schemas, and verifier actually fire for the right reason.
5. **No Embargoed-Finding Boundary or Concurrent-State Model:** `agents.md` Rule 3.7 instructs agents to log *every* discovered gap immediately in public `ugt/ledger.jsonl`, with no private-disclosure stop rule (`SECURITY.md`) and no bounded concurrency model checking multi-agent `reopen-in-place` / `sibling-upsert` / `waiver-expiry` / `concurrent-push` races.

## Decision Drivers

* **Clean-room adaptation:** Re-implement verification patterns independently in Python/JS/Lean without copying `wirelab` source code (no license declared on `davidfowl/wirelab`).
* **Shadow-Mode + HITL discipline:** Introduce optional schema fields and run Experiments E–I in Shadow Mode first (`ADR-0018` `Proposed`, `UGT-TRV-027` `shadow_trial`, `honest_absence_flag: true`), remediate real findings via CAPA, and graduate verified checks in Pass 2.
* **Zero-external-dependency compatibility:** Keep `scripts/verify_repo.py` and `conformance/run_conformance.py` pure Python stdlib (+ Node.js / Lean `4.37.1` already in CI).

## Considered Options

1. **Adopt the full pack (Experiments E–I) clean-room via Shadow Mode first: mutation testing, cross-runtime JS/Python/Lean differential fuzzing, 7-level claim ladder + PA SHA-256 freshness, portable `conformance/` kit, `SECURITY.md` embargoed-finding policy + multi-agent lease protocol + bounded concurrency model — Chosen**
2. **Adopt only documentation updates (`SECURITY.md` + Appendix B2 `wirelab` entry) without executable experiments**
3. **Skip clean-room adaptation because `wirelab` is not accepting external contributions**

## Decision Outcome

Chosen option: **"Adopt the full pack (Experiments E–I) clean-room via Shadow Mode first"**, because each experiment targets a concrete open gap in Tryāvarta (including Open Question #5 oracle rot and `UGT-TRV-011` concurrent-session races) using only existing toolchain dependencies.

### Consequences

* **Good:** Surfaces real surviving mutants, JS-vs-Python-vs-Lean drift, stale PA hashes, external-adopter conformance gaps, and concurrent-agent race conditions before they escape into production.
* **Neutral / Trade-off:** `ADR-0018` stays `Proposed` and `UGT-TRV-027` stays `shadow_trial` (`honest_absence_flag: true`) until Shadow-Mode results are reviewed, real bugs/survivors are remediated, and CI confirms green.
* **Bad / Follow-up:** Mutation testing can be slow if unbounded; keep `exp_e` targeted, deterministic, and fast enough for CI.

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py), [`tests/exp_e_mutation_testing.py`](../tests/exp_e_mutation_testing.py), [`tests/exp_f_cross_runtime_fuzz.py`](../tests/exp_f_cross_runtime_fuzz.py), [`tests/exp_g_evidence_freshness.py`](../tests/exp_g_evidence_freshness.py), [`conformance/run_conformance.py`](../conformance/run_conformance.py), [`tests/exp_i_concurrency_model.py`](../tests/exp_i_concurrency_model.py), `REQ-026`..`REQ-030`, `TC-026`..`TC-030`.
* **CI Evidence:** Verified green in GitHub Actions run [`51897700782`](https://github.com/scorpfromhell/tryavarta/actions/runs/51897700782) on commit `c1267e04f626175a818459a05585d044e040d45b244fc3b538a06b3967ca8b1c`: `exp_e` `24/24` killed (`M08` oracle masking fixed), `exp_f` `4,000` UGT + `4,000` SQL + `30` ROI batches (`0` mismatches, negative control `490` diffs), `exp_g` claim ladder + SHA-256 freshness (`verify_repo.py` native + negative control caught), `conformance/run_conformance.py` (`0` violations, `4/4` controls), and `exp_i` (`51` reachable states, `0` violations after fixing waiver-expiry-after-promotion, `4/4` mutants caught).
