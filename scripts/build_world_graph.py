#!/usr/bin/env python3
"""Deterministic builder and drift checker for the Tryāvarta App World Graph.

Synthesizes `world-graph/graph.json` from:
- `world-graph/rtm.jsonl` (Requirement Traceability Matrix)
- `adrs/index.jsonl` (Architecture Decision Records)
- `ugt/ledger.jsonl` (Shared Unified Gap Tracker)
- `transcripts/index.jsonl` (Verbatim Chat Transcripts)
- Repository tracked/present files (artifacts)

Run with `--write` to update `world-graph/graph.json` or `--check` (default)
to verify zero drift between the repository state and `world-graph/graph.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAPH_PATH = REPO_ROOT / "world-graph" / "graph.json"

IGNORED_DIRS = {".git", ".tryavarta", "__pycache__", "_site", "bin", "obj"}
IGNORED_FILES = {"world-graph/graph.json"}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise SystemExit(f"MISSING REQUIRED FILE (honest absence): {path.relative_to(REPO_ROOT)}")
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [json.loads(line) for line in lines]


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _discover_artifacts() -> list[str]:
    """List repository artifact paths deterministically (git ls-files when clean, plus filesystem scan)."""
    artifacts: set[str] = set()
    # Include all non-ignored files in repo so newly staged/uncommitted files are modeled before commit.
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        parts = rel.split("/")
        if any(p in IGNORED_DIRS for p in parts):
            continue
        if rel in IGNORED_FILES:
            continue
        if rel.endswith(".pyc"):
            continue
        artifacts.add(rel)

    # Also ensure git-tracked files (excluding ignored) are covered.
    git_res = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if git_res.returncode == 0:
        for line in git_res.stdout.splitlines():
            rel = line.strip()
            if rel and rel not in IGNORED_FILES and (REPO_ROOT / rel).is_file():
                artifacts.add(rel)

    return sorted(artifacts)


def _rev_exists(rev: str) -> bool:
    res = subprocess.run(
        ["git", "rev-parse", "--verify", rev],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return res.returncode == 0


def pre_head_history_rev() -> str | None:
    """Return the commit immediately preceding the non-merge tip commit (handles nested PR/update-branch merges)."""
    cur = "HEAD^2" if _rev_exists("HEAD^2") else "HEAD"
    # Peel nested merge commits (e.g., gh pr update-branch inside GitHub's synthetic PR merge; UGT-TRV-019 Cycle 3).
    for _ in range(16):
        if _rev_exists(f"{cur}^2") and _rev_exists(f"{cur}^1"):
            cur = f"{cur}^1"
        else:
            break
    prev = f"{cur}^1"
    return prev if _rev_exists(prev) else None


def _git_history_index(rev: str = "HEAD") -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    """Return (commit_sha -> iso_ts, rel_path -> (first_commit_sha, first_iso_ts))."""
    commit_ts: dict[str, str] = {}
    file_first: dict[str, tuple[str, str]] = {}
    res = subprocess.run(
        ["git", "log", "--no-merges", "--reverse", "--format=__C__%H|%cI", "--name-only", rev],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return commit_ts, file_first
    cur_sha = ""
    cur_ts = ""
    for line in res.stdout.splitlines():
        if line.startswith("__C__"):
            cur_sha, cur_ts = line[len("__C__") :].split("|", 1)
            commit_ts[cur_sha] = cur_ts
        elif line.strip() and cur_sha:
            rel = line.strip()
            if rel not in file_first:
                file_first[rel] = (cur_sha, cur_ts)
    return commit_ts, file_first


def build_graph(history_rev: str = "HEAD") -> dict[str, Any]:
    adrs = _load_jsonl(REPO_ROOT / "adrs" / "index.jsonl")
    ugts = _load_jsonl(REPO_ROOT / "ugt" / "ledger.jsonl")
    transcripts = _load_jsonl(REPO_ROOT / "transcripts" / "index.jsonl")
    rtm_entries = _load_jsonl(REPO_ROOT / "world-graph" / "rtm.jsonl")
    artifacts = _discover_artifacts()
    commit_ts, file_first = _git_history_index(history_rev)

    nodes_map: dict[str, dict[str, Any]] = {}
    edges_set: set[tuple[str, str, str]] = set()
    edge_attrs: dict[tuple[str, str, str], dict[str, Any]] = {}

    def add_node(node_id: str, node_type: str, label: str, **extra: Any) -> None:
        node: dict[str, Any] = {"id": node_id, "type": node_type, "label": label}
        for k, v in extra.items():
            if v is not None:
                node[k] = v
        nodes_map[node_id] = node

    def add_edge(src: str, rel: str, dst: str, **attrs: Any) -> None:
        key = (src, rel, dst)
        edges_set.add(key)
        clean = {k: v for k, v in attrs.items() if v is not None}
        if clean:
            edge_attrs.setdefault(key, {}).update(clean)

    def ensure_commit(sha: str) -> None:
        cid = f"git:commit:sha256:{sha}"
        if cid not in nodes_map:
            add_node(
                cid,
                "commit",
                f"commit {sha[:12]}",
                sha256=sha,
                valid_from_commit=sha,
                valid_from=commit_ts.get(sha),
            )

    # 1. Artifact nodes
    for rel in artifacts:
        fc_sha, fc_ts = file_first.get(rel, (None, None))
        add_node(
            f"artifact:{rel}",
            "artifact",
            rel,
            path=rel,
            sha256=_sha256_file(REPO_ROOT / rel),
            valid_from_commit=fc_sha,
            valid_from=fc_ts,
        )
    # Include the generated graph itself without self-referential sha256.
    fc_sha, fc_ts = file_first.get("world-graph/graph.json", (None, None))
    add_node(
        "artifact:world-graph/graph.json",
        "artifact",
        "world-graph/graph.json",
        path="world-graph/graph.json",
        status="generated",
        valid_from_commit=fc_sha,
        valid_from=fc_ts,
    )

    # 2. Transcript nodes & edges
    for trn in transcripts:
        sid = trn["session_id"]
        tid = f"transcript:{sid}"
        add_node(
            tid,
            "transcript",
            f"{sid} ({trn['agent_kind']}:{trn['runtime_surface']})",
            path=trn["transcript_path"],
            status=trn["status"],
            sha256=trn["transcript_sha256"],
        )
        add_edge(tid, "documented_in", f"artifact:{trn['transcript_path']}")
        for adr_id in trn.get("related_adrs", []):
            add_edge(tid, "decided", f"adr:{adr_id}")
        for ugt_id in trn.get("related_ugt_ids", []):
            add_edge(tid, "recorded_gap", f"ugt:{ugt_id}")
        for sha in trn.get("related_commits", []):
            ensure_commit(sha)
            add_edge(f"git:commit:sha256:{sha}", "produced_in_session", tid)

    # 3. ADR nodes & edges
    for adr in adrs:
        aid = f"adr:{adr['id']}"
        add_node(
            aid,
            "adr",
            f"{adr['id']}: {adr['title']}",
            path=adr["file"],
            status=adr["status"],
            sha256=adr["file_sha256"],
        )
        add_edge(aid, "documented_in", f"artifact:{adr['file']}")
        if adr.get("supersedes"):
            add_edge(aid, "supersedes", f"adr:{adr['supersedes']}")
        for sid in adr.get("session_ids", []):
            add_edge(f"transcript:{sid}", "decided", aid)
        for ugt_id in adr.get("ugt_ids", []):
            add_edge(aid, "addresses", f"ugt:{ugt_id}")
        for art in adr.get("artifacts", []):
            add_edge(aid, "governs", f"artifact:{art}")
        for sha in adr.get("commits", []):
            ensure_commit(sha)
            add_edge(aid, "attested_by", f"git:commit:sha256:{sha}")

    # 4. UGT nodes & edges
    for ugt in ugts:
        uid = f"ugt:{ugt['id']}"
        add_node(
            uid,
            "ugt",
            f"{ugt['id']} [{ugt['category']}/{ugt['sub_type']}]",
            status=ugt["status"],
        )
        att = ugt.get("attestation_ref")
        if isinstance(att, str) and att.startswith("git:commit:sha256:"):
            sha = att.split(":")[-1]
            ensure_commit(sha)
            add_edge(uid, "attested_by", att, evidence_ref=att, claim_level=ugt.get("claim_level"), source="ugt/ledger.jsonl")
        for sid in ugt.get("session_ids", []):
            add_edge(f"transcript:{sid}", "recorded_gap", uid)
        for adr_id in ugt.get("related_adrs", []):
            add_edge(f"adr:{adr_id}", "addresses", uid, source="ugt/ledger.jsonl")
        for art in ugt.get("related_artifacts", []):
            add_edge(uid, "hardened_artifact", f"artifact:{art}")

    # 5. RTM requirements & verifier check nodes
    for req in rtm_entries:
        rid = f"req:{req['id']}"
        add_node(
            rid,
            "requirement",
            f"{req['id']}: {req['title']}",
            status=req["status"],
        )
        for art in req.get("implementing_artifacts", []):
            add_edge(rid, "implemented_by", f"artifact:{art}")
        for adr_id in req.get("adr_ids", []):
            add_edge(f"adr:{adr_id}", "satisfies", rid, source="world-graph/rtm.jsonl")
        for ugt_id in req.get("ugt_ids", []):
            add_edge(rid, "addresses", f"ugt:{ugt_id}", source="world-graph/rtm.jsonl")
        for sid in req.get("session_ids", []):
            add_edge(f"transcript:{sid}", "decided", rid)
        for chk in req.get("verifying_checks", []):
            cid = f"check:{chk}"
            if cid not in nodes_map:
                add_node(cid, "check", chk)
            add_edge(rid, "verified_by", cid, claim_level=req.get("claim_level"), source="world-graph/rtm.jsonl")

    # Propagate earliest valid_from from connected neighbors to nodes without git-derived timestamps
    neighbors: dict[str, list[str]] = {}
    for s, _r, d in edges_set:
        neighbors.setdefault(s, []).append(d)
        neighbors.setdefault(d, []).append(s)
    for _ in range(2):
        for nid, node in nodes_map.items():
            if node.get("valid_from"):
                continue
            candidates = [
                (nodes_map[nb]["valid_from"], nodes_map[nb].get("valid_from_commit"))
                for nb in neighbors.get(nid, [])
                if nb in nodes_map and nodes_map[nb].get("valid_from")
            ]
            if candidates:
                best_ts, best_sha = min(candidates, key=lambda x: x[0])
                node["valid_from"] = best_ts
                if best_sha:
                    node["valid_from_commit"] = best_sha

    nodes = [nodes_map[k] for k in sorted(nodes_map)]
    edges: list[dict[str, Any]] = []
    for s, r, d in sorted(edges_set):
        edge: dict[str, Any] = {"from": s, "rel": r, "to": d}
        s_ts, s_sha = nodes_map.get(s, {}).get("valid_from"), nodes_map.get(s, {}).get("valid_from_commit")
        d_ts, d_sha = nodes_map.get(d, {}).get("valid_from"), nodes_map.get(d, {}).get("valid_from_commit")
        if s_ts and d_ts:
            if s_ts >= d_ts:
                edge["valid_from"] = s_ts
                if s_sha:
                    edge["valid_from_commit"] = s_sha
            else:
                edge["valid_from"] = d_ts
                if d_sha:
                    edge["valid_from_commit"] = d_sha
        elif s_ts:
            edge["valid_from"] = s_ts
            if s_sha:
                edge["valid_from_commit"] = s_sha
        elif d_ts:
            edge["valid_from"] = d_ts
            if d_sha:
                edge["valid_from_commit"] = d_sha
        attrs = edge_attrs.get((s, r, d))
        if attrs:
            edge["attrs"] = dict(sorted(attrs.items()))
        edges.append(edge)

    nodes_by_type = dict(sorted(Counter(n["type"] for n in nodes).items()))
    edges_by_rel = dict(sorted(Counter(e["rel"] for e in edges).items()))

    return {
        "schema_version": "1.0.0",
        "repository": "scorpfromhell/tryavarta",
        "generator": "scripts/build_world_graph.py",
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "nodes_by_type": nodes_by_type,
            "edges_by_rel": edges_by_rel,
        },
    }


def _fmt_atom_val(val: Any) -> str:
    return json.dumps(val, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def snapshot_facts(graph: dict[str, Any], *, check_endpoints: bool = True) -> frozenset[str]:
    """Convert a World Graph dict into an immutable, hashable set of ground relational atoms σ(W) = E ∪ R."""
    node_ids: set[str] = set()
    atoms: set[str] = set()
    for node in graph.get("nodes", []):
        nid = node["id"]
        node_ids.add(nid)
        fields = {
            k: v
            for k, v in sorted(node.items())
            if k not in {"type", "id"} and not k.startswith("valid_")
        }
        arg_str = ", ".join(f"{k}={_fmt_atom_val(v)}" for k, v in [("id", nid), *fields.items()])
        atoms.add(f"{node['type']}({arg_str})")

    for edge in graph.get("edges", []):
        src, rel, dst = edge["from"], edge["rel"], edge["to"]
        if check_endpoints and (src not in node_ids or dst not in node_ids):
            missing = [x for x in (src, dst) if x not in node_ids]
            raise ValueError(f"Dangling World Graph edge ({src}, {rel}, {dst}): missing endpoint(s) {missing}")
        parts = [f"from={_fmt_atom_val(src)}", f"to={_fmt_atom_val(dst)}"]
        for k, v in sorted((edge.get("attrs") or {}).items()):
            parts.append(f"{k}={_fmt_atom_val(v)}")
        atoms.add(f"rel_{rel}({', '.join(parts)})")
    return frozenset(atoms)


def snapshot_sha256(facts: frozenset[str]) -> str:
    """Compute a stable SHA-256 content digest over sorted canonical ground atoms."""
    payload = "\n".join(sorted(facts)).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def diff_snapshots(old_facts: frozenset[str], new_facts: frozenset[str]) -> tuple[list[str], list[str]]:
    """Return deterministic (F-, F+) retracted and added fact deltas satisfying σ' = (σ \\ F-) ∪ F+."""
    retracted = sorted(old_facts - new_facts)
    added = sorted(new_facts - old_facts)
    return retracted, added


