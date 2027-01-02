#!/usr/bin/env python3
"""Canonical deterministic verifier for the Tryāvarta repository.

Shared across local development, agent hooks (Antigravity / GitHub Copilot),
Git hooks, and CI (.github/workflows/verify.yml) so rules live in one place.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tokenize
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from build_world_graph import build_graph  # noqa: E402
from capture_transcript import scan_for_secrets  # noqa: E402

REQUIRED_FILES = (
    "schemas/ugt-record.schema.json",
    "schemas/transcript-session.schema.json",
    "schemas/adr-record.schema.json",
    "schemas/rtm-entry.schema.json",
    "schemas/world-graph.schema.json",
    "examples/sample_ugt.json",
    "examples/sample_ugt.jsonl",
    "ugt/ledger.jsonl",
    "adrs/index.jsonl",
    "adrs/adr-template.md",
    "transcripts/index.jsonl",
    "world-graph/rtm.jsonl",
    "world-graph/graph.json",
    "docs/enterprise_verification_engineering.html",
    "docs/dashboard.html",
    "docs/intent_first_development.html",
    "docs/assessment.html",
    "docs/radar.html",
    "docs/agent-implementation-guide.md",
    "docs/rfd-summary.md",
    "docs/og-preview.png",
    "agents.md",
    "README.md",
    ".agents/hooks.json",
    ".agents/rules/tryavarta.md",
    ".github/copilot-instructions.md",
    ".github/hooks/tryavarta-hooks.json",
    ".githooks/commit-msg",
    ".githooks/pre-commit",
    ".githooks/pre-push",
    "tests/test_pages_e2e.py",
    "scripts/audit_lean_formal.py",
    "scripts/lean_formal_inspector.lean",
    "tests/test_lean_audit.py",
    "schemas/change-event.schema.json",
    "scripts/build_metrics.py",
    "metrics/change-events.jsonl",
    "specs/srs/SRS-tryavarta.md",
    "specs/srs/requirements.ears.jsonl",
    "specs/hld/HLD-tryavarta.md",
    "specs/lld/LLD-verifier-and-observatory.md",
    "specs/tp/TP-tryavarta.md",
    "specs/tp/test-cases.jsonl",
    "specs/formal/TryavartaPolicy.lean",
    "specs/ui/design.md",
    "specs/ui/ia.md",
    "CONTRIBUTING.md",
    ".github/ISSUE_TEMPLATE/config.yml",
    ".github/ISSUE_TEMPLATE/rfd-feedback.yml",
    ".github/ISSUE_TEMPLATE/spec-change-proposal.yml",
    ".github/ISSUE_TEMPLATE/ugt-gap-report.yml",
    "schemas/agent-run.schema.json",
    "scripts/build_agent_runs.py",
    "metrics/agent-runs.jsonl",
    "tests/exp_a_spec_vacuity.py",
    "tests/exp_b_boundary_exhaustion.py",
    "tests/exp_c_lean_differential.py",
    "tests/exp_d_contract_gaming_redteam.py",
    "SECURITY.md",
    "conformance/README.md",
    "conformance/CLEAN_ROOM_SPEC.md",
    "conformance/run_conformance.py",
    "tests/exp_e_mutation_testing.py",
    "tests/exp_f_cross_runtime_fuzz.py",
    "tests/exp_g_evidence_freshness.py",
    "tests/exp_i_concurrency_model.py",
    "schemas/handoff-record.schema.json",
    "handoff/active.jsonl",
    "scripts/handoff.py",
    "tests/exp_m_handoff_contract.py",
    "tests/exp_n_nesyops_contracts.py",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _stdlib_validate_value(val: Any, spec: dict[str, Any], label: str) -> None:
    if "const" in spec and val != spec["const"]:
        raise ValueError(f"{label}: expected const {spec['const']!r}, got {val!r}")
    if "enum" in spec and val not in spec["enum"]:
        raise ValueError(f"{label}: {val!r} not in allowed enum {spec['enum']}")
    if "type" in spec:
        types = spec["type"] if isinstance(spec["type"], list) else [spec["type"]]
        if val is None:
            if "null" not in types:
                raise ValueError(f"{label}: null is not allowed")
            return
        if isinstance(val, bool):
            if "boolean" not in types:
                raise ValueError(f"{label}: boolean is not allowed")
            return
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            if isinstance(val, float) and "number" not in types:
                raise ValueError(f"{label}: float is not allowed")
            if isinstance(val, int) and "integer" not in types and "number" not in types:
                raise ValueError(f"{label}: integer is not allowed")
            if "minimum" in spec and val < spec["minimum"]:
                raise ValueError(f"{label}: {val} < minimum {spec['minimum']}")
            return
        if isinstance(val, str):
            if "string" not in types:
                raise ValueError(f"{label}: string is not allowed")
            if "minLength" in spec and len(val) < spec["minLength"]:
                raise ValueError(f"{label}: shorter than minLength {spec['minLength']}")
            if "pattern" in spec and not re.match(spec["pattern"], val):
                raise ValueError(f"{label}: {val!r} does not match pattern {spec['pattern']}")
            return
        if isinstance(val, list):
            if "array" not in types:
                raise ValueError(f"{label}: array is not allowed")
            if "minItems" in spec and len(val) < spec["minItems"]:
                raise ValueError(f"{label}: fewer than minItems {spec['minItems']}")
            if spec.get("uniqueItems") and len(set(json.dumps(x, sort_keys=True) for x in val)) != len(val):
                raise ValueError(f"{label}: duplicate items not allowed")
            item_spec = spec.get("items")
            if isinstance(item_spec, dict):
                for idx, item in enumerate(val):
                    _stdlib_validate_value(item, item_spec, f"{label}[{idx}]")
            return
        if isinstance(val, dict):
            if "object" not in types:
                raise ValueError(f"{label}: object is not allowed")
            _stdlib_validate_obj(val, spec, label)
            return
        raise ValueError(f"{label}: unexpected type {type(val).__name__}")
    if isinstance(val, dict) and any(k in spec for k in ("properties", "required", "allOf", "additionalProperties")):
        _stdlib_validate_obj(val, spec, label)


def _stdlib_matches(rec: Any, subschema: dict[str, Any]) -> bool:
    try:
        if isinstance(rec, dict) and "type" not in subschema:
            _stdlib_validate_obj(rec, subschema, "_if")
        else:
            _stdlib_validate_value(rec, subschema, "_if")
        return True
    except ValueError:
        return False


def _stdlib_validate_obj(rec: Any, schema: dict[str, Any], label: str) -> None:
    if not isinstance(rec, dict):
        raise ValueError(f"{label}: expected JSON object")
    required = set(schema.get("required", []))
    props = schema.get("properties", {})
    missing = sorted(required - set(rec.keys()))
    if missing:
        raise ValueError(f"{label}: missing required keys {missing}")
    if schema.get("additionalProperties") is False:
        extra = sorted(set(rec.keys()) - set(props.keys()))
        if extra:
            raise ValueError(f"{label}: unexpected keys {extra}")
    for key, val in rec.items():
        if key in props:
            _stdlib_validate_value(val, props[key], f"{label}.{key}")

    for idx, sub in enumerate(schema.get("allOf", [])):
        if not isinstance(sub, dict):
            continue
        if "if" in sub:
            branch = sub.get("then") if _stdlib_matches(rec, sub["if"]) else sub.get("else")
            if isinstance(branch, dict):
                _stdlib_validate_obj(rec, branch, f"{label}.allOf[{idx}]")
        else:
            _stdlib_validate_obj(rec, sub, f"{label}.allOf[{idx}]")


def _build_validator(schema_rel: str, require_jsonschema: bool):
    schema = json.loads((REPO_ROOT / schema_rel).read_text(encoding="utf-8"))
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        if require_jsonschema:
            raise SystemExit(
                "MISSING DEPENDENCY (honest absence): 'jsonschema' is required with --require-jsonschema"
            )
        return schema, (lambda rec, label: _stdlib_validate_obj(rec, schema, label)), False

    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    return schema, (lambda rec, label: validator.validate(rec)), True


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        raise SystemExit(f"{path.relative_to(REPO_ROOT)} must not be empty")
    return [json.loads(line) for line in lines]


def _is_shallow_git_repo() -> bool:
    res = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return res.returncode == 0 and res.stdout.strip() == "true"


def _verify_git_commit_exists(sha: str, label: str, enforce_history: bool) -> None:
    if not enforce_history:
        return
    res = subprocess.run(
        ["git", "cat-file", "-t", sha],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or res.stdout.strip() != "commit":
        raise SystemExit(f"{label}: commit SHA {sha} does not exist in git history")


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


def _check_hook_configs() -> None:
    agy_hooks = json.loads((REPO_ROOT / ".agents/hooks.json").read_text(encoding="utf-8"))
    assert isinstance(agy_hooks, dict) and agy_hooks, ".agents/hooks.json must be a non-empty object"
    allowed_events = {"SessionStart", "PreToolUse", "PostToolUse", "PreInvocation", "PostInvocation", "Stop"}
    for hook_name, spec in agy_hooks.items():
        assert isinstance(spec, dict), f"Antigravity hook {hook_name!r} must be an object"
        for key in spec:
            assert key == "enabled" or key in allowed_events, (
                f"Unknown event/field {key!r} in Antigravity hook {hook_name!r}"
            )
    assert "Stop" in agy_hooks.get("tryavarta-dogfooding", {}), (
        "Antigravity hooks must include a Stop handler for verbatim transcript capture"
    )
    print(f"OK .agents/hooks.json ({len(agy_hooks)} named hook(s), includes Stop)")

    gh_hooks = json.loads((REPO_ROOT / ".github/hooks/tryavarta-hooks.json").read_text(encoding="utf-8"))
    assert gh_hooks.get("version") == 1, ".github/hooks/tryavarta-hooks.json must set version=1"
    hooks_obj = gh_hooks.get("hooks")
    assert isinstance(hooks_obj, dict) and hooks_obj, (
        ".github/hooks/tryavarta-hooks.json must define a non-empty 'hooks' object"
    )
    for required_event in ("sessionStart", "preToolUse", "agentStop", "sessionEnd"):
        assert required_event in hooks_obj, (
            f".github/hooks/tryavarta-hooks.json missing {required_event}"
        )
    print(f"OK .github/hooks/tryavarta-hooks.json ({len(hooks_obj)} event(s))")


def verify(require_jsonschema: bool = False, check_remote_tags: bool = False) -> None:
    # 1. Honest absence: fail closed if any required file is missing.
    for rel in REQUIRED_FILES:
        if not (REPO_ROOT / rel).is_file():
            raise SystemExit(f"MISSING REQUIRED FILE (honest absence): {rel}")

    # 2. Load validators for all 5 normative schemas.
    ugt_schema, validate_ugt, using_jsonschema = _build_validator(
        "schemas/ugt-record.schema.json", require_jsonschema
    )
    _, validate_trn, _ = _build_validator("schemas/transcript-session.schema.json", require_jsonschema)
    _, validate_adr, _ = _build_validator("schemas/adr-record.schema.json", require_jsonschema)
    _, validate_rtm, _ = _build_validator("schemas/rtm-entry.schema.json", require_jsonschema)
    _, validate_wg, _ = _build_validator("schemas/world-graph.schema.json", require_jsonschema)

    if not using_jsonschema:
        print(
            "WARN jsonschema not installed locally; using stdlib fallback validator "
            "(CI enforces full Draft202012Validator)"
        )

    enforce_commit_history = not _is_shallow_git_repo()

    # 3. Validate examples/sample_ugt.json and examples/sample_ugt.jsonl parity.
    json_records = json.loads((REPO_ROOT / "examples/sample_ugt.json").read_text(encoding="utf-8"))
    assert isinstance(json_records, list) and json_records, "sample_ugt.json must be a non-empty array"
    for i, rec in enumerate(json_records):
        validate_ugt(rec, f"sample_ugt.json[{i}]")
    jsonl_records = _load_jsonl(REPO_ROOT / "examples/sample_ugt.jsonl")
    for i, rec in enumerate(jsonl_records, start=1):
        validate_ugt(rec, f"sample_ugt.jsonl:{i}")
    assert json_records == jsonl_records, "Drift detected: sample_ugt.json and sample_ugt.jsonl differ"
    expected_categories = set(ugt_schema["properties"]["category"]["enum"])
    expected_statuses = set(ugt_schema["properties"]["status"]["enum"])
    assert {r["category"] for r in json_records} == expected_categories, "Sample category coverage mismatch"
    assert {r["status"] for r in json_records} == expected_statuses, "Sample status coverage mismatch"
    assert any(r["honest_absence_flag"] is True for r in json_records), (
        "Expected at least one honest_absence_flag=true record in sample_ugt.json"
    )
    print(f"OK examples/sample_ugt.json & .jsonl parity ({len(json_records)} records)")

    # 4. Validate verbatim transcripts (schema, 1:1 file parity, SHA-256, JSONL validity, secret scan).
    trn_records = _load_jsonl(REPO_ROOT / "transcripts/index.jsonl")
    session_ids: set[str] = set()
    indexed_trn_files: set[str] = set()
    for i, trn in enumerate(trn_records, start=1):
        validate_trn(trn, f"transcripts/index.jsonl:{i}")
        sid = trn["session_id"]
        assert sid not in session_ids, f"Duplicate session_id in transcripts/index.jsonl: {sid}"
        session_ids.add(sid)
        tpath = REPO_ROOT / trn["transcript_path"]
        assert tpath.is_file(), f"Transcript file missing for {sid}: {trn['transcript_path']}"
        indexed_trn_files.add(trn["transcript_path"])
        actual_sha = _sha256_file(tpath)
        assert actual_sha == trn["transcript_sha256"], (
            f"SHA-256 mismatch for {trn['transcript_path']}: index={trn['transcript_sha256']} actual={actual_sha}"
        )
        raw_text = tpath.read_text(encoding="utf-8")
        lines = [line for line in raw_text.splitlines() if line.strip()]
        assert lines, f"Transcript file is empty: {trn['transcript_path']}"
        parsed_rows: list[dict[str, Any]] = []
        for ln_no, line in enumerate(lines, start=1):
            try:
                parsed_rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Invalid JSONL in {trn['transcript_path']}:{ln_no}: {exc}")
        # Enforce honest capture_mode / verbatim_scope parity between index.jsonl and session file (UGT-TRV-026).
        if parsed_rows and parsed_rows[0].get("type") == "session_meta":
            meta = parsed_rows[0]
            assert meta.get("capture_mode") == trn["capture_mode"], (
                f"Transcript {sid}: session_meta capture_mode {meta.get('capture_mode')!r} != index {trn['capture_mode']!r}"
            )
            assert meta.get("verbatim_scope") == trn["verbatim_scope"], (
                f"Transcript {sid}: session_meta verbatim_scope {meta.get('verbatim_scope')!r} != index {trn['verbatim_scope']!r}"
            )
        msgs = [r for r in parsed_rows if r.get("type") == "message"]
        if trn["capture_mode"] == "in_session_summary":
            asst_msgs = [m for m in msgs if m.get("role") == "assistant"]
            assert any(m.get("verbatim") is False for m in asst_msgs), (
                f"Transcript {sid}: in_session_summary requires at least one assistant message with verbatim=false (UGT-TRV-026)"
            )
        elif trn["capture_mode"] == "in_session_verbatim":
            assert all(m.get("verbatim") is not False for m in msgs), (
                f"Transcript {sid}: in_session_verbatim cannot contain messages with verbatim=false (UGT-TRV-026)"
            )
        secret_hits = scan_for_secrets(raw_text)
        if secret_hits:
            raise SystemExit(
                f"SECRET DETECTED in {trn['transcript_path']}: {', '.join(secret_hits)}"
            )
        for sha in trn["related_commits"]:
            _verify_git_commit_exists(sha, f"transcripts/index.jsonl:{sid}", enforce_commit_history)

    disk_trn_files = {
        p.relative_to(REPO_ROOT).as_posix() for p in (REPO_ROOT / "transcripts/sessions").glob("*.jsonl")
    }
    assert disk_trn_files == indexed_trn_files, (
        f"Unindexed or missing transcript files: disk-only={sorted(disk_trn_files - indexed_trn_files)}, "
        f"index-only={sorted(indexed_trn_files - disk_trn_files)}"
    )
    print(f"OK transcripts/index.jsonl & session files ({len(trn_records)} session(s), mode/verbatim parity & secret scan clean)")

    # 5. Validate ADRs (schema, 1:1 file parity, SHA-256, markdown links).
    adr_records = _load_jsonl(REPO_ROOT / "adrs/index.jsonl")
    adr_ids: set[str] = set()
    indexed_adr_files: set[str] = set()
    for i, adr in enumerate(adr_records, start=1):
        validate_adr(adr, f"adrs/index.jsonl:{i}")
        aid = adr["id"]
        assert aid not in adr_ids, f"Duplicate ADR id in adrs/index.jsonl: {aid}"
        adr_ids.add(aid)
        apath = REPO_ROOT / adr["file"]
        assert apath.is_file(), f"ADR markdown file missing for {aid}: {adr['file']}"
        indexed_adr_files.add(adr["file"])
        actual_sha = _sha256_file(apath)
        assert actual_sha == adr["file_sha256"], (
            f"SHA-256 mismatch for {adr['file']}: index={adr['file_sha256']} actual={actual_sha}"
        )
        _check_markdown_links(apath)
        adr_num = int(aid.split("-")[1])
        if adr_num >= 12:
            adr_text = apath.read_text(encoding="utf-8")
            assert "## Considered Options" in adr_text, f"{aid} must include '## Considered Options' (MADR 4.0 Minimal)"
            assert "## Confirmation" in adr_text, f"{aid} must include '## Confirmation' (MADR 4.0 Minimal)"
        for sha in adr["commits"]:
            _verify_git_commit_exists(sha, f"adrs/index.jsonl:{aid}", enforce_commit_history)

    disk_adr_files = {p.relative_to(REPO_ROOT).as_posix() for p in (REPO_ROOT / "adrs").glob("ADR-*.md")}
    assert disk_adr_files == indexed_adr_files, (
        f"ADR index mismatch: disk-only={sorted(disk_adr_files - indexed_adr_files)}, "
        f"index-only={sorted(indexed_adr_files - disk_adr_files)}"
    )
    print(f"OK adrs/index.jsonl & ADR markdown files ({len(adr_records)} ADR(s))")

    # 6. Validate UGT ledger (unique IDs + attestation commit check).
    ugt_records = _load_jsonl(REPO_ROOT / "ugt/ledger.jsonl")
    ugt_ids: set[str] = set()
    for i, ugt in enumerate(ugt_records, start=1):
        validate_ugt(ugt, f"ugt/ledger.jsonl:{i}")
        uid = ugt["id"]
        assert uid not in ugt_ids, f"Duplicate UGT ID in ugt/ledger.jsonl: {uid}"
        ugt_ids.add(uid)
        att = ugt.get("attestation_ref")
        if isinstance(att, str) and att.startswith("git:commit:sha256:"):
            _verify_git_commit_exists(att.split(":")[-1], f"ugt/ledger.jsonl:{uid}", enforce_commit_history)
        capa = ugt.get("capa")
        if isinstance(capa, dict) and ugt["status"] == "promoted":
            voe = capa["verification_of_effectiveness"]
            assert voe["status"] == "verified" and isinstance(voe["evidence_ref"], str), (
                f"UGT {uid} is promoted with CAPA but verification_of_effectiveness is not verified with evidence_ref"
            )
        ev_hashes = ugt.get("evidence_hashes")
        if isinstance(ev_hashes, dict):
            for rel, digest in ev_hashes.items():
                assert isinstance(digest, str) and re.match(r"^[0-9a-f]{64}$", digest), (
                    f"UGT {uid}: evidence_hashes[{rel}] must be a 64-hex SHA-256 digest"
                )
                target = (REPO_ROOT / rel).resolve()
                target.relative_to(REPO_ROOT.resolve())
                assert target.is_file(), f"UGT {uid}: evidence_hashes target missing: {rel}"
                actual_sha = _sha256_file(target)
                assert actual_sha == digest, (
                    f"UGT {uid}: PA evidence_hashes drift (oracle rot) on {rel}: "
                    f"expected {digest[:12]}..., got {actual_sha[:12]}..."
                )
    print(f"OK ugt/ledger.jsonl ({len(ugt_records)} unique records)")

    # 7. Cross-reference integrity across Transcripts, ADRs, UGT, and RTM.
    for trn in trn_records:
        for aid in trn["related_adrs"]:
            assert aid in adr_ids, f"Transcript {trn['session_id']} references unknown ADR {aid}"
        for uid in trn["related_ugt_ids"]:
            assert uid in ugt_ids, f"Transcript {trn['session_id']} references unknown UGT {uid}"
    for adr in adr_records:
        for sid in adr["session_ids"]:
            assert sid in session_ids, f"ADR {adr['id']} references unknown session {sid}"
        for uid in adr["ugt_ids"]:
            assert uid in ugt_ids, f"ADR {adr['id']} references unknown UGT {uid}"
        for art in adr["artifacts"]:
            assert (REPO_ROOT / art).exists(), f"ADR {adr['id']} governs missing artifact {art}"
    for ugt in ugt_records:
        for sid in ugt.get("session_ids", []):
            assert sid in session_ids, f"UGT {ugt['id']} references unknown session {sid}"
        for aid in ugt.get("related_adrs", []):
            assert aid in adr_ids, f"UGT {ugt['id']} references unknown ADR {aid}"
        for art in ugt.get("related_artifacts", []):
            assert (REPO_ROOT / art).exists(), f"UGT {ugt['id']} references missing artifact {art}"

    rtm_records = _load_jsonl(REPO_ROOT / "world-graph/rtm.jsonl")
    req_ids: set[str] = set()
    for i, req in enumerate(rtm_records, start=1):
        validate_rtm(req, f"world-graph/rtm.jsonl:{i}")
        rid = req["id"]
        assert rid not in req_ids, f"Duplicate REQ ID in world-graph/rtm.jsonl: {rid}"
        req_ids.add(rid)
        for art in req["implementing_artifacts"]:
            assert (REPO_ROOT / art).exists(), f"RTM {rid} references missing artifact {art}"
        for aid in req["adr_ids"]:
            assert aid in adr_ids, f"RTM {rid} references unknown ADR {aid}"
        for uid in req["ugt_ids"]:
            assert uid in ugt_ids, f"RTM {rid} references unknown UGT {uid}"
        for sid in req["session_ids"]:
            assert sid in session_ids, f"RTM {rid} references unknown session {sid}"
    print(f"OK world-graph/rtm.jsonl & cross-reference integrity ({len(rtm_records)} requirement(s))")

    # 8. Validate world-graph/graph.json schema & zero drift against build_world_graph.py.
    actual_graph = json.loads((REPO_ROOT / "world-graph/graph.json").read_text(encoding="utf-8"))
    validate_wg(actual_graph, "world-graph/graph.json")
    expected_graph = build_graph()
    graph_parity_mode = "zero drift"
    if actual_graph != expected_graph:
        from build_world_graph import pre_head_history_rev

        prev_rev = pre_head_history_rev()
        if prev_rev and actual_graph == build_graph(history_rev=prev_rev):
            graph_parity_mode = f"pre-{prev_rev} parity (new file committed in HEAD)"
        else:
            raise AssertionError(
                "Drift detected in world-graph/graph.json; run `python3 scripts/build_world_graph.py --write`"
            )
    node_ids = {n["id"] for n in actual_graph["nodes"]}
    for edge in actual_graph["edges"]:
        assert edge["from"] in node_ids, f"Dangling World Graph edge source: {edge['from']}"
        assert edge["to"] in node_ids, f"Dangling World Graph edge target: {edge['to']}"
    print(
        f"OK world-graph/graph.json ({actual_graph['summary']['node_count']} nodes, "
        f"{actual_graph['summary']['edge_count']} edges, {graph_parity_mode})"
    )

    # 9. Validate HTML explainer drift and interactive bindings.
    html = (REPO_ROOT / "docs/enterprise_verification_engineering.html").read_text(encoding="utf-8")
    m_ugt = re.search(r'id="ugt-jsonl-block"[^>]*>(.*?)</pre>', html, re.S)
    assert m_ugt, "Embedded #ugt-jsonl-block not found in HTML"
    embedded_rec = json.loads(m_ugt.group(1))
    validate_ugt(embedded_rec, "html#ugt-jsonl-block")
    matching = [r for r in json_records if r["id"] == embedded_rec["id"]]
    assert matching and matching[0] == embedded_rec, (
        f"Drift detected: embedded HTML record {embedded_rec['id']} differs from examples/sample_ugt.json"
    )
    for cat in sorted(expected_categories):
        assert f"<code>{cat}</code>" in html, f"Category missing from HTML taxonomy table: {cat}"
    svg_open = html.count("<svg")
    svg_close = html.count("</svg>")
    assert svg_open == svg_close and svg_open > 0, f"Unbalanced SVG tags: {svg_open} vs {svg_close}"
    m_nodes = re.search(r"var NODES = \{(.*?)\n      \};", html, re.S)
    assert m_nodes, "NODES definition not found in HTML script"
    valid_node_ids = set(re.findall(r'"([a-z0-9-]+)":\s*\{', m_nodes.group(1)))
    used_node_ids = set(re.findall(r'data-node="([^"]+)"', html))
    missing_nodes = used_node_ids - valid_node_ids
    assert not missing_nodes, f"Unknown data-node references in HTML: {sorted(missing_nodes)}"
    copy_targets = re.findall(r'data-copy-target="([^"]+)"', html)
    for target in copy_targets:
        assert f'id="{target}"' in html, f"Missing copy target id in HTML: {target}"
    for og_tag in ('property="og:title"', 'property="og:description"', 'property="og:image"', 'name="twitter:card"'):
        assert og_tag in html, f"Missing {og_tag} metadata in docs/enterprise_verification_engineering.html"
    assert "https://github.com/scorpfromhell/tryavarta/discussions" in html, (
        "Missing GitHub Discussions CTA in docs/enterprise_verification_engineering.html"
    )
    oq_discuss_count = html.count('class="oq-discuss-link"')
    assert oq_discuss_count == 9, f"Expected 9 Open Question discussion links, found {oq_discuss_count}"
    print(f"OK HTML explainer checks ({svg_open} SVGs, {len(used_node_ids)} data-nodes, {len(copy_targets)} copy targets, {oq_discuss_count} OQ discussion links)")

    dash_html = (REPO_ROOT / "docs/dashboard.html").read_text(encoding="utf-8")
    assert dash_html.count("<script") == dash_html.count("</script>") > 0, "Unbalanced <script> tags in docs/dashboard.html"
    assert not scan_for_secrets(dash_html), "Secret pattern detected in docs/dashboard.html"
    assert "TryavartaTools" in dash_html and "registerTool" in dash_html, "WebMCP tool registry missing in docs/dashboard.html"
    assert "isDirectSqlPrompt" in dash_html and "^(select|with|show|describe)" not in dash_html, (
        "Naive SQL intent regex detected in docs/dashboard.html (UGT-TRV-012)"
    )
    assert "DEFECT_SIGNAL_SOURCES" in dash_html and 'id="ugt-signal-filter"' in dash_html, (
        "DRE signal_source isolation or #ugt-signal-filter missing in docs/dashboard.html (UGT-TRV-022)"
    )
    for roi_id in ("kpi-dre", "kpi-avoided", "chart-gate-shift", "roi-tbody", "kellogg-logic-model", "kpi-manual-hours", "wg-time-slider"):
        assert f'id="{roi_id}"' in dash_html, f"Missing ROI/Evolution telemetry element id={roi_id!r} in docs/dashboard.html"
    for og_tag in ('property="og:title"', 'property="og:description"', 'property="og:image"', 'name="twitter:card"'):
        assert og_tag in dash_html, f"Missing {og_tag} metadata in docs/dashboard.html"
    assert "https://github.com/scorpfromhell/tryavarta/discussions" in dash_html, (
        "Missing GitHub Discussions link in docs/dashboard.html"
    )
    og_bytes = (REPO_ROOT / "docs/og-preview.png").read_bytes()
    assert og_bytes.startswith(b"\x89PNG\r\n\x1a\n") and len(og_bytes) > 1000, "Invalid or empty docs/og-preview.png"
    hybrid_html = (REPO_ROOT / "docs/intent_first_development.html").read_text(encoding="utf-8")
    assert hybrid_html.count("<script") == hybrid_html.count("</script>") > 0, "Unbalanced <script> tags in docs/intent_first_development.html"
    assert hybrid_html.count("<svg") == hybrid_html.count("</svg>") > 0, "Unbalanced <svg> tags in docs/intent_first_development.html"
    assert not scan_for_secrets(hybrid_html), "Secret pattern detected in docs/intent_first_development.html"
    for og_tag in ('property="og:title"', 'property="og:description"', 'property="og:image"', 'name="twitter:card"'):
        assert og_tag in hybrid_html, f"Missing {og_tag} metadata in docs/intent_first_development.html"
    for marker in ("https://github.com/scorpfromhell/SDD", "experiments/clean-room-regen-plan.md", "https://github.com/scorpfromhell/tryavarta/discussions"):
        assert marker in hybrid_html, f"Missing {marker} link in docs/intent_first_development.html"
    for target in re.findall(r'data-copy-target="([^"]+)"', hybrid_html):
        assert f'id="{target}"' in hybrid_html, f"Missing copy target id in intent_first_development.html: {target}"
    print("OK HTML dashboard & discovery checks (balanced scripts, secret scan clean, WebMCP registry, SQL routing, ROI, Kellogg, OG preview, hybrid explainer)")
    _check_pages_staging_parity()

    # 10. Validate metrics/change-events.jsonl & metrics/agent-runs.jsonl schema & parity.
    _, validate_ce, _ = _build_validator("schemas/change-event.schema.json", require_jsonschema)
    ce_records = _load_jsonl(REPO_ROOT / "metrics/change-events.jsonl")
    for idx, ce in enumerate(ce_records, start=1):
        validate_ce(ce, f"metrics/change-events.jsonl:{idx}")
    shallow_res = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if shallow_res.returncode == 0 and shallow_res.stdout.strip() == "true":
        print(
            "WARN Shallow Git repository detected; run `git fetch --unshallow --tags origin` "
            "so metrics/world-graph history matches CI fetch-depth: 0 (UGT-TRV-006)",
            file=sys.stderr,
        )
    if not os.environ.get("CI"):
        hp_res = subprocess.run(
            ["git", "config", "--get", "core.hooksPath"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        if hp_res.returncode != 0 or hp_res.stdout.strip() != ".githooks":
            print(
                "WARN Local git core.hooksPath is not '.githooks'; run `git config core.hooksPath .githooks` "
                "so local pre-commit/commit-msg/pre-push CAPA seatbelts run (UGT-TRV-018 C4)",
                file=sys.stderr,
            )
    ce_res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/build_metrics.py"), "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert ce_res.returncode == 0, f"metrics/change-events.jsonl drift: {ce_res.stderr or ce_res.stdout}"
    print(f"OK metrics/change-events.jsonl ({len(ce_records)} commit event(s), zero drift)")

    _, validate_ar, _ = _build_validator("schemas/agent-run.schema.json", require_jsonschema)
    ar_records = _load_jsonl(REPO_ROOT / "metrics/agent-runs.jsonl")
    for idx, ar in enumerate(ar_records, start=1):
        validate_ar(ar, f"metrics/agent-runs.jsonl:{idx}")
    ar_res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/build_agent_runs.py"), "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert ar_res.returncode == 0, f"metrics/agent-runs.jsonl drift: {ar_res.stderr or ar_res.stdout}"
    for builder_rel in ("scripts/build_metrics.py", "scripts/build_agent_runs.py"):
        assert '"--no-merges"' in (REPO_ROOT / builder_rel).read_text(encoding="utf-8"), (
            f"{builder_rel} must pass --no-merges to git log so synthetic PR merge commits do not cause drift (UGT-TRV-016)"
        )
    print(f"OK metrics/agent-runs.jsonl ({len(ar_records)} session run(s), parity verified)")

    # 10b. Validate handoff/active.jsonl schema, unique IDs, secret hygiene, and CLI verify (ADR-0022 / REQ-042).
    _, validate_hnd, _ = _build_validator("schemas/handoff-record.schema.json", require_jsonschema)
    hnd_path = REPO_ROOT / "handoff/active.jsonl"
    hnd_raw = hnd_path.read_text(encoding="utf-8")
    assert not scan_for_secrets(hnd_raw), "Secret pattern detected in handoff/active.jsonl"
    hnd_records = _load_jsonl(hnd_path)
    hnd_ids: set[str] = set()
    for idx, hnd in enumerate(hnd_records, start=1):
        validate_hnd(hnd, f"handoff/active.jsonl:{idx}")
        hid = hnd["id"]
        assert hid not in hnd_ids, f"Duplicate handoff ID in handoff/active.jsonl: {hid}"
        hnd_ids.add(hid)
        for sid in hnd.get("session_ids") or []:
            assert sid in session_ids, f"handoff/active.jsonl:{idx} references unknown session_id {sid}"
        for ugt_id in hnd.get("open_ugts") or []:
            assert ugt_id in ugt_ids, f"handoff/active.jsonl:{idx} references unknown open_ugts ID {ugt_id}"
        for adr_id in hnd.get("open_adrs") or []:
            assert adr_id in adr_ids, f"handoff/active.jsonl:{idx} references unknown open_adrs ID {adr_id}"
        for req_id in hnd.get("open_reqs") or []:
            assert req_id in req_ids, f"handoff/active.jsonl:{idx} references unknown open_reqs ID {req_id}"
    hnd_res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/handoff.py"), "verify", "--file", str(hnd_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert hnd_res.returncode == 0, f"handoff/active.jsonl verify failed: {hnd_res.stderr or hnd_res.stdout}"
    print(f"OK handoff/active.jsonl ({len(hnd_records)} handoff record(s), schema & CLI verified)")

    # 11. Validate formal specs (EARS + INCOSE GtWR lint + 1:1 SRS <-> RTM <-> TP traceability).
    ears_reqs = _load_jsonl(REPO_ROOT / "specs/srs/requirements.ears.jsonl")
    tp_cases = _load_jsonl(REPO_ROOT / "specs/tp/test-cases.jsonl")
    gtwr_banned = ("tbd", "etc.", "and/or", "user-friendly", "as appropriate", "adequate", "minimize", "maximize")
    ears_prefixes = {
        "ubiquitous": "",
        "event_driven": "When ",
        "state_driven": "While ",
        "unwanted_behavior": "If ",
        "optional_feature": "Where ",
    }
    srs_ids: set[str] = set()
    for r in ears_reqs:
        rid = r["id"]
        assert rid not in srs_ids, f"Duplicate SRS REQ ID: {rid}"
        srs_ids.add(rid)
        pat = r["ears_pattern"]
        assert pat in ears_prefixes, f"Invalid EARS pattern {pat!r} on {rid}"
        stmt = r["statement"]
        assert stmt.startswith(ears_prefixes[pat]), f"{rid} ({pat}) must start with {ears_prefixes[pat]!r}"
        assert " shall " in stmt, f"{rid} violates INCOSE GtWR singularity (missing ' shall ')"
        low_stmt = stmt.lower()
        for bad in gtwr_banned:
            assert bad not in low_stmt, f"{rid} contains INCOSE GtWR banned term {bad!r}"
    assert srs_ids == req_ids, f"SRS vs RTM mismatch: srs-only={srs_ids - req_ids}, rtm-only={req_ids - srs_ids}"
    tc_req_ids = {tc["req_id"] for tc in tp_cases}
    assert tc_req_ids == req_ids, f"TP vs RTM mismatch: missing_tcs={req_ids - tc_req_ids}, orphan_tcs={tc_req_ids - req_ids}"
    print(f"OK Formal specs EARS/GtWR & 1:1 traceability ({len(srs_ids)} REQs, {len(tp_cases)} TCs)")
    _check_schema_completeness_and_spec_vacuity(
        validate_ugt=validate_ugt,
        validate_rtm=validate_rtm,
        sample_ugt=json_records[0],
        sample_rtm=rtm_records[0],
        ears_reqs=ears_reqs,
        tp_cases=tp_cases,
    )
    _check_doc_spec_id_parity(
        n_reqs=len(srs_ids),
        max_req=max(srs_ids),
        max_tc=max(tc["id"] for tc in tp_cases),
        max_adr=max(a["id"] for a in _load_jsonl(REPO_ROOT / "adrs/index.jsonl")),
        max_ugt=max(u["id"] for u in ugt_records),
    )

    # 12. Validate agent hooks and markdown relative links.
    _check_hook_configs()
    for md in (
        "README.md",
        "CONTRIBUTING.md",
        "docs/rfd-summary.md",
        "docs/agent-implementation-guide.md",
        "agents.md",
        "adrs/adr-template.md",
        ".github/copilot-instructions.md",
        ".agents/rules/tryavarta.md",
        "specs/srs/SRS-tryavarta.md",
        "specs/hld/HLD-tryavarta.md",
        "specs/lld/LLD-verifier-and-observatory.md",
        "specs/tp/TP-tryavarta.md",
        "specs/ui/design.md",
        "specs/ui/ia.md",
    ):
        n_links = _check_markdown_links(REPO_ROOT / md)
        print(f"OK {md} relative links ({n_links})")

    # 13. Enforce latest SemVer git tag parity with README.md & agents.md (UGT-TRV-014 PA).
    tag_res = subprocess.run(
        ["git", "tag", "-l", "v*", "--sort=-v:refname"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if tag_res.returncode == 0 and tag_res.stdout.strip():
        latest_tag = tag_res.stdout.splitlines()[0].strip()
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        agents_text = (REPO_ROOT / "agents.md").read_text(encoding="utf-8")
        banner_match = re.search(r"> \*\*Version:\*\* `(v\d+\.\d+\.\d+)`", readme_text)
        assert banner_match, "README.md is missing `> **Version:** `vX.Y.Z`` banner (UGT-TRV-014)"
        readme_tag = banner_match.group(1)
        latest_match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", latest_tag)
        if latest_match:
            lmaj, lmin, lpat = (int(x) for x in latest_match.groups())
            allowed_tags = {
                latest_tag,
                f"v{lmaj}.{lmin}.{lpat + 1}",
                f"v{lmaj}.{lmin + 1}.0",
                f"v{lmaj + 1}.0.0",
            }
            assert readme_tag in allowed_tags, (
                f"README.md Version banner is {readme_tag!r}; expected {latest_tag!r} "
                f"or next SemVer release bump (UGT-TRV-014)"
            )
            tag_mode = "matches" if readme_tag == latest_tag else f"prepares next release from {latest_tag}"
        else:
            assert readme_tag == latest_tag, (
                f"README.md Version banner is stale; expected {latest_tag!r} (UGT-TRV-014)"
            )
            tag_mode = "matches"
        assert readme_tag in agents_text, (
            f"agents.md is missing version tag {readme_tag!r} (UGT-TRV-014)"
        )
        rfd_summary_text = (REPO_ROOT / "docs/rfd-summary.md").read_text(encoding="utf-8")
        assert readme_tag in rfd_summary_text, (
            f"docs/rfd-summary.md is missing version tag {readme_tag!r} (UGT-TRV-014)"
        )
        guide_ver_text = (REPO_ROOT / "docs/agent-implementation-guide.md").read_text(encoding="utf-8")
        assert readme_tag[1:] in guide_ver_text, (
            f"docs/agent-implementation-guide.md is missing version {readme_tag[1:]!r} (UGT-TRV-014)"
        )
        html_ver_text = (REPO_ROOT / "docs/enterprise_verification_engineering.html").read_text(encoding="utf-8")
        assert f"RFD {readme_tag}" in html_ver_text, (
            f"docs/enterprise_verification_engineering.html is missing 'RFD {readme_tag}' (UGT-TRV-014)"
        )
        if check_remote_tags:
            rem_res = subprocess.run(
                ["git", "ls-remote", "--tags", "origin", "refs/tags/v*"],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                timeout=15,
            )
            assert rem_res.returncode == 0, f"git ls-remote --tags origin failed: {rem_res.stderr.strip()}"
            local_tags = {t.strip() for t in tag_res.stdout.splitlines() if t.strip()}
            remote_tags = set()
            for line in rem_res.stdout.splitlines():
                parts = line.split()
                if len(parts) == 2 and parts[1].startswith("refs/tags/") and not parts[1].endswith("^{}"):
                    remote_tags.add(parts[1].removeprefix("refs/tags/"))
            missing_locally = sorted(remote_tags - local_tags)
            assert not missing_locally, (
                f"Local tags are stale! Missing remote tag(s) {missing_locally}; run `git fetch --tags origin` (UGT-TRV-014)"
            )
        remote_note = ", remote tags synced" if check_remote_tags else ""
        print(f"OK SemVer tag parity ({readme_tag} {tag_mode} in README.md, agents.md, rfd-summary.md, guide & explainer{remote_note})")

    # 14. Fail closed on case-insensitive path collisions across the repo (macOS/Windows safety).
    seen_lower: dict[str, str] = {}
    for p in sorted(REPO_ROOT.rglob("*")):
        rel = p.relative_to(REPO_ROOT).as_posix()
        parts = rel.split("/")
        if any(part in {".git", "__pycache__", "_site"} for part in parts):
            continue
        low = rel.lower()
        if low in seen_lower and seen_lower[low] != rel:
            raise SystemExit(
                f"Case-insensitive path collision detected: {seen_lower[low]!r} vs {rel!r} (see ADR-0005 / UGT-TRV-007)"
            )
        seen_lower[low] = rel
    print(f"OK Zero case-insensitive path collisions ({len(seen_lower)} paths)")

    # 15. Compute deterministic Python Structural Burden (L, D/40, E, C) across scripts/ and tests/ (ADR-0016 / REQ-021).
    _check_python_structural_burden()


def _check_schema_completeness_and_spec_vacuity(
    *,
    validate_ugt: Any,
    validate_rtm: Any,
    sample_ugt: dict[str, Any],
    sample_rtm: dict[str, Any],
    ears_reqs: list[dict[str, Any]],
    tp_cases: list[dict[str, Any]],
) -> None:
    """Preventive Action for UGT-TRV-024: reject deleted schema rules and hollowed REQ/TC contracts."""
    negatives = [
        ("honest_true_with_attestation", validate_ugt, {**sample_ugt, "honest_absence_flag": True, "attestation_ref": "git:commit:sha256:" + ("a" * 64)}),
        ("honest_false_with_null", validate_ugt, {**sample_ugt, "honest_absence_flag": False, "attestation_ref": None}),
        ("invalid_signal_source", validate_ugt, {**sample_ugt, "signal_source": "fabricated_category"}),
        ("metrics_unexpected_key", validate_ugt, {**sample_ugt, "metrics": {"unexpected_field": 1}}),
        ("rtm_empty_implementing_artifacts", validate_rtm, {**sample_rtm, "implementing_artifacts": []}),
    ]
    for name, fn, obj in negatives:
        try:
            fn(obj, f"neg:{name}")
        except Exception:  # noqa: BLE001
            continue
        raise AssertionError(
            f"Schema completeness fixture {name!r} was accepted (schema allOf/constraint deleted or incomplete; UGT-TRV-024)"
        )

    vacuous_phrases = ("accept any", "allow any", "always passes", "verifier exits.")
    req_by_id = {r["id"]: r for r in ears_reqs}
    tc_by_req = {tc["req_id"]: tc for tc in tp_cases}
    for rid, req in req_by_id.items():
        stmt = req["statement"].strip()
        assert len(stmt) >= 45, f"{rid} statement too short/vacuous ({len(stmt)} chars)"
        low_stmt = stmt.lower()
        assert not any(vp in low_stmt for vp in vacuous_phrases), f"{rid} uses vacuous phrase in statement"
        crit = tc_by_req[rid]["pass_criteria"].strip()
        assert len(crit) >= 35, f"{tc_by_req[rid]['id']} pass_criteria too short/vacuous ({len(crit)} chars)"
        assert not any(vp in crit.lower() for vp in vacuous_phrases), f"{tc_by_req[rid]['id']} uses vacuous pass_criteria"

    anchors = {
        "REQ-002": (("schema", "honest-absence"), ("draft202012", "honest-absence")),
        "REQ-008": (("world graph", "drift"), ("graph.json", "dangling")),
        "REQ-010": (("promoted", "capa", "verified"), ("promoted", "verified", "evidence_ref")),
        "REQ-019": (("specs", "[no-spec]", "[chore]"), ("specs/", "[no-spec]", "[chore]")),
        "REQ-021": (("structural burden", "comprehension tax"), ("structural burden", "comprehension")),
        "REQ-022": (("signal_source", "dre"), ("signal_source", "dre")),
        "REQ-023": (("boundary", "sql-vs-nl"), ("boundary", "guard_commit", "isdirectsqlprompt")),
        "REQ-024": (("lean 4", "list"), ("lean 4", "list")),
        "REQ-025": (("contract-gaming", "red-team"), ("redteam", "escape")),
    }
    for rid, (req_toks, tc_toks) in anchors.items():
        stmt_low = req_by_id[rid]["statement"].lower()
        crit_low = tc_by_req[rid]["pass_criteria"].lower()
        for tok in req_toks:
            assert tok in stmt_low, f"{rid} statement missing invariant anchor {tok!r} (spec-hollowing guard)"
        for tok in tc_toks:
            assert tok in crit_low, f"{tc_by_req[rid]['id']} pass_criteria missing invariant anchor {tok!r} (spec-hollowing guard)"
    enum_if_schema = {
        "allOf": [
            {
                "if": {"properties": {"status": {"enum": ["claimed"]}}, "required": ["status"]},
                "then": {"properties": {"holder": {"type": "string", "minLength": 1}}},
            }
        ]
    }
    _stdlib_validate_obj({"status": "done", "holder": None}, enum_if_schema, "pos:stdlib_enum_if_nonmatch")
    try:
        _stdlib_validate_obj({"status": "claimed", "holder": None}, enum_if_schema, "neg:stdlib_enum_if_match")
    except ValueError:
        pass
    else:
        raise AssertionError("Stdlib fallback failed to enforce enum-only allOf/if branch (UGT-TRV-024 C2)")
    print(f"OK Negative schema completeness & REQ/TC semantic non-vacuity ({len(negatives)} fixtures, {len(anchors)} anchors, stdlib enum-if guard)")


def _check_doc_spec_id_parity(*, n_reqs: int, max_req: str, max_tc: str, max_adr: str, max_ugt: str) -> None:
    """Preventive Action for UGT-TRV-017/018: fail closed if ANY doc/spec/tree range or bridge rule drifts."""
    req_num = max_req.split("-")[1]
    adr_num = max_adr.split("-")[1]
    readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert max_req in readme_text or f"REQ-001..{req_num}" in readme_text, (
        f"README.md lags behind {max_req} (UGT-TRV-017)"
    )
    assert max_adr in readme_text or f"ADR-0001..{adr_num}" in readme_text, (
        f"README.md lags behind {max_adr} (UGT-TRV-017)"
    )
    for found_req in re.findall(r"REQ-001\.\.(\d{3})", readme_text):
        assert found_req == req_num, (
            f"README.md contains stale range REQ-001..{found_req} (expected REQ-001..{req_num}; UGT-TRV-017)"
        )
    for found_adr in re.findall(r"ADR-0001\.\.(\d{4})", readme_text):
        assert found_adr == adr_num, (
            f"README.md contains stale range ADR-0001..{found_adr} (expected ADR-0001..{adr_num}; UGT-TRV-017)"
        )
    exp_d_text = (REPO_ROOT / "tests/exp_d_contract_gaming_redteam.py").read_text(encoding="utf-8")
    assert not re.search(r"ADR-0001\.\.\d{4}", exp_d_text), (
        "tests/exp_d_contract_gaming_redteam.py must not hardcode ADR-0001..NNNN ranges; compute max ADR dynamically (UGT-TRV-017)"
    )
    ugt_rows = _load_jsonl(REPO_ROOT / "ugt/ledger.jsonl")
    n_pinned_hashes = sum(len(r.get("evidence_hashes") or {}) for r in ugt_rows)
    assert f"`{n_pinned_hashes}` pinned hashes" in readme_text, (
        f"README.md pinned hashes count lags behind live ugt/ledger.jsonl ({n_pinned_hashes}; UGT-TRV-017)"
    )
    tp_jsonl_text = (REPO_ROOT / "specs/tp/test-cases.jsonl").read_text(encoding="utf-8")
    assert f"{n_pinned_hashes} pinned PA hashes" in tp_jsonl_text, (
        f"specs/tp/test-cases.jsonl (TC-028) pinned PA hashes count lags behind live ugt/ledger.jsonl ({n_pinned_hashes}; UGT-TRV-017)"
    )
    assert max_ugt in readme_text, (
        f"README.md lags behind {max_ugt} (UGT-TRV-017)"
    )
    for marker in ("SECURITY.md", "conformance/", "CLEAN_ROOM_SPEC.md"):
        assert marker in readme_text, f"README.md missing {marker} reference (UGT-TRV-017)"

    contrib_text = (REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for marker in ("SECURITY.md", "CLEAN_ROOM_SPEC.md"):
        assert marker in contrib_text, f"CONTRIBUTING.md missing {marker} reference (UGT-TRV-017)"

    hld_text = (REPO_ROOT / "specs/hld/HLD-tryavarta.md").read_text(encoding="utf-8")
    for marker in (
        "SECURITY.md",
        "claim_level",
        "evidence_hashes",
        "ADR-0020",
        "ADR-0021",
        "ADR-0022",
        "handoff/active.jsonl",
        "cognition_contracts",
        "--strict-exact",
        ".githooks/pre-push",
    ):
        assert marker in hld_text, f"specs/hld/HLD-tryavarta.md missing {marker} reference (UGT-TRV-017 C5)"

    for bridge_rel in (".github/copilot-instructions.md", ".agents/rules/tryavarta.md"):
        bridge_text = (REPO_ROOT / bridge_rel).read_text(encoding="utf-8")
        for marker in ("SECURITY.md", "in_session_summary", "handoff/active.jsonl", "handoff.py", "--strict-exact", ".githooks/pre-push"):
            assert marker in bridge_text, (
                f"{bridge_rel} missing {marker} reference (UGT-TRV-017 C5)"
            )

    explainer_text = (REPO_ROOT / "docs/enterprise_verification_engineering.html").read_text(encoding="utf-8")
    for marker in ("SECURITY.md", "CLEAN_ROOM_SPEC.md"):
        assert marker in explainer_text, (
            f"docs/enterprise_verification_engineering.html missing {marker} link (UGT-TRV-017)"
        )

    srs_text = (REPO_ROOT / "specs/srs/SRS-tryavarta.md").read_text(encoding="utf-8")
    assert f"canonical {n_reqs} requirements" in srs_text and max_req in srs_text, (
        f"specs/srs/SRS-tryavarta.md lags behind {n_reqs} / {max_req} (UGT-TRV-017)"
    )
    tp_text = (REPO_ROOT / "specs/tp/TP-tryavarta.md").read_text(encoding="utf-8")
    assert max_req in tp_text and max_tc in tp_text, (
        f"specs/tp/TP-tryavarta.md lags behind {max_req} / {max_tc} (UGT-TRV-017)"
    )
    for marker in ("--strict-exact", "build_agent_runs.py", ".githooks/pre-push"):
        assert marker in tp_text, f"specs/tp/TP-tryavarta.md missing {marker} reference (UGT-TRV-017 C5)"
    tp_exp_d = set(re.findall(r"exp_d\s+(\d+/\d+)", tp_text))
    tc031_row = next((r for r in _load_jsonl(REPO_ROOT / "specs/tp/test-cases.jsonl") if r["id"] == "TC-031"), None)
    if tc031_row and tp_exp_d:
        tc031_exp_d = set(re.findall(r"exp_d\s+(\d+/\d+)", tc031_row["pass_criteria"]))
        assert not tc031_exp_d or tc031_exp_d == tp_exp_d, (
            f"specs/tp/test-cases.jsonl TC-031 exp_d count {tc031_exp_d} drifts from TP-tryavarta.md {tp_exp_d} (UGT-TRV-017 C5)"
        )

    lld_text = (REPO_ROOT / "specs/lld/LLD-verifier-and-observatory.md").read_text(encoding="utf-8")
    for marker in ("build_agent_runs.py", "guard_commit.py", ".githooks/pre-push"):
        assert marker in lld_text, f"specs/lld/LLD-verifier-and-observatory.md missing {marker} reference (UGT-TRV-017 C5)"

    clean_room_text = (REPO_ROOT / "conformance/CLEAN_ROOM_SPEC.md").read_text(encoding="utf-8")
    for marker in ("error_layer", "handoff/active.jsonl", ".githooks/pre-push"):
        assert marker in clean_room_text, f"conformance/CLEAN_ROOM_SPEC.md missing {marker} reference (UGT-TRV-017 C5)"

    ia_text = (REPO_ROOT / "specs/ui/ia.md").read_text(encoding="utf-8")
    assert max_req in ia_text, f"specs/ui/ia.md lags behind {max_req} (UGT-TRV-017)"
    guide_text = (REPO_ROOT / "docs/agent-implementation-guide.md").read_text(encoding="utf-8")
    for marker in (
        "Structural Burden",
        "Comprehension Tax",
        "CLEAN_ROOM_SPEC.md",
        "handoff/active.jsonl",
        "scripts/handoff.py",
        "cognition_contracts.py",
        ".githooks/pre-push",
        "error_layer",
        "capa_history",
        "ADR-0020",
    ):
        assert marker in guide_text, (
            f"docs/agent-implementation-guide.md missing {marker} reference (UGT-TRV-017 C5)"
        )
    print(f"OK Doc & spec ID/count parity ({n_reqs} REQs, {max_req}, {max_tc}, {max_adr}, {max_ugt}; all README ranges, HLD/LLD/TP/guide/CLEAN_ROOM/bridge rules; UGT-TRV-017 PA)")


def _check_pages_staging_parity() -> None:
    """Preventive Action for UGT-TRV-033: ensure every docs/*.html and E2E page is staged & hashed in pages.yml."""
    pages_yml = (REPO_ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    e2e_src = (REPO_ROOT / "tests/test_pages_e2e.py").read_text(encoding="utf-8")

    m_targets = re.search(r"targets\s*=\s*\[(.*?)\]", pages_yml, re.S)
    assert m_targets, "build-manifest.json targets list missing in .github/workflows/pages.yml (UGT-TRV-033)"
    manifest_targets = set(re.findall(r'"([^"]+)"', m_targets.group(1)))

    doc_html_names = sorted(p.name for p in (REPO_ROOT / "docs").glob("*.html"))
    assert doc_html_names, "No HTML files found under docs/"
    for name in doc_html_names:
        copy_line = f"cp docs/{name} _site/{name}"
        assert copy_line in pages_yml, (
            f".github/workflows/pages.yml missing '{copy_line}' (live Pages would return HTTP 404; UGT-TRV-033)"
        )
        manifest_name = "index.html" if name == "enterprise_verification_engineering.html" else name
        assert manifest_name in manifest_targets, (
            f".github/workflows/pages.yml build-manifest.json targets missing {manifest_name!r} (UGT-TRV-033)"
        )

    probed_pages = sorted(set(re.findall(r"\{page_prefix\}/([A-Za-z0-9_.-]+\.html)", e2e_src)))
    for name in probed_pages:
        assert (REPO_ROOT / "docs" / name).is_file(), (
            f"tests/test_pages_e2e.py probes missing docs/{name} (UGT-TRV-033)"
        )
        copy_line = f"cp docs/{name} _site/{name}"
        assert copy_line in pages_yml, (
            f"tests/test_pages_e2e.py probes {name}, but .github/workflows/pages.yml omits '{copy_line}' (UGT-TRV-033)"
        )

    radar_html = (REPO_ROOT / "docs/radar.html").read_text(encoding="utf-8")
    assert not scan_for_secrets(radar_html), "Secret pattern detected in docs/radar.html"
    assert radar_html.count("<script") == radar_html.count("</script>"), "Unbalanced <script> tags in docs/radar.html"
    print(
        f"OK GitHub Pages staging parity ({len(doc_html_names)} docs/*.html staged & manifest-hashed, "
        f"{len(probed_pages)} E2E routes matched; UGT-TRV-033 PA)"
    )


def _check_python_structural_burden() -> None:
    """Compute SpaghettiCodeBench-inspired Structural Burden B = 1 + L + D/40 + E + C on Python files."""
    py_files = sorted(
        list((REPO_ROOT / "scripts").glob("*.py")) + list((REPO_ROOT / "tests").glob("*.py"))
    )
    mod_by_alias: dict[str, str] = {}
    file_mod: dict[Path, str] = {}
    for p in py_files:
        rel = p.relative_to(REPO_ROOT).with_suffix("")
        canon = ".".join(rel.parts)
        file_mod[p] = canon
        mod_by_alias[canon] = canon
        if rel.parts[0] == "scripts":
            mod_by_alias[p.stem] = canon

    cf_types = tuple(
        t
        for t in (
            ast.If,
            ast.For,
            ast.AsyncFor,
            ast.While,
            ast.Try,
            getattr(ast, "TryStar", None),
            ast.ExceptHandler,
            ast.With,
            ast.AsyncWith,
            getattr(ast, "Match", None),
            ast.IfExp,
            ast.comprehension,
        )
        if t is not None
    )
    skip_toks = {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENCODING,
        tokenize.ENDMARKER,
    }

    local_cf = 0
    edges: set[tuple[str, str]] = set()
    file_tokens: dict[Path, list[tuple[int, str]]] = {}

    for p in py_files:
        src = p.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(p))
        src_mod = file_mod[p]
        for node in ast.walk(tree):
            if isinstance(node, cf_types):
                local_cf += 1
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    tgt = mod_by_alias.get(alias.name)
                    if tgt and tgt != src_mod:
                        edges.add((src_mod, tgt))
            elif isinstance(node, ast.ImportFrom) and node.module:
                tgt = mod_by_alias.get(node.module)
                if tgt and tgt != src_mod:
                    edges.add((src_mod, tgt))

        toks = [
            (tok.type, tok.string)
            for tok in tokenize.generate_tokens(io.StringIO(src).readline)
            if tok.type not in skip_toks
        ]
        file_tokens[p] = toks

    window = 40
    ngram_counts: dict[tuple[tuple[int, str], ...], int] = {}
    for toks in file_tokens.values():
        for i in range(max(0, len(toks) - window + 1)):
            gram = tuple(toks[i : i + window])
            ngram_counts[gram] = ngram_counts.get(gram, 0) + 1

    dup_positions = 0
    for toks in file_tokens.values():
        covered: set[int] = set()
        for i in range(max(0, len(toks) - window + 1)):
            if ngram_counts[tuple(toks[i : i + window])] > 1:
                covered.update(range(i, i + window))
        dup_positions += len(covered)

    adj: dict[str, set[str]] = {}
    for u, v in edges:
        adj.setdefault(u, set()).add(v)

    def _reachable(start: str, target: str) -> bool:
        stack = [start]
        seen: set[str] = set()
        while stack:
            cur = stack.pop()
            if cur == target:
                return True
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(adj.get(cur, ()))
        return False

    cycle_edges = sum(1 for u, v in edges if _reachable(v, u))
    assert cycle_edges == 0, f"Internal Python import cycle(s) detected (C={cycle_edges})"

    burden = 1.0 + local_cf + (dup_positions / 40.0) + len(edges) + cycle_edges
    print(
        f"OK Structural Burden (scripts+tests): B={burden:.2f} "
        f"(L={local_cf}, D/40={dup_positions / 40.0:.2f}, E={len(edges)}, C={cycle_edges}, zero cycles)"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify Tryāvarta contracts, transcripts, ADRs, UGT ledger, World Graph, hooks, and explainer."
    )
    parser.add_argument(
        "--require-jsonschema",
        action="store_true",
        help="Fail closed if the jsonschema package is not installed.",
    )
    parser.add_argument(
        "--check-remote-tags",
        action="store_true",
        help="Fail closed if local v* git tags lag behind origin (UGT-TRV-014).",
    )
    args = parser.parse_args()
    verify(require_jsonschema=args.require_jsonschema, check_remote_tags=args.check_remote_tags)
    return 0


if __name__ == "__main__":
    sys.exit(main())
