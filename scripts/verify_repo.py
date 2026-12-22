#!/usr/bin/env python3
"""Canonical deterministic verifier for the Tryāvarta repository.

Shared across local development, agent hooks (Antigravity / GitHub Copilot),
and CI (.github/workflows/verify.yml) so rules live in one place.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = (
    "schemas/ugt-record.schema.json",
    "examples/sample_ugt.json",
    "examples/sample_ugt.jsonl",
    "ugt/ledger.jsonl",
    "docs/enterprise_verification_engineering.html",
    "agents.md",
    "README.md",
    ".agents/hooks.json",
    ".github/hooks/tryavarta-hooks.json",
)


def _stdlib_validate(rec: Any, schema: dict[str, Any], label: str) -> None:
    """Minimal Draft 2020-12 fallback validator used only when jsonschema is unavailable locally."""
    if not isinstance(rec, dict):
        raise ValueError(f"{label}: expected JSON object")
    required = set(schema["required"])
    actual = set(rec.keys())
    if actual != required:
        missing = sorted(required - actual)
        extra = sorted(actual - required)
        raise ValueError(f"{label}: key mismatch (missing={missing}, extra={extra})")

    props = schema["properties"]
    for key, spec in props.items():
        val = rec[key]
        types = spec["type"] if isinstance(spec["type"], list) else [spec["type"]]
        if val is None:
            if "null" not in types:
                raise ValueError(f"{label}.{key}: null is not allowed")
            continue
        if isinstance(val, bool):
            if "boolean" not in types:
                raise ValueError(f"{label}.{key}: boolean is not allowed")
            continue
        if isinstance(val, str):
            if "string" not in types:
                raise ValueError(f"{label}.{key}: string is not allowed")
            if "minLength" in spec and len(val) < spec["minLength"]:
                raise ValueError(f"{label}.{key}: shorter than minLength {spec['minLength']}")
            if "enum" in spec and val not in spec["enum"]:
                raise ValueError(f"{label}.{key}: {val!r} not in allowed enum {spec['enum']}")
            if "pattern" in spec and not re.match(spec["pattern"], val):
                raise ValueError(f"{label}.{key}: {val!r} does not match pattern {spec['pattern']}")
            continue
        raise ValueError(f"{label}.{key}: unexpected type {type(val).__name__}")

    # Conditional honest-absence invariant.
    if rec["honest_absence_flag"] is True and rec["attestation_ref"] is not None:
        raise ValueError(f"{label}: honest_absence_flag=true requires attestation_ref=null")
    if rec["honest_absence_flag"] is False and not isinstance(rec["attestation_ref"], str):
        raise ValueError(f"{label}: honest_absence_flag=false requires string attestation_ref")


def _build_validator(schema: dict[str, Any], require_jsonschema: bool):
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        if require_jsonschema:
            raise SystemExit(
                "MISSING DEPENDENCY (honest absence): 'jsonschema' is required with --require-jsonschema"
            )
        print(
            "WARN jsonschema not installed locally; using stdlib fallback validator "
            "(CI enforces full Draft202012Validator)"
        )
        return lambda rec, label: _stdlib_validate(rec, schema, label)

    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    return lambda rec, label: validator.validate(rec)


def _check_markdown_links(md_path: Path) -> int:
    text = md_path.read_text(encoding="utf-8")
    count = 0
    for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target_str = link.split("#", 1)[0]
        if not target_str:
            continue
        target = (md_path.parent / target_str).resolve()
        if not target.exists():
            raise SystemExit(f"Broken relative link in {md_path.relative_to(REPO_ROOT)}: {link}")
        count += 1
    return count


def _check_hook_configs(root: Path) -> None:
    # Antigravity hooks.json
    agy_hooks_path = root / ".agents/hooks.json"
    agy_hooks = json.loads(agy_hooks_path.read_text(encoding="utf-8"))
    assert isinstance(agy_hooks, dict) and agy_hooks, ".agents/hooks.json must be a non-empty object"
    allowed_events = {"SessionStart", "PreToolUse", "PostToolUse", "PreInvocation", "PostInvocation", "Stop"}
    for hook_name, spec in agy_hooks.items():
        assert isinstance(spec, dict), f"Antigravity hook {hook_name!r} must be an object"
        for key in spec:
            assert key == "enabled" or key in allowed_events, (
                f"Unknown event/field {key!r} in Antigravity hook {hook_name!r}"
            )
    print(f"OK .agents/hooks.json ({len(agy_hooks)} named hook(s))")

    # GitHub Copilot hooks JSON
    gh_hooks_path = root / ".github/hooks/tryavarta-hooks.json"
    gh_hooks = json.loads(gh_hooks_path.read_text(encoding="utf-8"))
    assert gh_hooks.get("version") == 1, ".github/hooks/tryavarta-hooks.json must set version=1"
    assert isinstance(gh_hooks.get("hooks"), dict) and gh_hooks["hooks"], (
        ".github/hooks/tryavarta-hooks.json must define a non-empty 'hooks' object"
    )
    print(f"OK .github/hooks/tryavarta-hooks.json ({len(gh_hooks['hooks'])} event(s))")


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        raise SystemExit(f"{path.relative_to(REPO_ROOT)} must not be empty")
    return [json.loads(line) for line in lines]


def verify(require_jsonschema: bool = False) -> None:
    # 1. Honest absence: fail closed if any required file is missing.
    for rel in REQUIRED_FILES:
        if not (REPO_ROOT / rel).is_file():
            raise SystemExit(f"MISSING REQUIRED FILE (honest absence): {rel}")

    # 2. Load and validate UGT schema.
    schema = json.loads((REPO_ROOT / "schemas/ugt-record.schema.json").read_text(encoding="utf-8"))
    validate = _build_validator(schema, require_jsonschema=require_jsonschema)

    # 3. Validate examples/sample_ugt.json and examples/sample_ugt.jsonl parity.
    json_records = json.loads((REPO_ROOT / "examples/sample_ugt.json").read_text(encoding="utf-8"))
    assert isinstance(json_records, list) and json_records, "sample_ugt.json must be a non-empty array"
    for i, rec in enumerate(json_records):
        validate(rec, f"sample_ugt.json[{i}]")
    print(f"OK examples/sample_ugt.json ({len(json_records)} records)")

    jsonl_records = _load_jsonl(REPO_ROOT / "examples/sample_ugt.jsonl")
    for i, rec in enumerate(jsonl_records, start=1):
        validate(rec, f"sample_ugt.jsonl:{i}")
    assert json_records == jsonl_records, "Drift detected: sample_ugt.json and sample_ugt.jsonl differ"
    print(f"OK examples/sample_ugt.jsonl parity ({len(jsonl_records)} records)")

    expected_categories = set(schema["properties"]["category"]["enum"])
    expected_statuses = set(schema["properties"]["status"]["enum"])
    assert {r["category"] for r in json_records} == expected_categories, "Sample category coverage mismatch"
    assert {r["status"] for r in json_records} == expected_statuses, "Sample status coverage mismatch"
    assert any(r["honest_absence_flag"] is True for r in json_records), (
        "Expected at least one honest_absence_flag=true record in sample_ugt.json"
    )

    # 4. Validate real dogfooding ledger (unique IDs for clean upserts).
    ledger_records = _load_jsonl(REPO_ROOT / "ugt/ledger.jsonl")
    seen_ids: set[str] = set()
    for i, rec in enumerate(ledger_records, start=1):
        validate(rec, f"ugt/ledger.jsonl:{i}")
        rec_id = rec["id"]
        if rec_id in seen_ids:
            raise SystemExit(
                f"Duplicate UGT ID in ugt/ledger.jsonl: {rec_id} (upsert in place instead of duplicating)"
            )
        seen_ids.add(rec_id)
    print(f"OK ugt/ledger.jsonl ({len(ledger_records)} unique records)")

    # 5. Validate HTML explainer drift and interactive bindings.
    html = (REPO_ROOT / "docs/enterprise_verification_engineering.html").read_text(encoding="utf-8")
    m_ugt = re.search(r'id="ugt-jsonl-block"[^>]*>(.*?)</pre>', html, re.S)
    assert m_ugt, "Embedded #ugt-jsonl-block not found in HTML"
    embedded_rec = json.loads(m_ugt.group(1))
    validate(embedded_rec, "html#ugt-jsonl-block")
    matching = [r for r in json_records if r["id"] == embedded_rec["id"]]
    assert matching and matching[0] == embedded_rec, (
        f"Drift detected: embedded HTML record {embedded_rec['id']} differs from examples/sample_ugt.json"
    )
    print(f"OK HTML #ugt-jsonl-block matches sample_ugt.json ({embedded_rec['id']})")

    for cat in sorted(expected_categories):
        assert f"<code>{cat}</code>" in html, f"Category missing from HTML taxonomy table: {cat}"
    print(f"OK All {len(expected_categories)} taxonomy categories present in HTML")

    svg_open = html.count("<svg")
    svg_close = html.count("</svg>")
    assert svg_open == svg_close and svg_open > 0, f"Unbalanced SVG tags: {svg_open} vs {svg_close}"
    print(f"OK Balanced SVG tags ({svg_open})")

    m_nodes = re.search(r"var NODES = \{(.*?)\n      \};", html, re.S)
    assert m_nodes, "NODES definition not found in HTML script"
    valid_node_ids = set(re.findall(r'"([a-z0-9-]+)":\s*\{', m_nodes.group(1)))
    used_node_ids = set(re.findall(r'data-node="([^"]+)"', html))
    missing_nodes = used_node_ids - valid_node_ids
    assert not missing_nodes, f"Unknown data-node references in HTML: {sorted(missing_nodes)}"
    print(f"OK All {len(used_node_ids)} data-node references valid")

    copy_targets = re.findall(r'data-copy-target="([^"]+)"', html)
    for target in copy_targets:
        assert f'id="{target}"' in html, f"Missing copy target id in HTML: {target}"
    print(f"OK All {len(copy_targets)} data-copy-target IDs exist")

    # 6. Validate agent hook configuration files.
    _check_hook_configs(REPO_ROOT)

    # 7. Validate relative markdown links in README.md and agents.md.
    for md in ("README.md", "agents.md"):
        n_links = _check_markdown_links(REPO_ROOT / md)
        print(f"OK {md} relative links ({n_links})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Tryāvarta contracts, UGT ledger, hooks, and explainer.")
    parser.add_argument(
        "--require-jsonschema",
        action="store_true",
        help="Fail closed if the jsonschema package is not installed.",
    )
    args = parser.parse_args()
    verify(require_jsonschema=args.require_jsonschema)
    return 0


if __name__ == "__main__":
    sys.exit(main())
