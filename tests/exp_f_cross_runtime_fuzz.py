#!/usr/bin/env python3
"""Experiment F: Cross-Runtime Differential Fuzzing (ADR-0018 / REQ-027).

Extracts the LIVE JavaScript implementations of `isDefectUgt`, `computeRoiMetrics`,
and `isDirectSqlPrompt` from `docs/dashboard.html`, executes them in Node.js across
deterministic seeded randomized inputs alongside independent Python reference models
(and Lean 4 `#eval` policy checks when Lean is available), and runs a discriminating
mutant control proving the harness catches a silent `security_vulnerability` bug.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DASHBOARD_PATH = REPO_ROOT / "docs" / "dashboard.html"
LEAN_FILE = REPO_ROOT / "specs" / "formal" / "TryavartaPolicy.lean"

SIGNAL_SOURCES = [
    "internal_defect",
    "security_vulnerability",
    "business_enhancement",
    "infra_change",
    "external_inspiration",
    "red_team_experiment",
    None,
    "",
]
DEFECT_SOURCES = {"internal_defect", "security_vulnerability"}
KNOWN_TABLES = [
    "ugt_ledger",
    "adrs_index",
    "rtm",
    "transcripts_index",
    "wg_nodes",
    "wg_edges",
    "change_events",
    "agent_runs",
]
SURFACES = ["docs_ui", "ci_workflows", "schemas", "verifier_and_tests", "specs", "ledgers_and_graph"]
GATES = ["local_hook", "ci_gate", "review", "production"]


def _extract_js_function(html: str, fn_name: str) -> str:
    m = re.search(rf"function {re.escape(fn_name)}\s*\([^)]*\)\s*\{{", html)
    if not m:
        raise ValueError(f"Could not find JS function `{fn_name}` in {DASHBOARD_PATH}")
    depth = 0
    for idx in range(m.end() - 1, len(html)):
        ch = html[idx]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return html[m.start() : idx + 1]
    raise ValueError(f"Unbalanced braces extracting `{fn_name}` from {DASHBOARD_PATH}")


def _extract_const_line(html: str, const_name: str) -> str:
    m = re.search(rf"const {re.escape(const_name)}\s*=\s*[^;]+;", html)
    if not m:
        raise ValueError(f"Could not find JS const `{const_name}` in {DASHBOARD_PATH}")
    return m.group(0)


def _py_is_defect_ugt(rec: dict[str, Any]) -> bool:
    src = rec.get("signal_source") or "internal_defect"
    return src in DEFECT_SOURCES


def _py_compute_roi_metrics(ugts: list[dict[str, Any]], change_events: list[dict[str, Any]]) -> dict[str, Any]:
    defect_ugts = [r for r in ugts if _py_is_defect_ugt(r)]
    non_defect_count = len(ugts) - len(defect_ugts)
    total_ugt = len(defect_ugts) or 1
    prod_escapes = sum(1 for r in defect_ugts if r.get("detected_at_gate") == "production")
    pre_release = len(defect_ugts) - prod_escapes
    dre_pct = (pre_release / total_ugt) * 100.0
    leakage_pct = (prod_escapes / total_ugt) * 100.0

    sub_types = [r.get("sub_type") for r in defect_ugts]
    repeat_count = len(sub_types) - len(set(sub_types))
    repeat_pct = (repeat_count / total_ugt) * 100.0

    commit_index = {ev["commit_sha"]: idx for idx, ev in enumerate(change_events)}
    total_avoided = 0.0
    total_mins_saved = 0.0
    total_exposed = 0

    for rec in ugts:
        if rec.get("status") != "promoted" or not _py_is_defect_ugt(rec):
            continue
        m = rec.get("metrics") or {}
        att = rec.get("attestation_ref") or ""
        resolved_sha = m.get("resolved_at_commit") or (att.split(":")[-1] if att.startswith("git:commit:sha256:") else None)
        surfaces = m.get("affected_surfaces") or []
        r_idx = commit_index[resolved_sha] if (resolved_sha and resolved_sha in commit_index) else -1
        later_commits = change_events[r_idx + 1 :] if r_idx >= 0 else []
        exposed = sum(1 for ev in later_commits if any(s in surfaces for s in ev.get("surfaces", [])))
        if r_idx >= 0:
            prior_commits = sum(1 for ev in change_events[: r_idx + 1] if any(s in surfaces for s in ev.get("surfaces", [])))
        else:
            prior_commits = 1
        baseline_rate = min(0.5, 1.0 / max(1, prior_commits))
        avoided = exposed * baseline_rate
        prod_min = m.get("prod_fix_minutes")
        local_min = m.get("local_catch_minutes")
        mins_per_catch = max(0, (45 if prod_min is None else prod_min) - (5 if local_min is None else local_min))
        total_avoided += avoided
        total_mins_saved += avoided * mins_per_catch
        total_exposed += exposed

    return {
        "totalUgt": len(defect_ugts),
        "nonDefectCount": non_defect_count,
        "preRelease": pre_release,
        "prodEscapes": prod_escapes,
        "drePct": dre_pct,
        "leakagePct": leakage_pct,
        "repeatCount": repeat_count,
        "repeatPct": repeat_pct,
        "totalAvoided": total_avoided,
        "totalHoursSaved": total_mins_saved / 60.0,
        "totalExposedCommits": total_exposed,
    }


def _py_is_direct_sql_prompt(p: str) -> bool:
    trimmed = p.strip()
    if re.match(r"^sql:", trimmed, re.IGNORECASE):
        return True
    if re.match(r"^show\s+(all\s+)?(tables|databases|schemas)\s*;?\s*$", trimmed, re.IGNORECASE):
        return True
    if re.match(r"^describe\s+(ugt_ledger|adrs_index|rtm|transcripts_index|wg_nodes|wg_edges|change_events|agent_runs)\s*;?\s*$", trimmed, re.IGNORECASE):
        return True
    if re.match(r"^with\s+[a-z_][a-z0-9_]*\s+as\s*\(", trimmed, re.IGNORECASE):
        return True
    sel = re.match(r"^select\s+(.+?)\s+from\s+([^\s;]+)(.*)$", trimmed, re.IGNORECASE)
    if not sel:
        return False
    proj = sel.group(1).strip()
    tbl = re.sub(r'["`]', "", sel.group(2)).lower()
    tail = sel.group(3).strip()
    known_tbl = tbl in KNOWN_TABLES or bool(re.match(r"^(information_schema\.|duckdb_)", tbl)) or tbl.startswith("(")
    sql_proj = (
        proj == "*"
        or bool(re.search(r"[*,().]", proj))
        or bool(re.search(r"\b(distinct|as|count|sum|avg|min|max|len)\b", proj, re.IGNORECASE))
        or bool(re.match(r"^[a-z_][a-z0-9_]*$", proj, re.IGNORECASE))
    )
    sql_tail = (
        not tail
        or bool(re.match(r"^(as\s+[a-z_][a-z0-9_]*\s*)?(;|$)", tail, re.IGNORECASE))
        or bool(re.match(r"^((as\s+)?[a-z_][a-z0-9_]*\s+)?(where|group\s+by|having|order\s+by|limit|offset|join|inner\s+join|left\s+join|union)\b", tail, re.IGNORECASE))
    )
    return known_tbl and sql_proj and sql_tail


def _generate_corpus(seed: int, cases: int) -> dict[str, Any]:
    rng = random.Random(seed)
    ugt_cases = []
    for i in range(cases):
        src = rng.choice(SIGNAL_SOURCES)
        rec: dict[str, Any] = {
            "id": f"UGT-FUZZ-{i:04d}",
            "sub_type": rng.choice(["alpha_gap", "beta_gap", "gamma_gap", "delta_gap"]),
            "status": rng.choice(["signal_capture", "proposal_review", "shadow_trial", "promoted"]),
            "detected_at_gate": rng.choice(GATES),
        }
        if src is not None:
            rec["signal_source"] = src
        ugt_cases.append(rec)

    sql_prompts: list[str] = [
        "SELECT * FROM ugt_ledger",
        "sql: show tables",
        "SELECT count(*) FROM rtm WHERE status = 'implemented'",
        "select which items from ugt_ledger are still open",
        "Show tables;",
        "show all tables please",
        "DESCRIBE ugt_ledger;",
        "WITH cte AS (SELECT * FROM rtm) SELECT * FROM cte",
        "SELECT a.id FROM ugt_ledger a LIMIT 5",
        "Select a summary from the dashboard",
        "SELECT id FROM unknown_table",
        "SELECT id, status FROM information_schema.tables",
    ]
    prefixes = ["", "  ", "SQL: ", "sql:", "SELECT ", "select ", "SHOW ", "DESCRIBE ", "WITH "]
    projs = ["*", "id", "id, status", "count(*)", "DISTINCT id", "which bugs", "a summary", "len(id)"]
    tails = ["", ";", " LIMIT 10", " WHERE status = 'open'", " are still open?", " please", " ORDER BY id", " AS u LIMIT 3"]
    while len(sql_prompts) < cases:
        kind = rng.randint(0, 3)
        if kind == 0:
            tbl = rng.choice(KNOWN_TABLES + ["unknown_tbl", "the_dashboard", "duckdb_tables()"])
            sql_prompts.append(f"{rng.choice(['SELECT', 'select', 'Select'])} {rng.choice(projs)} FROM {tbl}{rng.choice(tails)}")
        elif kind == 1:
            sql_prompts.append(f"{rng.choice(prefixes)}{rng.choice(['tables', 'all schemas', 'databases;', 'ugt_ledger', 'rtm;', 'cte AS (SELECT 1)'])}")
        elif kind == 2:
            sql_prompts.append(f"sql: {rng.choice(['anything', '1+1', ''])}")
        else:
            sql_prompts.append(f"describe {rng.choice(KNOWN_TABLES + ['users'])} {' ' * rng.randint(0, 2)}{rng.choice(['', ';', 'now'])}")

    # Seeded ROI batches
    roi_batches = []
    for b in range(min(30, max(5, cases // 10))):
        n_commits = rng.randint(2, 10)
        events = [
            {
                "commit_sha": f"{b:02x}{c:062x}",
                "surfaces": rng.sample(SURFACES, k=rng.randint(1, 3)),
            }
            for c in range(n_commits)
        ]
        batch_ugts = []
        for j in range(rng.randint(0, 12)):
            src = rng.choice(SIGNAL_SOURCES)
            rec = {
                "id": f"UGT-B{b}-{j}",
                "sub_type": rng.choice(["st_a", "st_b", "st_c", "st_d"]),
                "status": rng.choice(["shadow_trial", "promoted"]),
                "detected_at_gate": rng.choice(GATES),
                "metrics": {
                    "resolved_at_commit": rng.choice(events)["commit_sha"],
                    "affected_surfaces": rng.sample(SURFACES, k=rng.randint(0, 2)),
                    "prod_fix_minutes": rng.choice([None, 10, 45, 90]),
                    "local_catch_minutes": rng.choice([None, 2, 5, 15]),
                },
            }
            if src is not None:
                rec["signal_source"] = src
            batch_ugts.append(rec)
        roi_batches.append({"ugts": batch_ugts, "events": events})

    return {"ugt_cases": ugt_cases, "sql_prompts": sql_prompts, "roi_batches": roi_batches}


def _eval_js_bundle(js_source: str, corpus: dict[str, Any]) -> dict[str, Any]:
    runner = f"""
