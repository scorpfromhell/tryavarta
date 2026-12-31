#!/usr/bin/env python3
"""Experiment Q: Enterprise-tiered project-reality adoption guide parity (ADR-0029 / UGT-TRV-041).

Ensures RFD docs, HTML explainers, clean-room spec, and agent rule files give adopting
agents one consistent decision rule across Greenfield, Brownfield, SaaS customizations,
cross-system integrations, and C1-C2 / control-plane-only formal proofs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_MARKERS: dict[str, tuple[str, ...]] = {
    "docs/rfd-summary.md": (
        "ADR-0029",
        "Greenfield",
        "Brownfield",
        "SaaS Customizations",
        "Cross-System Integrations",
        "outside Git",
        "pinned externally",
        "replayable failing witnesses",
        "multi-step sequence tests",
    ),
    "docs/agent-implementation-guide.md": (
        "ADR-0029",
        "Project-Reality Decision Matrix",
        "Greenfield",
        "Brownfield",
        "SaaS Customizations",
        "Cross-System Integrations",
        "outside Git",
        "pinned externally",
        "replayable failing witness",
        "multi-step",
    ),
    "docs/saas-context-boundary.md": (
        "ADR-0029",
        "external-state / recovery-route budget",
        "vendor-internal DOM selectors",
        "Skip Lean 4",
    ),
    "docs/intent_first_development.html": (
        "enterprise-right-sizing",
        "ADR-0029",
        "State outside Git",
        "Pinned boundary vs. free internals",
        "SaaS Customizations",
        "Cross-System Integrations",
    ),
    "docs/enterprise_verification_engineering.html": (
        "enterprise-right-sizing-matrix",
        "ADR-0029",
        "Greenfield",
        "Brownfield",
        "SaaS Customizations",
        "Cross-System Integrations",
        "replayable failing witnesses",
        "multi-step sequence tests",
    ),
    "docs/radar.html": (
        "ADR-0029",
        "Greenfield",
        "Brownfield",
        "SaaS customizations",
        "cross-system integrations",
    ),
    "agents.md": (
        "ADR-0029",
        "UGT-TRV-041",
        "outside Git",
        "pinned externally",
        "cross-system integrations",
        "SaaS workflows",
    ),
    ".agents/rules/tryavarta.md": (
        "ADR-0029",
        "Greenfield",
        "Brownfield",
        "SaaS customizations",
        "cross-system integrations",
    ),
    ".github/copilot-instructions.md": (
        "ADR-0029",
        "SaaS customizations",
        "outside Git",
        "multi-step sequence tests",
    ),
    "conformance/CLEAN_ROOM_SPEC.md": (
        "ADR-0029",
        "Greenfield",
        "Brownfield",
        "SaaS customizations",
        "cross-system integrations",
        "Skip Lean 4",
    ),
}


def run_suite(strict: bool = False) -> dict[str, Any]:
    _ = strict
    results: dict[str, Any] = {}
    for rel, markers in REQUIRED_MARKERS.items():
        path = REPO_ROOT / rel
        if not path.is_file():
            results[rel] = {"ok": False, "missing": [f"<missing file: {rel}>"]}
            continue
        text = path.read_text(encoding="utf-8")
        missing = [m for m in markers if m not in text]
        results[rel] = {"ok": not missing, "missing": missing, "markers_checked": len(markers)}
    passed = sum(1 for v in results.values() if v["ok"])
    return {"ok": passed == len(results), "passed": passed, "total": len(results), "files": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment Q: enterprise adoption guide parity")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any missing marker")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()
    summary = run_suite(strict=args.strict)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"[Experiment Q: Enterprise Adoption Guide Parity] "
            f"{summary['passed']}/{summary['total']} files aligned"
        )
        for rel, info in summary["files"].items():
            if not info["ok"]:
                print(f"  MISSING in {rel}: {info['missing']}")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
