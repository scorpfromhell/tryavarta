# ADR-0021: Adopt `cognition` (`arXiv:2612.15388`) Neurosymbolic Patterns — Transduction, Snapshots, KADP, Planner, and Cross-Artifact Traps

> Template: **MADR 4.0 Minimal** ([adr.github.io/madr](https://adr.github.io/madr/)) + Tryāvarta World Graph metadata.  
> Accepted ADRs are **immutable**; supersede via a new ADR with `supersedes` / `superseded_by` in [`adrs/index.jsonl`](index.jsonl).

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision Makers:** scorpfromhell, Antigravity
- **Session:** `TRN-2026-12-26-004`
- **Related UGTs:** `UGT-TRV-030`, `UGT-TRV-018`, `UGT-TRV-019`, `UGT-TRV-028`
- **Governed Artifacts:** `schemas/world-graph.schema.json`, `schemas/ugt-record.schema.json`, `scripts/build_world_graph.py`, `scripts/cognition_contracts.py`, `tests/exp_l_cognition_contracts.py`, `docs/dashboard.html`, `docs/enterprise_verification_engineering.html`, `docs/intent_first_development.html`, `docs/rfd-summary.md`, `docs/agent-implementation-guide.md`, `conformance/CLEAN_ROOM_SPEC.md`, `README.md`, `.github/workflows/verify.yml`

## Context and Problem Statement

Tryāvarta originally cited `cognition` (`arXiv:2612.15388v1`, Mohan & Derbinsky, Polycog AI, Dec 2026) as inspiration for its **App World Graph** and `Symbolic[Neural]` Airlock framing, mentioning `cognition (WorldGraph & KADP)` in a single table row of `docs/enterprise_verification_engineering.html` without linking the paper. Beyond the World Graph concept itself, `cognition` defines reusable neurosymbolic mechanisms that directly address open Tryāvarta problems: free-form prompt routing (`UGT-TRV-012`), missing typed edge fields and `(F-, F+)` snapshot deltas (`ADR-0013` follow-up), post-hoc hook guardrails instead of inverted KADP control flow (`P = ∅` gaps and `ρ` tie ambiguity), acyclic clean-room delegation (`in_o` / `out_o` allow-lists for `ADR-0019`/`0020`), BFS unsolvability proofs over World Graph snapshots, cross-artifact "trap" benchmarks with `review_load` / `leaks` / `over_blocks` and Wilson confidence intervals, error-layer attribution (`transduction` vs. `world_graph_linking` vs. `symbolic_rule` vs. `oracle`), and a D1–D4 adoption-archetype component matrix.

Which additional patterns from `arXiv:2612.15388` should Tryāvarta adopt into its RFDs, explainers, schemas, and dogfooding verification suite?

## Decision Drivers

* Keep all new runtime and test code Python 3.12 standard-library only (zero new pip/runtime dependencies).
* Preserve backward compatibility with existing `world-graph/graph.json`, `ugt/ledger.jsonl`, `exp_b`/`exp_e`/`exp_f` (`isDirectSqlPrompt`), and `conformance/run_conformance.py`.
* Maintain Honest Scope: cite `arXiv:2612.15388` empirical findings accurately alongside explicit caveats (3× sequential-transduction latency cost, probabilistic transduction errors, small synthetic 240-word / 50-span packet).
* Separate complementary roles cleanly: `cognition` assumes domain knowledge is authored once by experts; Tryāvarta governs how that knowledge is elicited from intent, verified for completeness, regenerated, and hardened via UGT + CAPA.

## Considered Options

1. **Adopt all seven `cognition` patterns across schemas, stdlib library (`scripts/cognition_contracts.py`), blocking Gate 2B suite (`tests/exp_l_cognition_contracts.py`), Observatory intent wrapper (`classifyDashboardIntent`), and RFD/explainer updates — Chosen**
2. **Documentation-only update adding the `arXiv:2612.15388` link and component matrix without executable contracts**
3. **Import the external `cognition` Python library directly into Tryāvarta's verifier kernel**

## Decision Outcome

Chosen option: **"Option 1 — Adopt all seven patterns as clean stdlib contracts, schema extensions, CI checks, and synced RFD documentation"**, because it preserves Tryāvarta's zero-dependency verification kernel while turning every theoretical insight from `arXiv:2612.15388` into a falsifiable, CI-tested contract.

### Key Elements Adopted

1. **Constrained Language Transduction (`REQ-038`):** `EnumClassifier` (multi-trial majority vote + empirical confidence + `⊥` abstain), `ModelPopulator` (strict typed schema validation rejecting invalid outputs to `⊥`), and `FactDescriber` / `describe_facts`, plus `classifyDashboardIntent()` in `docs/dashboard.html` wrapping `isDirectSqlPrompt()` without breaking existing fuzz/mutation suites.
2. **Hashable World Graph Snapshots, `(F-, F+)` Fact Deltas & Typed Edge Fields (`REQ-037`):** Optional typed `attrs` on `schemas/world-graph.schema.json` edges, canonical ground-atom export (`snapshot_facts()`), content-addressable `snapshot_sha256()`, and `diff_snapshots()` (`--snapshot` / `--diff-rev` in `scripts/build_world_graph.py`).
3. **KADP Control Flow, Acyclic Delegation & Error-Layer Attribution (`REQ-039`):** 5-phase KADP cycle (`Elaborate -> Terminate -> Propose -> Rank -> Apply`) raising `UncoveredStateError` when `P = ∅` and `PolicyTieError` on rank ties; `CompoundOperator` enforcing acyclicity and `in_o` allow-list isolation (blocking `source_code`, `git_history`, `test_source`); optional `error_layer` on `capa.rca` / `capa_history[].rca` in `schemas/ugt-record.schema.json`.
4. **Snapshot BFS Planner & Unsolvability Proofs (`REQ-040`):** `plan_from_snapshot()` over immutable `frozenset` World Graph facts returning either a valid-by-construction action sequence or `UnsolvableResult` proving unreachability when prerequisites (e.g., verified VoE / unexpired waiver) are absent.
5. **Cross-Artifact Trap Benchmark, Multi-Trial Stats, Component Matrix & Citation Sync (`REQ-041`):** 6 cross-artifact traps across 5 repeated trials reporting `mean ± std`, 95% Wilson CI, `leaks`, `over_blocks`, and `review_load`; `arXiv:2612.15388` citation links, Appendix A unification table, Fig. 3 adoption-archetype component matrix, D1–D4 desiderata, and honest caveats across both explainers, `rfd-summary.md`, `README.md`, `agent-implementation-guide.md`, and `CLEAN_ROOM_SPEC.md`.

### Consequences

* **Good:** Grounded, testable neurosymbolic contracts close the gap between prose principles and executable dogfooding checks; `arXiv:2612.15388` is cited accurately across every RFD surface.
* **Neutral / Trade-off:** `world-graph/graph.json` grows modestly due to optional typed `attrs` on attested/addressed/verified edges; `verify.yml` gains one fast stdlib step (`exp_l_cognition_contracts.py --strict`).
* **Bad / Follow-up:** Local/small-model vs. frontier clean-room trials remain future work beyond the stdlib `EnumClassifier` simulation. Mid-PR metrics-drift CI escapes (`51998873960`, `51999026024`) were remediated via reopened `UGT-TRV-018` (Cycle 3: `_ledger_diff_touches_capa()`) and `UGT-TRV-019` (Cycle 2: `--strict-exact` pre-commit metric checks), plus `UGT-TRV-028` `capa_history` re-pin (`exp_d` `17/17`).

## Confirmation

* **Verifying Oracle(s):** [`scripts/verify_repo.py`](../scripts/verify_repo.py) (`--require-jsonschema`), [`tests/exp_c_lean_differential.py`](../tests/exp_c_lean_differential.py) (`--require-lean --strict`, `16` theorems incl. `2` axiom-free, `0` `sorryAx`, gate + `selectKadp` `#eval` parity), [`tests/exp_d_contract_gaming_redteam.py`](../tests/exp_d_contract_gaming_redteam.py) (`17/17`), [`tests/exp_l_cognition_contracts.py`](../tests/exp_l_cognition_contracts.py) (`--strict`), [`tests/test_pages_e2e.py`](../tests/test_pages_e2e.py), [`conformance/run_conformance.py`](../conformance/run_conformance.py) (`6/6`), `REQ-037..041`, `TC-037..041`.
* **CI Evidence:** PR #19 GitHub Actions run [`52000138533`](https://github.com/scorpfromhell/tryavarta/actions/runs/52000138533) (`success`, `1m5s`) on commit `ea312d18d0b8da941349077bc0f710ea91a24165c5cab093170759c49f7bc75b`.
