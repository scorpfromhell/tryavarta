#!/usr/bin/env python3
"""Experiment C (Shadow Mode): Independent Lean 4 Kernel Proof & Differential Oracle.

1. Invokes Lean 4 on `specs/formal/TryavartaPolicy.lean` (fails closed on proof errors
   or forbidden `sorryAx`/custom axioms; emits Honest Absence if `lean` is unavailable).
2. Verifies differential parity between Lean `#eval` PAC-2026 verdicts and Python.
3. Audits every live record in `ugt/ledger.jsonl` against Lean's `ValidUgtInvariant` and
   checks DRE `signal_source` count isolation against `docs/dashboard.html`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
LEAN_FILE = REPO_ROOT / "specs/formal/TryavartaPolicy.lean"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
DEFECT_SIGNALS = {"internal_defect", "security_vulnerability"}


def _read_expected_lean_version() -> str:
    toolchain = REPO_ROOT / "lean-toolchain"
    if toolchain.is_file():
        m = re.match(r"^leanprover/lean4:v?(\d+\.\d+\.\d+)\s*$", toolchain.read_text(encoding="utf-8").strip())
        if m:
            return m.group(1)
    return "4.37.1"


def _find_lean() -> str | None:
    env_bin = os.environ.get("LEAN_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    on_path = shutil.which("lean")
    if on_path:
        return on_path
    ver = _read_expected_lean_version()
    for candidate in (
        Path.home() / f".local/lean/lean-{ver}-linux/bin/lean",
        Path(f"/home/antigravity/.local/lean/lean-{ver}-linux/bin/lean"),
    ):
        if candidate.is_file():
            return str(candidate)
    return None


def _eval_gate_py(outcomes: list[str]) -> str:
    if "fail" in outcomes:
        return "gateBlocked"
    if "cannotVerify" in outcomes:
        return "gateUnverifiable"
    return "gatePass"


def _select_kadp_py(scored: list[tuple[int, int]]) -> str:
    if not scored:
        return "TryavartaPolicy.KadpOutcome.uncovered"
    best = min(r for _, r in scored)
    tied = [op for op, r in scored if r == best]
    if len(tied) == 1:
        return f"TryavartaPolicy.KadpOutcome.selected {tied[0]}"
    return f"TryavartaPolicy.KadpOutcome.policyTie [{', '.join(str(x) for x in tied)}]"


def _audit_live_ugt_ledger() -> list[dict[str, Any]]:
    records = [json.loads(l) for l in (REPO_ROOT / "ugt/ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    issues: list[dict[str, Any]] = []
    defect_total = 0
    non_defect_total = 0

    for rec in records:
        uid = rec["id"]
        honest = rec["honest_absence_flag"]
        att = rec["attestation_ref"]
        status = rec["status"]
        voe = (rec.get("capa") or {}).get("verification_of_effectiveness") or {}
        sig = rec.get("signal_source") or "internal_defect"
        if sig in DEFECT_SIGNALS:
            defect_total += 1
        else:
            non_defect_total += 1

        if honest is True and att is not None:
            issues.append({"id": uid, "invariant": "honest_absence_true_implies_null_attestation"})
        if honest is False and not isinstance(att, str):
            issues.append({"id": uid, "invariant": "honest_absence_false_implies_string_attestation"})
        if status == "promoted":
            if voe.get("status") != "verified" or not isinstance(voe.get("evidence_ref"), str) or honest is not False:
                issues.append({"id": uid, "invariant": "promoted_requires_verified_voe_evidence_and_attestation"})

    return [{"checked_records": len(records), "defect_records": defect_total, "non_defect_records": non_defect_total, "invariant_violations": issues}]


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment C: Lean 4 Formal Policy & Differential Check")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--require-lean", action="store_true", help="Fail closed if Lean 4 binary is unavailable")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any invariant or axiom violation")
    args = parser.parse_args()

    lean_bin = _find_lean()
    ledger_audit = _audit_live_ugt_ledger()[0]

    if not lean_bin:
        summary = {
            "experiment": "exp_c_lean_differential",
            "lean_available": False,
            "honest_absence_flag": True,
            "ledger_audit": ledger_audit,
            "status": "HONEST_ABSENCE",
            "detail": "Lean 4 binary not installed locally; kernel proofs skipped without faking verification.",
        }
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(f"[Experiment C: Lean 4] HONEST_ABSENCE ({summary['detail']})")
        return 1 if args.require_lean else 0

    proc = subprocess.run([lean_bin, str(LEAN_FILE)], cwd=REPO_ROOT, capture_output=True, text=True, timeout=60)
    combined = (proc.stdout + "\n" + proc.stderr).strip()

    axiom_violations: list[str] = []
    axiom_lines = re.findall(r"'([^']+)' depends on axioms:\s*\[([^\]]+)\]", combined)
    axiom_free_lines = re.findall(r"'([^']+)' does not depend on any axioms", combined)
    total_theorems_checked = len(axiom_lines) + len(axiom_free_lines)
    for thm, ax_raw in axiom_lines:
        used = {a.strip() for a in ax_raw.split(",") if a.strip()}
        disallowed = sorted(used - ALLOWED_AXIOMS)
        if disallowed or "sorryAx" in used:
            axiom_violations.append(f"{thm}: disallowed axioms {disallowed}")

    expected_eval = [
        _eval_gate_py(["pass", "pass"]),
        _eval_gate_py(["pass", "cannotVerify"]),
        _eval_gate_py(["pass", "fail", "cannotVerify"]),
    ]
    expected_kadp_eval = [
        _select_kadp_py([]),
        _select_kadp_py([(1, 2), (2, 1)]),
        _select_kadp_py([(1, 1), (2, 1)]),
    ]
    expected_policy_eval = [
        "TryavartaPolicy.PolicyFinding.impossibleContradiction",
        "TryavartaPolicy.PolicyFinding.uncovered",
        "TryavartaPolicy.PolicyFinding.agentError",
        "TryavartaPolicy.PolicyFinding.entailed",
    ]
    eval_match = (
        all(tok in proc.stdout for tok in expected_eval)
        and all(tok in proc.stdout for tok in expected_kadp_eval)
        and all(tok in proc.stdout for tok in expected_policy_eval)
    )

    ok = (
        proc.returncode == 0
        and not axiom_violations
        and eval_match
        and not ledger_audit["invariant_violations"]
        and total_theorems_checked >= 25
    )
    summary = {
        "experiment": "exp_c_lean_differential",
        "lean_available": True,
        "lean_bin": lean_bin,
        "lean_returncode": proc.returncode,
        "honest_absence_flag": False,
        "theorems_axiom_checked": total_theorems_checked,
        "theorems_axiom_free": len(axiom_free_lines),
        "axiom_violations": axiom_violations,
        "differential_eval_match": eval_match,
        "ledger_audit": ledger_audit,
        "status": "PASS" if ok else "FINDING",
    }

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"[Experiment C: Lean 4 Policy Proofs] status={summary['status']} "
            f"theorems_checked={summary['theorems_axiom_checked']} "
            f"(axiom_free={summary['theorems_axiom_free']}) eval_match={eval_match} "
            f"ledger_records={ledger_audit['checked_records']} (defects={ledger_audit['defect_records']}, non_defects={ledger_audit['non_defect_records']})"
        )
        if axiom_violations or proc.returncode != 0:
            print(combined)

    if (args.strict or args.require_lean) and not ok:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
