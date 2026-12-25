#!/usr/bin/env python3
"""Experiment A (Shadow Mode): Spec-Vacuity, Rule-Deletion & Fallback Validator Parity.

Inspired by David Fowler's Rattle + Lean Finding 1/3 ("We deliberately removed a
rule from our spec. Rattle still proved the implementation correct."):
1. Tests `_stdlib_validate_obj` vs normative Draft 2020-12 JSON Schema constraints.
2. Runs adversarial repo mutations in an isolated temp copy to confirm `verify_repo.py`
   catches violated invariants.
3. Runs Fowler rule-deletion / weakening probes on `specs/` to measure where syntactic
   linting remains green despite weakened behavioral contracts.
"""

from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import verify_repo  # noqa: E402


def _probe_stdlib_validator() -> list[dict[str, Any]]:
    ugt_schema = json.loads((REPO_ROOT / "schemas/ugt-record.schema.json").read_text(encoding="utf-8"))
    rtm_schema = json.loads((REPO_ROOT / "schemas/rtm-entry.schema.json").read_text(encoding="utf-8"))
    base_ugt = json.loads((REPO_ROOT / "examples/sample_ugt.json").read_text(encoding="utf-8"))[0]
    base_rtm = json.loads((REPO_ROOT / "world-graph/rtm.jsonl").read_text(encoding="utf-8").splitlines()[0])

    cases: list[tuple[str, dict[str, Any], dict[str, Any], bool]] = []

    bad_honest = copy.deepcopy(base_ugt)
    bad_honest["honest_absence_flag"] = True
    bad_honest["attestation_ref"] = "git:commit:sha256:" + ("a" * 64)
    cases.append(("ugt_honest_absence_true_with_attestation", ugt_schema, bad_honest, True))

    bad_sig = copy.deepcopy(base_ugt)
    bad_sig["signal_source"] = "fabricated_category"
    cases.append(("ugt_invalid_signal_source_enum", ugt_schema, bad_sig, True))

    bad_nested_metrics = copy.deepcopy(base_ugt)
    bad_nested_metrics["metrics"] = {"unexpected_field": 123}
    cases.append(("ugt_nested_metrics_additional_properties", ugt_schema, bad_nested_metrics, True))

    bad_ext_dup = copy.deepcopy(base_ugt)
    bad_ext_dup["external_refs"] = ["https://example.com", "https://example.com"]
    cases.append(("ugt_external_refs_unique_items", ugt_schema, bad_ext_dup, True))

    bad_rtm_empty = copy.deepcopy(base_rtm)
    bad_rtm_empty["implementing_artifacts"] = []
    cases.append(("rtm_empty_implementing_artifacts_min_items", rtm_schema, bad_rtm_empty, True))

    # Generic JSON Schema if/then test to detect whether _stdlib_validate_obj handles allOf/if/then generically.
    generic_if_then_schema = {
        "type": "object",
        "required": ["mode", "token"],
        "properties": {"mode": {"type": "string"}, "token": {"type": ["string", "null"]}},
        "allOf": [
            {
                "if": {"properties": {"mode": {"const": "strict"}}},
                "then": {"properties": {"token": {"type": "string"}}},
            }
        ],
    }
    cases.append(("generic_allof_if_then_not_hardcoded", generic_if_then_schema, {"mode": "strict", "token": None}, True))

    results: list[dict[str, Any]] = []
    for name, schema, rec, should_reject in cases:
        rejected = False
        err = ""
        try:
            verify_repo._stdlib_validate_obj(rec, schema, name)
        except Exception as exc:  # noqa: BLE001
            rejected = True
            err = str(exc)
        status = "CAUGHT" if rejected == should_reject else "FINDING"
        results.append({"case": name, "expected_reject": should_reject, "rejected": rejected, "status": status, "detail": err})
    return results


