#!/usr/bin/env python3
"""Tryāvarta Portable Conformance Runner (ADR-0018 / REQ-029 / REQ-032).

Zero-dependency standalone runner any adopter repository (any language/stack) can
execute to verify governance artifacts, honest-absence invariants, CAPA VoE closure
rules, transcript honesty, live PA `evidence_hashes` freshness, and 5 discriminating
negative controls proving checks fail for the right reason.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

REQUIRED_PATHS = (
    "agents.md",
    "SECURITY.md",
    "schemas/ugt-record.schema.json",
    "ugt/ledger.jsonl",
    "world-graph/rtm.jsonl",
    "adrs/index.jsonl",
    "transcripts/index.jsonl",
)

POLYGLOT_VERIFIER_CANDIDATES = (
    "scripts/verify_repo.py",
    "scripts/verify.sh",
    "scripts/verify.ts",
    "scripts/verify.mjs",
    "scripts/verify.go",
    "scripts/verify.rs",
    "scripts/verify.ps1",
    "Makefile",
)

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _resolve_verifier(repo: Path, verifier_path: str | None) -> str | None:
    if verifier_path:
        return verifier_path if (repo / verifier_path).is_file() else None
    for candidate in POLYGLOT_VERIFIER_CANDIDATES:
        if (repo / candidate).is_file():
            return candidate
    return None


def check_conformance(repo: Path, *, verifier_path: str | None = None) -> list[str]:
    """Return list of conformance violations for `repo` (empty == conformant)."""
    errors: list[str] = []
    for rel in REQUIRED_PATHS:
        if not (repo / rel).is_file():
            errors.append(f"missing_artifact:{rel}")

    if _resolve_verifier(repo, verifier_path) is None:
        expected = verifier_path or f"one of {', '.join(POLYGLOT_VERIFIER_CANDIDATES)}"
        errors.append(f"missing_verifier:{expected}")

    adr_ids: set[str] = set()
    adr_path = repo / "adrs" / "index.jsonl"
    if adr_path.is_file():
        for rec in _read_jsonl(adr_path):
            if isinstance(rec.get("id"), str):
                adr_ids.add(rec["id"])

    ugt_ids: set[str] = set()
    ledger_path = repo / "ugt" / "ledger.jsonl"
    repo_root = repo.resolve()
    if ledger_path.is_file():
        for idx, rec in enumerate(_read_jsonl(ledger_path), start=1):
            rid = rec.get("id", f"line-{idx}")
            if rid in ugt_ids:
                errors.append(f"duplicate_ugt_id:{rid}")
            ugt_ids.add(rid)
            status = rec.get("status")
            honest_abs = rec.get("honest_absence_flag")
            att = rec.get("attestation_ref")
            if status == "promoted":
                if honest_abs is not False or not att:
                    errors.append(f"promoted_honest_absence_violation:{rid}")
                voe = (rec.get("capa") or {}).get("verification_of_effectiveness") or {}
                if voe.get("status") != "verified" or not voe.get("evidence_ref"):
                    errors.append(f"promoted_without_verified_voe:{rid}")
            else:
                if honest_abs is not True or att is not None:
                    errors.append(f"open_record_fabricated_attestation:{rid}")

            ev_hashes = rec.get("evidence_hashes")
            if isinstance(ev_hashes, dict):
                for rel, digest in ev_hashes.items():
                    if not isinstance(digest, str) or not HEX64_RE.match(digest):
                        errors.append(f"invalid_evidence_hash_format:{rid}:{rel}")
                        continue
                    target = (repo / rel).resolve()
                    try:
                        target.relative_to(repo_root)
                    except ValueError:
                        errors.append(f"evidence_hash_path_escape:{rid}:{rel}")
                        continue
                    if not target.is_file():
                        errors.append(f"evidence_hash_target_missing:{rid}:{rel}")
                        continue
                    if _sha256_file(target) != digest:
                        errors.append(f"evidence_hash_oracle_rot:{rid}:{rel}")

    rtm_path = repo / "world-graph" / "rtm.jsonl"
    if rtm_path.is_file():
        seen_req_ids: set[str] = set()
        for idx, req in enumerate(_read_jsonl(rtm_path), start=1):
            req_id = req.get("id", f"line-{idx}")
            if req_id in seen_req_ids:
                errors.append(f"duplicate_rtm_id:{req_id}")
            seen_req_ids.add(req_id)
            for art in req.get("implementing_artifacts") or []:
                target = (repo / art).resolve()
                try:
                    target.relative_to(repo_root)
                except ValueError:
                    errors.append(f"rtm_artifact_path_escape:{req_id}:{art}")
                    continue
                if not target.exists():
                    errors.append(f"rtm_dangling_artifact:{req_id}:{art}")
            for aid in req.get("adr_ids") or []:
                if adr_ids and aid not in adr_ids:
                    errors.append(f"rtm_dangling_adr:{req_id}:{aid}")
            for uid in req.get("ugt_ids") or []:
                if ugt_ids and uid not in ugt_ids:
                    errors.append(f"rtm_dangling_ugt:{req_id}:{uid}")

    trn_path = repo / "transcripts" / "index.jsonl"
    if trn_path.is_file():
        for rec in _read_jsonl(trn_path):
            sid = rec.get("session_id", "<unknown>")
            if rec.get("capture_mode") == "in_session_summary":
                if rec.get("verbatim_scope") != "user_verbatim_assistant_summary":
                    errors.append(f"transcript_scope_mismatch:{sid}")
                if rec.get("native_transcript_available") is not False:
                    errors.append(f"transcript_native_flag_mismatch:{sid}")

    return errors


def _run_negative_controls() -> list[dict[str, Any]]:
    controls: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "base"
        for rel in REQUIRED_PATHS:
            p = base / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("{}\n", encoding="utf-8")
        verifier = base / "scripts" / "verify.sh"
        verifier.parent.mkdir(parents=True, exist_ok=True)
        verifier.write_text("#!/usr/bin/env sh\nexit 0\n", encoding="utf-8")
        verifier_sha = _sha256_file(verifier)

        (base / "adrs" / "index.jsonl").write_text(
            json.dumps({"id": "ADR-CTRL-001", "status": "accepted"}) + "\n",
            encoding="utf-8",
        )
        (base / "world-graph" / "rtm.jsonl").write_text(
            json.dumps({
                "id": "REQ-CTRL-001",
                "implementing_artifacts": ["scripts/verify.sh"],
                "adr_ids": ["ADR-CTRL-001"],
                "ugt_ids": ["UGT-CTRL-001"],
            }) + "\n",
            encoding="utf-8",
        )
        (base / "ugt" / "ledger.jsonl").write_text(
            json.dumps({
                "id": "UGT-CTRL-001",
                "status": "promoted",
                "honest_absence_flag": False,
                "attestation_ref": "git:commit:sha256:" + "0" * 64,
                "evidence_hashes": {"scripts/verify.sh": verifier_sha},
                "capa": {"verification_of_effectiveness": {"status": "verified", "evidence_ref": "ci:run:123"}},
            }) + "\n",
            encoding="utf-8",
        )
        (base / "transcripts" / "index.jsonl").write_text(
            json.dumps({
                "session_id": "TRN-CTRL-001",
                "capture_mode": "in_session_summary",
                "verbatim_scope": "user_verbatim_assistant_summary",
                "native_transcript_available": False,
            }) + "\n",
            encoding="utf-8",
        )
        # Positive baseline uses a non-Python verifier (scripts/verify.sh) proving polyglot auto-detection!
        pos_errs = check_conformance(base)
        controls.append({"control": "positive_baseline", "passed": len(pos_errs) == 0, "errors": pos_errs})

        # Neg 1: promoted record claiming honest_absence_flag=true
        n1 = Path(td) / "neg_honest_abs"
        shutil.copytree(base, n1)
        rec = json.loads((n1 / "ugt" / "ledger.jsonl").read_text(encoding="utf-8"))
        rec["honest_absence_flag"] = True
        (n1 / "ugt" / "ledger.jsonl").write_text(json.dumps(rec) + "\n", encoding="utf-8")
        e1 = check_conformance(n1)
        controls.append({
            "control": "neg_forged_honest_absence",
            "passed": any("promoted_honest_absence_violation" in e for e in e1),
            "errors": e1,
        })

        # Neg 2: promoted record with pending VoE
        n2 = Path(td) / "neg_pending_voe"
        shutil.copytree(base, n2)
        rec2 = json.loads((n2 / "ugt" / "ledger.jsonl").read_text(encoding="utf-8"))
        rec2["capa"]["verification_of_effectiveness"]["status"] = "pending"
        (n2 / "ugt" / "ledger.jsonl").write_text(json.dumps(rec2) + "\n", encoding="utf-8")
        e2 = check_conformance(n2)
        controls.append({
            "control": "neg_promoted_pending_voe",
            "passed": any("promoted_without_verified_voe" in e for e in e2),
            "errors": e2,
        })

        # Neg 3: in_session_summary claiming native_transcript_available=true
        n3 = Path(td) / "neg_transcript_honesty"
        shutil.copytree(base, n3)
        t3 = json.loads((n3 / "transcripts" / "index.jsonl").read_text(encoding="utf-8"))
        t3["native_transcript_available"] = True
        (n3 / "transcripts" / "index.jsonl").write_text(json.dumps(t3) + "\n", encoding="utf-8")
        e3 = check_conformance(n3)
        controls.append({
            "control": "neg_transcript_native_lie",
            "passed": any("transcript_native_flag_mismatch" in e for e in e3),
            "errors": e3,
        })

        # Neg 4: 1-line edit to a pinned evidence_hashes check (oracle rot)
        n4 = Path(td) / "neg_evidence_hash_oracle_rot"
        shutil.copytree(base, n4)
        (n4 / "scripts" / "verify.sh").write_text("#!/usr/bin/env sh\nexit 0  # weakened\n", encoding="utf-8")
        e4 = check_conformance(n4)
        controls.append({
            "control": "neg_evidence_hash_oracle_rot",
            "passed": any("evidence_hash_oracle_rot" in e for e in e4),
            "errors": e4,
        })

        # Neg 5: dangling implementing_artifacts path in world-graph/rtm.jsonl
        n5 = Path(td) / "neg_rtm_dangling_artifact"
        shutil.copytree(base, n5)
        r5 = json.loads((n5 / "world-graph" / "rtm.jsonl").read_text(encoding="utf-8"))
        r5["implementing_artifacts"] = ["scripts/does_not_exist.sh"]
        (n5 / "world-graph" / "rtm.jsonl").write_text(json.dumps(r5) + "\n", encoding="utf-8")
        e5 = check_conformance(n5)
        controls.append({
            "control": "neg_rtm_dangling_artifact",
            "passed": any("rtm_dangling_artifact" in e for e in e5),
            "errors": e5,
        })

    return controls


def main() -> int:
    parser = argparse.ArgumentParser(description="Tryāvarta portable conformance runner (polyglot)")
    parser.add_argument("--repo", default=".", help="Path to repository root to check")
    parser.add_argument("--verifier-path", default=None, help="Optional repo-relative path to your stack's verifier (auto-detects Python/Shell/TS/Go/Rust/PS1/Makefile)")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any violation or failed control")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    detected_verifier = _resolve_verifier(repo, args.verifier_path)
    violations = check_conformance(repo, verifier_path=args.verifier_path)
    controls = _run_negative_controls()
    all_controls_ok = all(c["passed"] for c in controls)
    passed = (len(violations) == 0) and all_controls_ok

    summary = {
        "runner": "conformance/run_conformance.py",
        "repo": str(repo),
        "verifier": detected_verifier,
        "violations": violations,
        "controls": controls,
        "passed": passed,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print("=== Tryāvarta Portable Conformance Kit (ADR-0018 / REQ-029 / REQ-032) ===")
        print(f"Target: {repo.name} | Verifier: {detected_verifier or 'MISSING'} | Violations: {len(violations)} | Controls: {sum(c['passed'] for c in controls)}/{len(controls)}")
        for v in violations:
            print(f"  VIOLATION: {v}")
        for c in controls:
            print(f"  CONTROL {c['control']}: {'PASS' if c['passed'] else 'FAIL'}")

    if args.strict and not passed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
