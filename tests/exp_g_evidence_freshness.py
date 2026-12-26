#!/usr/bin/env python3
"""Experiment G: Claim-Level Evidence Ladder & PA Hash Freshness Audit (ADR-0018 / REQ-028).

1. Summarizes non-overlapping 7-level `claim_level` counts across `ugt/ledger.jsonl`
   and `world-graph/rtm.jsonl` (`specified` .. `independently_verified`).
2. Validates every `evidence_hashes` entry maps an existing repo-relative path to its
   exact 64-hex SHA-256 digest (detects silent Preventive Action weakening / oracle rot).
3. Runs a discriminating negative control in a temp copy confirming that a 1-byte edit
   to a pinned evidence file is immediately rejected.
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

REPO_ROOT = Path(__file__).resolve().parent.parent
CLAIM_LEVELS = (
    "specified",
    "implemented",
    "tested",
    "model_checked",
    "proved",
    "connected",
    "independently_verified",
)
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def audit_repo(repo: Path) -> dict[str, Any]:
    ugts = _load_jsonl(repo / "ugt" / "ledger.jsonl")
    rtms = _load_jsonl(repo / "world-graph" / "rtm.jsonl")

    ugt_counts = {lvl: 0 for lvl in CLAIM_LEVELS}
    ugt_unset = 0
    rtm_counts = {lvl: 0 for lvl in CLAIM_LEVELS}
    rtm_unset = 0
    errors: list[str] = []
    pinned_checked = 0

    for rec in ugts:
        rid = rec.get("id", "<unknown>")
        lvl = rec.get("claim_level")
        if lvl is None:
            ugt_unset += 1
        elif lvl in ugt_counts:
            ugt_counts[lvl] += 1
        else:
            errors.append(f"{rid}: invalid claim_level '{lvl}'")

        hashes = rec.get("evidence_hashes")
        if isinstance(hashes, dict):
            for rel, digest in hashes.items():
                if not isinstance(digest, str) or not HEX64_RE.match(digest):
                    errors.append(f"{rid}: evidence_hashes[{rel}] is not a 64-hex SHA-256 digest")
                    continue
                target = (repo / rel).resolve()
                try:
                    target.relative_to(repo.resolve())
                except ValueError:
                    errors.append(f"{rid}: evidence_hashes path escapes repo root: {rel}")
                    continue
                if not target.is_file():
                    errors.append(f"{rid}: evidence_hashes target missing: {rel}")
                    continue
                actual = _sha256_file(target)
                pinned_checked += 1
                if actual != digest:
                    errors.append(
                        f"{rid}: PA hash drift (oracle rot) on {rel}: expected {digest[:12]}..., got {actual[:12]}..."
                    )

    for entry in rtms:
        rid = entry.get("id") or entry.get("req_id") or "<unknown>"
        lvl = entry.get("claim_level")
        if lvl is None:
            rtm_unset += 1
        elif lvl in rtm_counts:
            rtm_counts[lvl] += 1
        else:
            errors.append(f"{rid}: invalid RTM claim_level '{lvl}'")

    return {
        "ugt_total": len(ugts),
        "ugt_claim_levels": ugt_counts,
        "ugt_unset_claim_level": ugt_unset,
        "rtm_total": len(rtms),
        "rtm_claim_levels": rtm_counts,
        "rtm_unset_claim_level": rtm_unset,
        "pinned_hashes_checked": pinned_checked,
        "errors": errors,
        "ok": len(errors) == 0,
    }


def _run_negative_control() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "ugt").mkdir(parents=True)
        (tmp / "world-graph").mkdir(parents=True)
        (tmp / "scripts").mkdir(parents=True)
        pa_file = tmp / "scripts" / "sample_pa.py"
        pa_file.write_text("assert True\n", encoding="utf-8")
        good_sha = _sha256_file(pa_file)
        (tmp / "ugt" / "ledger.jsonl").write_text(
            json.dumps({
                "id": "UGT-NEG-001",
                "claim_level": "tested",
                "evidence_hashes": {"scripts/sample_pa.py": good_sha},
            }) + "\n",
            encoding="utf-8",
        )
        (tmp / "world-graph" / "rtm.jsonl").write_text("", encoding="utf-8")
        if not audit_repo(tmp)["ok"]:
            return False, "positive control unexpectedly failed"
        # Silently weaken the preventive check by 1 line -> audit MUST reject it.
        pa_file.write_text("assert True  # weakened\n", encoding="utf-8")
        neg = audit_repo(tmp)
        caught = (not neg["ok"]) and any("oracle rot" in e for e in neg["errors"])
        return caught, neg["errors"][0] if neg["errors"] else "missed hash drift"


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment G: Claim ladder & PA hash freshness audit")
    parser.add_argument("--repo", default=str(REPO_ROOT), help="Repository path to audit")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on stale hashes or failed negative control")
    args = parser.parse_args()

    res = audit_repo(Path(args.repo))
    neg_ok, neg_detail = _run_negative_control()
    res["negative_control_caught"] = neg_ok
    res["negative_control_detail"] = neg_detail
    res["passed"] = res["ok"] and neg_ok

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print("=== Experiment G: Claim-Level Evidence Ladder & PA Freshness (ADR-0018 / REQ-028) ===")
        print(f"UGT records: {res['ugt_total']} (unset claim_level: {res['ugt_unset_claim_level']})")
        print(f"  UGT claim levels: {res['ugt_claim_levels']}")
        print(f"RTM entries: {res['rtm_total']} (unset claim_level: {res['rtm_unset_claim_level']})")
        print(f"  RTM claim levels: {res['rtm_claim_levels']}")
        print(f"Pinned PA evidence_hashes verified: {res['pinned_hashes_checked']}")
        print(f"Negative control (1-line PA edit): {'CAUGHT' if neg_ok else 'MISSED'} ({neg_detail})")
        for err in res["errors"]:
            print(f"  ERROR: {err}")

    if args.strict and not res["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