def _run_temp_verify(tmp_repo: Path) -> tuple[int, str]:
    res = subprocess.run(
        [sys.executable, str(tmp_repo / "scripts/verify_repo.py")],
        cwd=tmp_repo,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return res.returncode, (res.stderr or res.stdout).strip()


def _probe_repo_mutations_and_vacuity() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as td:
        base_copy = Path(td) / "base_repo"
        shutil.copytree(REPO_ROOT, base_copy, ignore=shutil.ignore_patterns("__pycache__", "_site"))
        # Ensure clean baseline world-graph/metrics inside temp copy so mutations isolate single causes.
        for builder in ("scripts/build_metrics.py", "scripts/build_agent_runs.py", "scripts/build_world_graph.py"):
            subprocess.run([sys.executable, str(base_copy / builder), "--write"], cwd=base_copy, check=True, capture_output=True)

        def clone_case(label: str) -> Path:
            dest = Path(td) / label
            shutil.copytree(base_copy, dest)
            return dest

        # 1. Code/Ledger violation: promoted UGT with pending VoE
        c1 = clone_case("mut_promoted_pending_voe")
        ugt_lines = [json.loads(l) for l in (c1 / "ugt/ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        ugt_lines[0]["capa"]["verification_of_effectiveness"]["status"] = "pending"
        (c1 / "ugt/ledger.jsonl").write_text("\n".join(json.dumps(r) for r in ugt_lines) + "\n", encoding="utf-8")
        rc1, out1 = _run_temp_verify(c1)
        caught1 = rc1 != 0 and "verification_of_effectiveness is not verified" in out1
        results.append({
            "case": "mutation_promoted_ugt_with_pending_voe",
            "kind": "adversarial_mutation",
            "expected_fail": True,
            "failed": caught1,
            "status": "CAUGHT" if caught1 else "FINDING",
            "detail": out1.splitlines()[-1] if out1 else "",
        })

        # 2. Spec GtWR violation: inject banned ambiguity term "TBD" & rebuild graph to isolate Step 11 lint
        c2 = clone_case("mut_gtwr_banned_word")
        srs_lines = [json.loads(l) for l in (c2 / "specs/srs/requirements.ears.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        srs_lines[0]["statement"] = srs_lines[0]["statement"] + " Details TBD."
        (c2 / "specs/srs/requirements.ears.jsonl").write_text("\n".join(json.dumps(r) for r in srs_lines) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(c2 / "scripts/build_world_graph.py"), "--write"], cwd=c2, check=True, capture_output=True)
        rc2, out2 = _run_temp_verify(c2)
        caught2 = rc2 != 0 and "INCOSE GtWR banned term" in out2
        results.append({
            "case": "mutation_srs_gtwr_banned_term",
            "kind": "adversarial_mutation",
            "expected_fail": True,
            "failed": caught2,
            "status": "CAUGHT" if caught2 else "FINDING",
            "detail": out2.splitlines()[-1] if out2 else "",
        })

        # 3. Structural cycle mutation: C > 0 import cycle inside scripts/
        c3 = clone_case("mut_import_cycle")
        (c3 / "scripts/tmp_cycle_helper.py").write_text("import verify_repo\n", encoding="utf-8")
        vr_src = (c3 / "scripts/verify_repo.py").read_text(encoding="utf-8")
        vr_patched = vr_src.replace("from __future__ import annotations\n", "from __future__ import annotations\n\nimport tmp_cycle_helper\n", 1)
        (c3 / "scripts/verify_repo.py").write_text(vr_patched, encoding="utf-8")
        subprocess.run([sys.executable, str(c3 / "scripts/build_world_graph.py"), "--write"], cwd=c3, check=True, capture_output=True)
        rc3, out3 = _run_temp_verify(c3)
        caught3 = rc3 != 0 and "import cycle(s) detected" in out3
        results.append({
            "case": "mutation_python_import_cycle",
            "kind": "adversarial_mutation",
            "expected_fail": True,
            "failed": caught3,
            "status": "CAUGHT" if caught3 else "FINDING",
            "detail": out3.splitlines()[-1] if out3 else "",
        })

        # 4. Fowler Rule-Deletion / Weakening Probe: strip behavioral obligation in SRS REQ-010 & TP TC-010
        #    while keeping EARS prefix + " shall " + 1:1 IDs + rebuilt graph intact.
        c4 = clone_case("vacuity_weakened_srs_and_tp")
        srs4 = [json.loads(l) for l in (c4 / "specs/srs/requirements.ears.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        for r in srs4:
            if r["id"] == "REQ-010":
                r["statement"] = "While a UGT record exists, the verifier shall accept any status."
        (c4 / "specs/srs/requirements.ears.jsonl").write_text("\n".join(json.dumps(r) for r in srs4) + "\n", encoding="utf-8")
        tp4 = [json.loads(l) for l in (c4 / "specs/tp/test-cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        for tc in tp4:
            if tc["id"] == "TC-010":
                tc["pass_criteria"] = "Verifier exits."
        (c4 / "specs/tp/test-cases.jsonl").write_text("\n".join(json.dumps(t) for t in tp4) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(c4 / "scripts/build_world_graph.py"), "--write"], cwd=c4, check=True, capture_output=True)
        rc4, out4 = _run_temp_verify(c4)
        results.append({
            "case": "fowler_spec_hollowing_req010_tc010",
            "kind": "spec_vacuity_probe",
            "expected_fail": True,
            "failed": rc4 != 0,
            "status": "CAUGHT" if rc4 != 0 else "FINDING",
            "detail": "verify_repo.py stayed green because EARS/GtWR lint checks surface syntax + 1:1 IDs, not semantic alignment between REQ statements and verifier checks." if rc4 == 0 else out4.splitlines()[-1],
        })

        # 5. Schema rule-deletion probe: delete allOf honest_absence conditional from schema copy + rebuild graph.
        c5 = clone_case("vacuity_schema_allof_deleted")
        schema5 = json.loads((c5 / "schemas/ugt-record.schema.json").read_text(encoding="utf-8"))
        schema5.pop("allOf", None)
        (c5 / "schemas/ugt-record.schema.json").write_text(json.dumps(schema5, indent=2) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(c5 / "scripts/build_world_graph.py"), "--write"], cwd=c5, check=True, capture_output=True)
        rc5, out5 = _run_temp_verify(c5)
        results.append({
            "case": "fowler_schema_allof_rule_deleted",
            "kind": "spec_vacuity_probe",
            "expected_fail": True,
            "failed": rc5 != 0,
            "status": "CAUGHT" if rc5 != 0 else "FINDING",
            "detail": "verify_repo.py stayed green after deleting schema allOf conditional because no negative schema fixture tests schema completeness." if rc5 == 0 else out5.splitlines()[-1],
        })

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment A: Spec-Vacuity & Fallback Validator Parity (Shadow Mode)")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any FINDING is detected")
    args = parser.parse_args()

    stdlib_results = _probe_stdlib_validator()
    repo_results = _probe_repo_mutations_and_vacuity()
    all_results = stdlib_results + repo_results
    findings = [r for r in all_results if r["status"] == "FINDING"]

    summary = {
        "experiment": "exp_a_spec_vacuity",
        "mode": "strict" if args.strict else "shadow",
        "total_probes": len(all_results),
        "caught_count": len(all_results) - len(findings),
        "finding_count": len(findings),
        "results": all_results,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"[Experiment A: Spec-Vacuity & Schema Parity] total={summary['total_probes']} caught={summary['caught_count']} findings={summary['finding_count']}")
        for r in all_results:
            print(f"  - [{r['status']}] {r['case']}: {r['detail']}")

    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
