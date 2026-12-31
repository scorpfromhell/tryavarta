#!/usr/bin/env python3
"""Strict Lean 4.37.1 source, axiom, dependency, and translation audit."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
INSPECTOR = REPO_ROOT / "scripts" / "lean_formal_inspector.lean"
FORMAL_ROOT_MODULE = "TryavartaPolicy"
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
FORBIDDEN_TOKENS = {
    "sorry": re.compile(r"(?<![A-Za-z0-9_'])sorry(?![A-Za-z0-9_'])"),
    "admit": re.compile(r"(?<![A-Za-z0-9_'])admit(?![A-Za-z0-9_'])"),
    "axiom": re.compile(r"(?<![A-Za-z0-9_'])axiom(?![A-Za-z0-9_'])"),
    "unsafe": re.compile(r"(?<![A-Za-z0-9_'])unsafe(?![A-Za-z0-9_'])"),
    "implemented_by": re.compile(r"(?<![A-Za-z0-9_'])implemented_by(?![A-Za-z0-9_'])"),
    "@[extern": re.compile(r"@\[\s*extern\b"),
}
DECLARATION_RE = re.compile(
    r"^\s*(?P<modifiers>(?:(?:private|protected|noncomputable|unsafe)\s+)*)"
    r"(?P<kind>theorem|lemma|def|abbrev|opaque|axiom)\s+"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_'.]*)"
)
IMPORT_RE = re.compile(r"^\s*import\s+(.+?)\s*$")
BACK_TRANSLATION_RE = re.compile(r"NL Back-Translation\s*\(([^)]+)\):")
LEAN_VERSION_RE = re.compile(r"Lean \(version ([^,\s]+)")


def _strip_comments_and_strings(source: str) -> str:
    """Blank comments and strings while preserving newlines and source offsets."""
    output = list(source)
    index = 0
    block_depth = 0
    in_string = False
    escaped = False
    while index < len(source):
        if block_depth:
            if source.startswith("/-", index):
                output[index : index + 2] = "  "
                block_depth += 1
                index += 2
            elif source.startswith("-/", index):
                output[index : index + 2] = "  "
                block_depth -= 1
                index += 2
            else:
                if source[index] != "\n":
                    output[index] = " "
                index += 1
            continue
        if in_string:
            if source[index] != "\n":
                output[index] = " "
            if escaped:
                escaped = False
            elif source[index] == "\\":
                escaped = True
            elif source[index] == '"':
                in_string = False
            index += 1
            continue
        if source.startswith("/-", index):
            output[index : index + 2] = "  "
            block_depth = 1
            index += 2
        elif source.startswith("--", index):
            while index < len(source) and source[index] != "\n":
                output[index] = " "
                index += 1
        elif source[index] == '"':
            output[index] = " "
            in_string = True
            index += 1
        else:
            index += 1
    return "".join(output)


def _module_name(formal_dir: Path, source_path: Path) -> str:
    return ".".join(source_path.relative_to(formal_dir).with_suffix("").parts)


def _discover_sources(formal_dir: Path) -> tuple[dict[str, Path], list[str]]:
    resolved_formal = formal_dir.resolve()
    sources: dict[str, Path] = {}
    errors: list[str] = []
    for path in sorted(formal_dir.rglob("*.lean")):
        if not path.is_file():
            continue
        try:
            path.resolve().relative_to(resolved_formal)
        except ValueError:
            errors.append(f"formal source escapes formal directory: {path}")
            continue
        module = _module_name(formal_dir, path)
        if module in sources:
            errors.append(f"duplicate Lean module {module}: {sources[module]} and {path}")
        sources[module] = path
    return sources, errors


def _parse_imports(path: Path) -> list[str]:
    active = _strip_comments_and_strings(path.read_text(encoding="utf-8"))
    imports: list[str] = []
    for line in active.splitlines():
        match = IMPORT_RE.match(line)
        if match:
            imports.extend(match.group(1).split())
    return imports


def _reachable_modules(
    sources: dict[str, Path], root_module: str
) -> tuple[list[str], list[str], list[str]]:
    if root_module not in sources:
        return [], sorted(sources), [f"formal root module not found: {root_module}"]
    visited: set[str] = set()
    visiting: set[str] = set()
    order: list[str] = []
    errors: list[str] = []

    def visit(module: str) -> None:
        if module in visited:
            return
        if module in visiting:
            errors.append(f"cyclic local import involving {module}")
            return
        visiting.add(module)
        for imported in _parse_imports(sources[module]):
            if imported in sources:
                visit(imported)
            elif any(candidate.startswith(f"{imported}.") for candidate in sources):
                errors.append(f"unresolved local import {imported} in {sources[module].name}")
        visiting.remove(module)
        visited.add(module)
        order.append(module)

    visit(root_module)
    orphans = sorted(set(sources) - visited)
    if orphans:
        errors.append("unreachable formal source modules: " + ", ".join(orphans))
    return order, orphans, errors


def _source_metadata(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    active = _strip_comments_and_strings(raw)
    declarations: list[dict[str, Any]] = []
    namespace_stack: list[str] = []
    marker_matches = list(BACK_TRANSLATION_RE.finditer(raw))
    marker_offsets = [match.start() for match in marker_matches]
    translated_groups: set[int] = set()
    for marker in marker_matches:
        span = marker.group(1)
        try:
            first, _, last = span.partition("-")
            translated_groups.update(range(int(first.strip()), int((last or first).strip()) + 1))
        except ValueError:
            continue
    all_public_theorems: list[tuple[int, str]] = []
    offset = 0
    for line in active.splitlines(keepends=True):
        namespace_match = re.match(r"^\s*namespace\s+([A-Za-z_][\w'.]*)\s*$", line)
        end_match = re.match(r"^\s*end(?:\s+([A-Za-z_][\w'.]*))?\s*$", line)
        if namespace_match:
            namespace_stack.append(namespace_match.group(1))
        elif end_match and namespace_stack:
            end_name = end_match.group(1)
            if end_name and end_name in namespace_stack:
                del namespace_stack[namespace_stack.index(end_name) :]
            else:
                namespace_stack.pop()
        else:
            declaration_match = DECLARATION_RE.match(line)
            if declaration_match:
                name = declaration_match.group("name")
                qualified = ".".join([*namespace_stack, name]) if namespace_stack else name
                is_private = "private" in declaration_match.group("modifiers").split()
                declarations.append(
                    {
                        "name": qualified,
                        "short_name": name,
                        "kind": declaration_match.group("kind"),
                        "private": is_private,
                    }
                )
                if declaration_match.group("kind") in {"theorem", "lemma"} and not is_private:
                    all_public_theorems.append((offset + declaration_match.start(), qualified))
        offset += len(line)
    unannotated: list[str] = []
    for theorem_offset, theorem_name in all_public_theorems:
        if not any(marker < theorem_offset for marker in marker_offsets):
            unannotated.append(theorem_name)
    forbidden: list[dict[str, Any]] = []
    for token, pattern in FORBIDDEN_TOKENS.items():
        for hit in pattern.finditer(active):
            line = active.count("\n", 0, hit.start()) + 1
            forbidden.append({"token": token, "line": line})
    imports = _parse_imports(path)
    return {
        "declarations": declarations,
        "public_theorems": [name for _, name in all_public_theorems],
        "back_translation_markers": len(marker_offsets),
        "back_translation_groups": sorted(translated_groups),
        "unannotated_public_theorems": unannotated,
        "forbidden_hits": sorted(forbidden, key=lambda hit: (hit["line"], hit["token"])),
        "imports": imports,
    }


def _find_lean() -> str | None:
    env_bin = os.environ.get("LEAN_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    on_path = shutil.which("lean")
    if on_path:
        return on_path
    candidates = [
        Path.home() / ".local/lean/lean-4.37.1-linux/bin/lean",
        Path("/home/antigravity/.local/lean/lean-4.37.1-linux/bin/lean"),
    ]
    return next((str(path) for path in candidates if path.is_file()), None)


def _run(lean: str, args: list[str], *, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [lean, *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )

def _parse_inspector_output(output: str) -> dict[str, dict[str, Any]]:
    declarations: dict[str, dict[str, Any]] = {}
    for line in output.splitlines():
        marker = line.find("DECL\t")
        if marker < 0:
            continue
        fields = line[marker:].split("\t", 5)
        if len(fields) != 6:
            continue
        _, name, kind, axiom_kind, axioms, dependencies = fields
        declarations[name] = {
            "kind": kind,
            "axiom_declaration": axiom_kind == "axiom",
            "axioms": sorted(filter(None, axioms.split(","))),
            "dependencies": sorted(filter(None, dependencies.split(","))),
        }
    return declarations


def _compiler_name_candidates(declarations: dict[str, dict[str, Any]], source_decl: dict[str, Any]) -> list[str]:
    exact = source_decl["name"]
    if exact in declarations:
        return [exact]
    if source_decl["private"]:
        return sorted(
            name
            for name in declarations
            if name.endswith(f".{source_decl['short_name']}") and "_private." in name
        )
    return []


def _load_isolation_rules(args: argparse.Namespace, findings: list[str]) -> list[dict[str, str]]:
    rules: list[dict[str, str]] = []
    if args.isolation_rules:
        try:
            data = json.loads(args.isolation_rules.read_text(encoding="utf-8"))
            rules.extend(data.get("rules", data) if isinstance(data, dict) else data)
        except (OSError, json.JSONDecodeError, AttributeError, TypeError) as exc:
            findings.append(f"invalid isolation rules: {exc}")
    for raw in args.isolation_rule:
        if "=" not in raw:
            findings.append(f"invalid inline isolation rule {raw!r}; expected DECLARATION=FORBIDDEN_DEPENDENCY")
            continue
        source, forbidden = raw.split("=", 1)
        rules.append({"declaration": source, "forbidden_dependency": forbidden})
    valid: list[dict[str, str]] = []
    for index, rule in enumerate(rules):
        if not isinstance(rule, dict) or not isinstance(rule.get("declaration"), str):
            findings.append(f"isolation rule {index} must declare a declaration name")
            continue
        forbidden = rule.get("forbidden_dependency")
        if forbidden is None:
            forbidden = rule.get("forbidden_dependencies")
        if isinstance(forbidden, str):
            forbidden = [forbidden]
        if not isinstance(forbidden, list) or not forbidden or not all(isinstance(item, str) for item in forbidden):
            findings.append(f"isolation rule {index} must contain forbidden_dependency or forbidden_dependencies")
            continue
        valid.extend(
            {"declaration": rule["declaration"], "forbidden_dependency": dependency}
            for dependency in forbidden
        )
    return valid


def _transitive_dependencies(name: str, graph: dict[str, list[str]]) -> set[str]:
    found: set[str] = set()
    queue = deque(graph.get(name, []))
    while queue:
        dependency = queue.popleft()
        if dependency in found or dependency == name:
            continue
        found.add(dependency)
        queue.extend(graph.get(dependency, []))
    return found


def audit(args: argparse.Namespace) -> dict[str, Any]:
    findings: list[str] = []
    lean = _find_lean()
    receipt: dict[str, Any] = {
        "lean_version": None,
        "files_checked": [],
        "theorem_count": 0,
        "axiom_free_count": 0,
        "standard_classical_count": 0,
        "per_theorem_axioms": {},
        "forbidden_token_hits": [],
        "orphan_files": [],
        "back_translation_coverage": {
            "covered": 0,
            "total": args.expected_backtranslations,
            "markers": 0,
            "annotated_theorems": 0,
            "total_theorems": 0,
        },
        "custom_axioms": [],
        "trust_escape_hatches": [],
        "dependency_violations": [],
        "independence_violations": [],
        "findings": findings,
        "status": "FAIL",
    }
    if not args.strict:
        findings.append("--strict is required for this fail-closed audit")
    if lean is None:
        findings.append("Lean 4.37.1 executable not found")
        return receipt
    version_result = subprocess.run(
        [lean, "--version"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
        check=False,
    )
    version_match = LEAN_VERSION_RE.search(version_result.stdout)
    receipt["lean_version"] = version_match.group(1) if version_match else version_result.stdout.strip()
    if version_result.returncode != 0 or not version_match or version_match.group(1) != "4.37.1":
        findings.append(f"expected Lean 4.37.1, got {receipt['lean_version']!r}")

    formal_dir = args.formal_dir.resolve()
    sources, source_errors = _discover_sources(formal_dir)
    findings.extend(source_errors)
    order, orphans, reachability_errors = _reachable_modules(sources, FORMAL_ROOT_MODULE)
    receipt["orphan_files"] = orphans
    findings.extend(reachability_errors)
    source_metadata = {module: _source_metadata(path) for module, path in sources.items()}
    receipt["files_checked"] = [
        path.relative_to(formal_dir).as_posix() for _, path in sorted(sources.items())
    ]
    for module, metadata in source_metadata.items():
        for hit in metadata["forbidden_hits"]:
            receipt["forbidden_token_hits"].append(
                {"file": sources[module].relative_to(formal_dir).as_posix(), **hit}
            )
    if receipt["forbidden_token_hits"]:
        findings.extend(
            f"forbidden token {hit['token']} in {hit['file']}:{hit['line']}"
            for hit in receipt["forbidden_token_hits"]
        )

    root_metadata = source_metadata.get(FORMAL_ROOT_MODULE, {})
    public_theorems = root_metadata.get("public_theorems", [])
    receipt["back_translation_coverage"] = {
        "covered": len(root_metadata.get("back_translation_groups", [])),
        "total": args.expected_backtranslations,
        "markers": root_metadata.get("back_translation_markers", 0),
        "annotated_theorems": len(public_theorems) - len(root_metadata.get("unannotated_public_theorems", [])),
        "total_theorems": len(public_theorems),
    }
    if root_metadata.get("unannotated_public_theorems"):
        findings.append(
            "public theorems without a preceding NL Back-Translation marker: "
            + ", ".join(root_metadata["unannotated_public_theorems"])
        )
    missing_groups = sorted(
        set(range(1, args.expected_backtranslations + 1))
        - set(root_metadata.get("back_translation_groups", []))
    )
    extra_groups = sorted(
        set(root_metadata.get("back_translation_groups", []))
        - set(range(1, args.expected_backtranslations + 1))
    )
    if missing_groups:
        findings.append(
            "missing NL Back-Translation group coverage: "
            + ", ".join(str(group) for group in missing_groups)
        )
    if extra_groups:
        findings.append(
            "unexpected NL Back-Translation group coverage: "
            + ", ".join(str(group) for group in extra_groups)
        )

    if not order or source_errors or reachability_errors or not version_match:
        return receipt

    modules_by_path: dict[str, Path] = {}
    with tempfile.TemporaryDirectory(prefix="tryavarta-lean-audit-") as temp_root:
        build_dir = Path(temp_root) / "build"
        build_dir.mkdir()
        environment = os.environ.copy()
        existing_lean_path = environment.get("LEAN_PATH")
        lean_paths = [str(build_dir)]
        if existing_lean_path:
            lean_paths.extend(existing_lean_path.split(os.pathsep))
        environment["LEAN_PATH"] = os.pathsep.join(lean_paths)
        for module in order:
            source_path = sources[module]
            output_path = build_dir / Path(*module.split(".")).with_suffix(".olean")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            result = _run(
                lean,
                ["-o", str(output_path), str(source_path)],
                cwd=REPO_ROOT,
                env=environment,
            )
            if result.returncode != 0:
                findings.append(f"Lean compilation failed for {module}: {(result.stdout + result.stderr).strip()}")
                return receipt
            modules_by_path[module] = output_path
        inspector_result = _run(
            lean,
            [str(INSPECTOR)],
            cwd=REPO_ROOT,
            env=environment,
        )
        if inspector_result.returncode != 0:
            diagnostic = (inspector_result.stdout + inspector_result.stderr).strip()
            findings.append(
                "Lean 4.37.1 inspector failed: "
                + diagnostic[-2000:]
            )
            return receipt
        compiler_declarations = _parse_inspector_output(inspector_result.stdout + inspector_result.stderr)

    declaration_graph = {
        name: info["dependencies"] for name, info in compiler_declarations.items()
    }
    theorem_records: dict[str, list[str]] = {}
    custom_axioms: set[str] = set()
    source_theorem_names: set[str] = set()
    source_declaration_records: dict[str, dict[str, Any]] = {}
    for module, metadata in source_metadata.items():
        for source_decl in metadata["declarations"]:
            candidates = _compiler_name_candidates(compiler_declarations, source_decl)
            if not candidates:
                findings.append(
                    f"compiler environment omitted source declaration {source_decl['name']} in {module}"
                )
                continue
            if not source_decl["private"] and len(candidates) != 1:
                findings.append(f"source declaration {source_decl['name']} maps to multiple compiler declarations")
            for compiler_name in candidates:
                info = compiler_declarations[compiler_name]
                source_declaration_records[compiler_name] = {
                    "kind": source_decl["kind"],
                    "axioms": info["axioms"],
                }
                if source_decl["kind"] in {"theorem", "lemma"}:
                    theorem_records[compiler_name] = info["axioms"]
                    source_theorem_names.add(compiler_name)
                    if info["axiom_declaration"]:
                        custom_axioms.add(compiler_name)
                if source_decl["kind"] == "axiom" or info["axiom_declaration"]:
                    custom_axioms.add(compiler_name)

    receipt["theorem_count"] = len(theorem_records)
    receipt["axiom_free_count"] = sum(not axioms for axioms in theorem_records.values())
    receipt["standard_classical_count"] = sum(
        bool(axioms) and set(axioms) <= ALLOWED_AXIOMS for axioms in theorem_records.values()
    )
    receipt["per_theorem_axioms"] = {
        theorem: theorem_records[theorem] for theorem in sorted(theorem_records)
    }
    for theorem, axioms in theorem_records.items():
        disallowed = sorted(set(axioms) - ALLOWED_AXIOMS)
        if disallowed:
            findings.append(f"{theorem} depends on disallowed axioms: {', '.join(disallowed)}")
            if "Lean.ofReduceBool" in disallowed or "Lean.trustCompiler" in disallowed:
                receipt["trust_escape_hatches"].extend(
                    f"{theorem}:{axiom}" for axiom in disallowed
                    if axiom in {"Lean.ofReduceBool", "Lean.trustCompiler"}
                )
        custom_axioms.update(axiom for axiom in axioms if axiom not in ALLOWED_AXIOMS)
    for declaration, info in source_declaration_records.items():
        disallowed = sorted(set(info["axioms"]) - ALLOWED_AXIOMS)
        if disallowed and declaration not in theorem_records:
            findings.append(f"{declaration} depends on disallowed axioms: {', '.join(disallowed)}")
            receipt["trust_escape_hatches"].extend(
                f"{declaration}:{axiom}"
                for axiom in disallowed
                if axiom in {"Lean.ofReduceBool", "Lean.trustCompiler"}
            )
    receipt["custom_axioms"] = sorted(custom_axioms)
    if receipt["custom_axioms"]:
        findings.append("custom or forbidden axioms found: " + ", ".join(receipt["custom_axioms"]))
    if receipt["theorem_count"] < args.min_theorems:
        findings.append(f"expected at least {args.min_theorems} checked theorems, found {receipt['theorem_count']}")
    if receipt["axiom_free_count"] < args.min_axiom_free:
        findings.append(
            f"expected at least {args.min_axiom_free} axiom-free theorems, found {receipt['axiom_free_count']}"
        )

    independence_violations: list[dict[str, str]] = []
    for theorem, axioms in theorem_records.items():
        if axioms:
            continue
        dependent_proofs = sorted(
            _transitive_dependencies(theorem, declaration_graph)
            & (source_theorem_names - {theorem})
        )
        if dependent_proofs:
            independence_violations.extend(
                {"declaration": theorem, "forbidden_dependency": dependency}
                for dependency in dependent_proofs
            )
            findings.append(
                f"axiom-free core theorem {theorem} depends on non-core theorem(s): "
                + ", ".join(dependent_proofs)
            )
    receipt["independence_violations"] = independence_violations

    isolation_rules = _load_isolation_rules(args, findings)
    dependency_violations: list[dict[str, str]] = []
    for rule in isolation_rules:
        source = rule["declaration"]
        if source not in compiler_declarations:
            findings.append(f"isolation rule source declaration not found: {source}")
            continue
        dependencies = _transitive_dependencies(source, declaration_graph)
        forbidden = rule["forbidden_dependency"]
        if forbidden in dependencies:
            dependency_violations.append({"declaration": source, "forbidden_dependency": forbidden})
            findings.append(f"{source} transitively depends on forbidden declaration {forbidden}")
    receipt["dependency_violations"] = dependency_violations
    receipt["status"] = "PASS" if not findings else "FAIL"
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Lean 4.37.1 formal sources and compiler environment.")
    parser.add_argument("--strict", action="store_true", help="Require fail-closed verification.")
    parser.add_argument("--formal-dir", type=Path, default=REPO_ROOT / "specs/formal")
    parser.add_argument("--min-theorems", type=int, default=25)
    parser.add_argument("--min-axiom-free", type=int, default=2)
    parser.add_argument("--expected-backtranslations", type=int, default=14)
    parser.add_argument("--isolation-rules", type=Path, default=None)
    parser.add_argument("--isolation-rule", action="append", default=[], metavar="DECL=FORBIDDEN")
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)
    if args.min_theorems < 0 or args.min_axiom_free < 0 or args.expected_backtranslations < 0:
        parser.error("count floors must be non-negative")
    receipt = audit(args)
    serialized = json.dumps(receipt, sort_keys=True, separators=(",", ":"))
    print(serialized)
    if args.json_out:
        args.json_out.write_text(serialized + "\n", encoding="utf-8")
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
