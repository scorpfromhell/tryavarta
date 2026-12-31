#!/usr/bin/env python3
"""Contract test for optional capa.rca.earliest_catch_point (ADR-0026 / REQ-053 / TC-053).

Verifies:
1. schemas/ugt-record.schema.json defines optional earliest_catch_point with the
   exact 8 ordered stages (elicitation -> production) on both capa.rca and
   capa_history[].rca.
2. Existing pinned capa.rca.error_layer and capa.rca.policy_finding enums remain
   unchanged (orthogonality with ADR-0021 / exp_l and ADR-0025 / exp_n).
3. Backward compatibility: omitting earliest_catch_point remains valid, valid
   values pass, and invalid values fail under Draft 2020-12 when jsonschema is
   installed (--strict requires jsonschema? No — follows repo convention: validates
   with Draft202012Validator when available and enforces deterministic structural
   checks everywhere).
4. .github/ISSUE_TEMPLATE/ugt-gap-report.yml exposes a matching optional dropdown.
5. Every populated earliest_catch_point in ugt/ledger.jsonl (and capa_history)
   belongs to the 8-stage enum.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPECTED_CATCH_POINTS = [
    "elicitation",
    "spec_adr",
    "world_graph",
    "local_hook",
    "gate_2a",
    "gate_2b",
    "hitl_review",
    "production",
]

EXPECTED_ERROR_LAYERS = {
    "transduction",
    "world_graph_linking",
    "symbolic_rule",
    "oracle",
    "infra_env",
    "process_governance",
}

EXPECTED_POLICY_FINDINGS = {
    "sound",
    "uncovered",
    "ambiguous_tie",
    "impossible_contradiction",
    "agent_error",
}


def _sample_record(earliest_catch_point: str | None = None, *, include_field: bool = True) -> dict[str, Any]:
    rca: dict[str, Any] = {
        "proximate_trigger": "Agent assumed nullable field was non-null",
        "systemic_root_cause": "Missing upstream contract check before implementation",
        "escaped_gate": "gate_2b",
        "error_layer": "process_governance",
    }
    if include_field:
        rca["earliest_catch_point"] = earliest_catch_point
    return {
        "id": "UGT-TEST-001",
        "app_id": "APP-TRYAVARTA-REPO",
        "category": "harness_verification_gap",
        "sub_type": "pre_build_assumption_catch_point",
        "origin_loop": "inner",
        "detected_at_gate": "gate_2b",
        "status": "shadow_trial",
        "summary": "Synthetic test record validating optional earliest_catch_point contract.",
        "outer_loop_fix": "Add deterministic pre-build assumption check before implementation.",
        "attestation_ref": None,
        "honest_absence_flag": True,
        "capa": {
            "rca": rca,
            "corrective_action": "Patch the defective handler and record the assumption gap.",
            "preventive_action": "Run schema and contract validation in isolated CI.",
            "verification_of_effectiveness": {
                "status": "pending",
                "evidence_ref": None,
            },
        },
        "capa_history": [
            {
                "cycle": 1,
                "reopened_reason": "Synthetic history cycle verifying schema parity.",
                "rca": dict(rca),
                "corrective_action": "Initial synthetic corrective action.",
                "preventive_action": "Initial synthetic preventive action.",
                "verification_of_effectiveness": {
                    "status": "pending",
                    "evidence_ref": None,
                },
            }
        ],
    }


def _check_schema_and_orthogonality(strict: bool) -> dict[str, Any]:
    schema = json.loads((REPO_ROOT / "schemas/ugt-record.schema.json").read_text(encoding="utf-8"))
    rca_schema = schema["properties"]["capa"]["properties"]["rca"]
    hist_schema = schema["properties"]["capa_history"]["items"]["properties"]["rca"]

    for label, node in (("capa.rca", rca_schema), ("capa_history[].rca", hist_schema)):
        assert "earliest_catch_point" not in node.get("required", []), (
            f"{label}.earliest_catch_point must remain optional for backward compatibility"
        )
        props = node["properties"]
        assert props["earliest_catch_point"]["type"] == "string", f"{label}.earliest_catch_point must be string"
        assert props["earliest_catch_point"]["enum"] == EXPECTED_CATCH_POINTS, (
            f"{label}.earliest_catch_point enum mismatch: {props['earliest_catch_point']['enum']}"
        )
        assert set(props["error_layer"]["enum"]) == EXPECTED_ERROR_LAYERS, (
            f"{label}.error_layer enum drifted"
        )
        assert set(props["policy_finding"]["enum"]) == EXPECTED_POLICY_FINDINGS, (
            f"{label}.policy_finding enum drifted"
        )

    jsonschema_checked = False
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        Draft202012Validator = None  # type: ignore[assignment]

    if Draft202012Validator is not None:
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        # Backward compatibility: omitted field passes
        validator.validate(_sample_record(include_field=False))
        # Every valid enum value passes
        for stage in EXPECTED_CATCH_POINTS:
            validator.validate(_sample_record(stage, include_field=True))
        # Invalid string fails
        invalid = _sample_record("post_mortem_guess", include_field=True)
        assert list(validator.iter_errors(invalid)), "Expected invalid earliest_catch_point to fail schema"
        # Invalid null fails (field is optional, not nullable)
        invalid_null = _sample_record(None, include_field=True)
        assert list(validator.iter_errors(invalid_null)), "Expected null earliest_catch_point to fail schema"
        jsonschema_checked = True

    return {"ok": True, "stages": len(EXPECTED_CATCH_POINTS), "jsonschema_checked": jsonschema_checked}


def _check_issue_template() -> dict[str, Any]:
    tmpl = (REPO_ROOT / ".github/ISSUE_TEMPLATE/ugt-gap-report.yml").read_text(encoding="utf-8")
    assert "id: earliest_catch_point" in tmpl, "ugt-gap-report.yml missing earliest_catch_point dropdown"
    assert "before the agent built on it" in tmpl.lower(), (
        "ugt-gap-report.yml should include the pre-build assumption catch-point question"
    )
    m = re.search(r"id:\s*earliest_catch_point.*?(?:\n  - type:|\Z)", tmpl, flags=re.DOTALL)
    assert m, "Could not parse earliest_catch_point block in ugt-gap-report.yml"
    options = re.findall(r"^\s*-\s*([a-z0-9_]+)\s*$", m.group(0), flags=re.MULTILINE)
    assert options == EXPECTED_CATCH_POINTS, (
        f"ugt-gap-report.yml earliest_catch_point options {options} != {EXPECTED_CATCH_POINTS}"
    )
    return {"ok": True, "template_options": len(options)}


def _check_live_ledger() -> dict[str, Any]:
    ledger_path = REPO_ROOT / "ugt/ledger.jsonl"
    populated = 0
    found_stages: set[str] = set()
    for line_no, raw in enumerate(ledger_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip():
            continue
        rec = json.loads(raw)
        capa_rca = (rec.get("capa") or {}).get("rca") or {}
        if "earliest_catch_point" in capa_rca:
            val = capa_rca["earliest_catch_point"]
            assert val in EXPECTED_CATCH_POINTS, f"Line {line_no} ({rec['id']}): invalid earliest_catch_point={val!r}"
            populated += 1
            found_stages.add(val)
        for hist in rec.get("capa_history") or []:
            h_rca = hist.get("rca") or {}
            if "earliest_catch_point" in h_rca:
                val = h_rca["earliest_catch_point"]
                assert val in EXPECTED_CATCH_POINTS, (
                    f"Line {line_no} ({rec['id']} capa_history): invalid earliest_catch_point={val!r}"
                )
                populated += 1
                found_stages.add(val)
    assert populated >= 1, "Expected at least one live UGT record (UGT-TRV-035) to exercise earliest_catch_point"
    return {"ok": True, "populated_records": populated, "stages_used": sorted(found_stages)}


def run_suite(strict: bool = False) -> dict[str, Any]:
    return {
        "schema": _check_schema_and_orthogonality(strict=strict),
        "issue_template": _check_issue_template(),
        "live_ledger": _check_live_ledger(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="Fail closed on any contract mismatch.")
    args = parser.parse_args()
    results = run_suite(strict=args.strict)
    sc = results["schema"]
    it = results["issue_template"]
    ll = results["live_ledger"]
    print(
        "OK exp_o_earliest_catch_point: "
        f"stages={sc['stages']} (jsonschema={'yes' if sc['jsonschema_checked'] else 'unavailable'}), "
        f"template_options={it['template_options']}, "
        f"live_populated={ll['populated_records']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