const STATE = {{ ugt: [], changeEvents: [] }};
{js_source}
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = {{
  defect: input.ugt_cases.map(r => isDefectUgt(r)),
  sql: input.sql_prompts.map(p => isDirectSqlPrompt(p)),
  roi: input.roi_batches.map(b => {{
    STATE.ugt = b.ugts;
    STATE.changeEvents = b.events;
    const m = computeRoiMetrics();
    return {{
      totalUgt: m.totalUgt,
      nonDefectCount: m.nonDefectCount,
      preRelease: m.preRelease,
      prodEscapes: m.prodEscapes,
      drePct: m.drePct,
      leakagePct: m.leakagePct,
      repeatCount: m.repeatCount,
      repeatPct: m.repeatPct,
      totalAvoided: m.totalAvoided,
      totalHoursSaved: m.totalHoursSaved,
      totalExposedCommits: m.totalExposedCommits,
    }};
  }}),
}};
process.stdout.write(JSON.stringify(out));
"""
    res = subprocess.run(
        ["node", "-e", runner],
        input=json.dumps(corpus),
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return json.loads(res.stdout)


def _find_lean() -> str | None:
    on_path = shutil.which("lean")
    if on_path:
        return on_path
    local_bin = Path("/home/antigravity/.local/lean/lean-4.37.1-linux/bin/lean")
    return str(local_bin) if local_bin.is_file() else None


def _check_lean_signal_parity(lean_bin: str | None) -> dict[str, Any]:
    if not lean_bin or not LEAN_FILE.is_file():
        return {"ran": False, "passed": True, "detail": "lean binary not available"}
    snippet = (
        LEAN_FILE.read_text(encoding="utf-8")
        + "\n#eval [TryavartaPolicy.isDefectSignal .internalDefect, "
        + "TryavartaPolicy.isDefectSignal .securityVulnerability, "
        + "TryavartaPolicy.isDefectSignal .businessEnhancement, "
        + "TryavartaPolicy.isDefectSignal .infraChange, "
        + "TryavartaPolicy.isDefectSignal .externalInspiration, "
        + "TryavartaPolicy.isDefectSignal .redTeamExperiment]\n"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, encoding="utf-8") as tf:
        tf.write(snippet)
        tmp_path = Path(tf.name)
    try:
        res = subprocess.run([lean_bin, str(tmp_path)], capture_output=True, text=True, timeout=60)
        lines = [l.strip() for l in res.stdout.splitlines() if l.strip()]
        expected = "[true, true, false, false, false, false]"
        ok = res.returncode == 0 and expected in lines
        return {"ran": True, "passed": ok, "output": lines[-1] if lines else res.stderr.strip()[:120]}
    finally:
        tmp_path.unlink(missing_ok=True)


def run_experiment(seed: int, cases: int) -> dict[str, Any]:
    html = DASHBOARD_PATH.read_text(encoding="utf-8")
    js_const = _extract_const_line(html, "DEFECT_SIGNAL_SOURCES")
    js_defect = _extract_js_function(html, "isDefectUgt")
    js_roi = _extract_js_function(html, "computeRoiMetrics")
    js_sql = _extract_js_function(html, "isDirectSqlPrompt")
    js_bundle = "\n".join([js_const, js_defect, js_roi, js_sql])

    corpus = _generate_corpus(seed, cases)
    js_out = _eval_js_bundle(js_bundle, corpus)

    mismatches: list[dict[str, Any]] = []
    for i, rec in enumerate(corpus["ugt_cases"]):
        py_val = _py_is_defect_ugt(rec)
        js_val = bool(js_out["defect"][i])
        if py_val != js_val:
            mismatches.append({"fn": "isDefectUgt", "index": i, "input": rec, "py": py_val, "js": js_val})

    for i, prompt in enumerate(corpus["sql_prompts"]):
        py_val = _py_is_direct_sql_prompt(prompt)
        js_val = bool(js_out["sql"][i])
        if py_val != js_val:
            mismatches.append({"fn": "isDirectSqlPrompt", "index": i, "input": prompt, "py": py_val, "js": js_val})

    for i, batch in enumerate(corpus["roi_batches"]):
        py_roi = _py_compute_roi_metrics(batch["ugts"], batch["events"])
        js_roi_res = js_out["roi"][i]
        for k, pv in py_roi.items():
            jv = js_roi_res[k]
            if isinstance(pv, float):
                if abs(pv - float(jv)) > 1e-9:
                    mismatches.append({"fn": "computeRoiMetrics", "batch": i, "key": k, "py": pv, "js": jv})
            elif pv != jv:
                mismatches.append({"fn": "computeRoiMetrics", "batch": i, "key": k, "py": pv, "js": jv})

    # Discriminating negative control: mutate `security_vulnerability` out of JS set in memory
    mut_bundle = js_bundle.replace(', "security_vulnerability"', "")
    mut_caught = False
    if mut_bundle != js_bundle:
        mut_out = _eval_js_bundle(mut_bundle, corpus)
        mut_diffs = sum(1 for i, rec in enumerate(corpus["ugt_cases"]) if _py_is_defect_ugt(rec) != bool(mut_out["defect"][i]))
        mut_caught = mut_diffs > 0
    else:
        mut_diffs = 0

    lean_res = _check_lean_signal_parity(_find_lean())

    return {
        "experiment": "exp_f_cross_runtime_fuzz",
        "seed": seed,
        "ugt_cases": len(corpus["ugt_cases"]),
        "sql_cases": len(corpus["sql_prompts"]),
        "roi_batches": len(corpus["roi_batches"]),
        "mismatches": mismatches,
        "mismatch_count": len(mismatches),
        "negative_control_mutant_caught": mut_caught,
        "negative_control_diffs": mut_diffs,
        "lean_signal_parity": lean_res,
        "passed": len(mismatches) == 0 and mut_caught and lean_res["passed"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Experiment F: Cross-runtime JS/Python/Lean differential fuzzing")
    parser.add_argument("--seed", type=int, default=1, help="Deterministic PRNG seed")
    parser.add_argument("--cases", type=int, default=400, help="Number of seeded cases per category")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any drift or failed negative control")
    args = parser.parse_args()

    res = run_experiment(args.seed, args.cases)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print("=== Experiment F: Cross-Runtime Differential Fuzzing (ADR-0018 / REQ-027) ===")
        print(
            f"Seed={res['seed']} | UGT={res['ugt_cases']} | SQL={res['sql_cases']} | "
            f"ROI batches={res['roi_batches']} | Mismatches={res['mismatch_count']}"
        )
        print(
            f"Negative control (drop security_vulnerability): "
            f"{'CAUGHT' if res['negative_control_mutant_caught'] else 'MISSED'} ({res['negative_control_diffs']} diffs)"
        )
        lp = res["lean_signal_parity"]
        print(f"Lean 4 signal_source parity: {'PASS' if lp['passed'] else 'FAIL'} (ran={lp['ran']})")
        for m in res["mismatches"][:10]:
            print(f"  DRIFT: {m}")

    if args.strict and not res["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
