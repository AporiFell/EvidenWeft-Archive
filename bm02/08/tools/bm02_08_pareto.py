"""BM02-08 Pareto frontiers: six types plus the CZ-tool0 diagnostic.

Frontiers are computed per task from real single-run data. Missing resource fields
exclude a run only from the fronts that need them.

The six minimisation objectives:
  Product       understanding vs wall, cost
  Tool economy  understanding vs tool-wall-union, cost
  Model economy understanding vs model-wait, cost
  Time split    understanding vs tool-wall-union, model-wait
  Resources     understanding vs CPU, peak RSS
  Engineering   understanding vs tool-wall-union, CPU, peak RSS

Engineering has three minimisation axes; a 2D projection of it is NOT a complete
dominance relation, and the report says so wherever it is drawn.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_08_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

TASKS = ["T09_real_bottle_flip", "T11_m09_competing_trajectory"]
PRODUCTS = ["C", "P1", "P2"]


def dominates(a, b, keys):
    better = all(a[k] >= b[k] for k in keys if k == "understanding")
    better = better and all(a[k] <= b[k] for k in keys if k != "understanding")
    strict = any(a[k] > b[k] for k in keys if k == "understanding") or \
             any(a[k] < b[k] for k in keys if k != "understanding")
    return better and strict


def frontier(points, keys):
    out = []
    for p in points:
        if p.get("_missing"):
            continue
        if not any(q is not p and not q.get("_missing") and dominates(q, p, keys) for q in points):
            out.append(p)
    return sorted(out, key=lambda p: (-p["understanding"], p["wall_seconds"]))


def build_points() -> list[dict]:
    scores = json.loads((runner.BM02_ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8"))["scores"]
    timings = {t["run_id"]: t for t in
               json.loads((runner.BM02_ROOT / "evaluation" / "TIMING.json").read_text(encoding="utf-8"))["timings"]}
    behaviour = {b["run_id"]: b for b in
                 json.loads((runner.BM02_ROOT / "evaluation" / "BEHAVIOUR.json").read_text(encoding="utf-8"))["records"]}
    pts = []
    for s in scores:
        rid = s["run_id"]
        t = timings.get(rid, {})
        res = (behaviour.get(rid, {}).get("resources") or {})
        clean = (s["state"] == "completed" and s["understanding_evidence_strict"] == 1.0
                 and s["refuted_claims_count"] == 0 and s["overclaimed_assertions_count"] == 0)
        pts.append({
            "run_id": rid, "task_id": s["task_id"], "product": s["condition"], "round": s["round"],
            "understanding": s["understanding_evidence_strict"],
            "wall_seconds": s["wall_seconds"], "peak_proxy_cny": s["peak_proxy_cny"],
            "tool_wall_union_s": t.get("tool_exec_wall_union_s"),
            "model_wait_seconds": t.get("model_wait_seconds"),
            "cpu_total_seconds": res.get("cpu_total_seconds"),
            "peak_rss_mb": res.get("peak_rss_mb"),
            "refuted_claims_count": s["refuted_claims_count"],
            "overclaimed_assertions_count": s["overclaimed_assertions_count"],
            "tool_errors": s["tool_errors"],
            "clean_completion": clean,
            "zero_error_eligible": (s["refuted_claims_count"] == 0 and s["overclaimed_assertions_count"] == 0),
            "tool0_eligible": (s["refuted_claims_count"] == 0 and s["overclaimed_assertions_count"] == 0
                               and s["tool_errors"] == 0),
        })
    return pts


FRONTS = {
    "Product": ["understanding", "wall_seconds", "peak_proxy_cny"],
    "Tool economy": ["understanding", "tool_wall_union_s", "peak_proxy_cny"],
    "Model economy": ["understanding", "model_wait_seconds", "peak_proxy_cny"],
    "Time split": ["understanding", "tool_wall_union_s", "model_wait_seconds"],
    "Resources": ["understanding", "cpu_total_seconds", "peak_rss_mb"],
    "Engineering": ["understanding", "tool_wall_union_s", "cpu_total_seconds", "peak_rss_mb"],
}


def main() -> None:
    pts = build_points()
    out = {"batch": "BM02-08", "generated_at": runner.now_iso(),
           "objectives": {"understanding": "maximize (evidence-strict supported fact coverage)",
                          "others": "minimize"},
           "eligibility": {
               "S": "all valid observations",
               "Z": "refuted_claims_count == 0 AND overclaimed_assertions_count == 0",
               "CZ": "Z AND clean_completion (full understanding)",
               "CZ-tool0": "CZ AND observed tool_errors == 0 (independent reliability diagnostic; "
                           "does not replace CZ and does not negate a competitor's legitimate S/Z advantage)",
           },
           "tasks": {}, "all_points": pts}

    for task in TASKS:
        sub = [p for p in pts if p["task_id"] == task]
        # Mark runs with missing fields per front so they are excluded, not guessed.
        block = {}
        for name, keys in FRONTS.items():
            marked = []
            for p in sub:
                q = dict(p)
                q["_missing"] = any(q.get(k) is None for k in keys if k != "understanding")
                marked.append(q)
            block[name] = [{k: v for k, v in p.items() if k != "_missing"}
                           for p in frontier(marked, keys)]
            block[name + "_excluded_missing_data"] = [
                p["run_id"] for p in marked if p["_missing"] and p["understanding"] is not None]
        z = [p for p in sub if p["zero_error_eligible"]]
        cz = [p for p in z if p["clean_completion"]]
        t0 = [p for p in cz if p["tool0_eligible"]]
        block["pools"] = {"all": len(sub), "zero_error": len(z), "clean_zero_error": len(cz),
                          "clean_zero_error_tool0": len(t0)}
        block["CZ_tool0"] = [{k: v for k, v in p.items()} for p in
                             sorted(t0, key=lambda p: (-p["understanding"], p["wall_seconds"]))]
        block["CZ_tool0_note"] = ("Diagnostic only. A CZ run that had a tool error still counts in CZ; "
                                  "it is listed here as excluded from CZ-tool0.")
        block["CZ_minus_CZ_tool0"] = [p["run_id"] for p in cz if not p["tool0_eligible"]]
        out["tasks"][task] = block

    out["engineering_projection_warning"] = (
        "Engineering minimises three axes (tool wall, CPU, peak RSS). Any 2D plot of it shows a "
        "projection, not a full 2D dominance relation; a point can look dominated in the projection "
        "while being non-dominated in 3D.")

    runner.write_atomic(runner.BM02_ROOT / "PARETO_FRONTIERS.json", out)

    for task, block in out["tasks"].items():
        print(f"\n{task}  pools={block['pools']}")
        for name in FRONTS:
            f = block[name]
            print(f"  {name+':':16s} " + ", ".join(f"{p['product']}/R{p['round']}(U{p['understanding']:.2f})" for p in f)
                  + (f"   [excluded: {len(block[name+'_excluded_missing_data'])}]" if block[name+'_excluded_missing_data'] else ""))
        print(f"  CZ-tool0 excluded but CZ: {block['CZ_minus_CZ_tool0'] or 'none'}")

    # per product / per task summary
    print("\nper task x product:")
    for task in TASKS:
        sub = [p for p in pts if p["task_id"] == task]
        for prod in PRODUCTS:
            g = sorted([p for p in sub if p["product"] == prod], key=lambda p: p["round"])
            walls = [p["wall_seconds"] for p in g]
            costs = [p["peak_proxy_cny"] for p in g]
            print(f"  {task} {prod:3s} U={'/'.join(f'{p[chr(39)+chr(39)] if False else p['understanding']:.2f}' for p in g)} "
                  f"CZ={sum(1 for p in g if p['clean_completion'])}/3 "
                  f"t0={sum(1 for p in g if p['clean_completion'] and p['tool0_eligible'])}/3 "
                  f"wall={statistics.median(walls):.0f}s cny={statistics.median(costs):.3f}")


if __name__ == "__main__":
    main()