def _load_graph_at_rev(rev: str) -> dict[str, Any]:
    res = subprocess.run(
        ["git", "show", f"{rev}:world-graph/graph.json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise SystemExit(f"Could not read world-graph/graph.json at revision {rev!r}: {res.stderr.strip()}")
    return json.loads(res.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or check Tryāvarta App World Graph.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Write deterministic world-graph/graph.json.")
    mode.add_argument("--check", action="store_true", help="Verify world-graph/graph.json matches repository state.")
    mode.add_argument("--snapshot", action="store_true", help="Emit canonical ground-atom snapshot σ(W) digest and counts.")
    mode.add_argument("--diff-rev", metavar="REV", help="Emit deterministic (F-, F+) fact-delta packet against git revision REV.")
    args = parser.parse_args()

    graph = build_graph()
    if args.snapshot:
        facts = snapshot_facts(graph)
        print(
            json.dumps(
                {
                    "snapshot_sha256": snapshot_sha256(facts),
                    "fact_count": len(facts),
                    "node_count": graph["summary"]["node_count"],
                    "edge_count": graph["summary"]["edge_count"],
                },
                indent=2,
            )
        )
        return 0
    if args.diff_rev:
        old_graph = _load_graph_at_rev(args.diff_rev)
        old_facts = snapshot_facts(old_graph, check_endpoints=False)
        new_facts = snapshot_facts(graph)
        retracted, added = diff_snapshots(old_facts, new_facts)
        print(
            json.dumps(
                {
                    "base_rev": args.diff_rev,
                    "base_sha256": snapshot_sha256(old_facts),
                    "head_sha256": snapshot_sha256(new_facts),
                    "retracted_count": len(retracted),
                    "added_count": len(added),
                    "retracted_sample": retracted[:10],
                    "added_sample": added[:10],
                },
                indent=2,
            )
        )
        return 0

    rendered = json.dumps(graph, indent=2, ensure_ascii=False) + "\n"

    if args.write:
        GRAPH_PATH.parent.mkdir(parents=True, exist_ok=True)
        GRAPH_PATH.write_text(rendered, encoding="utf-8")
        print(
            f"Wrote {GRAPH_PATH.relative_to(REPO_ROOT)}: "
            f"{graph['summary']['node_count']} nodes, {graph['summary']['edge_count']} edges"
        )
        return 0

    if not GRAPH_PATH.is_file():
        print("MISSING world-graph/graph.json (run `python3 scripts/build_world_graph.py --write`)", file=sys.stderr)
        return 1
    current = GRAPH_PATH.read_text(encoding="utf-8")
    if current != rendered:
        print(
            "DRIFT DETECTED in world-graph/graph.json. "
            "Run `python3 scripts/build_world_graph.py --write` to update the App World Graph.",
            file=sys.stderr,
        )
        return 1
    print(
        f"OK world-graph/graph.json up to date "
        f"({graph['summary']['node_count']} nodes, {graph['summary']['edge_count']} edges)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
