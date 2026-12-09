"""BM02-07 Pareto frontiers and aggregates, plus the seven-dimension reports."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_07_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

TASK = "T08_long_localization"
PRODUCTS = ["C", "P1", "P2"]


def dominates(a, b):
    better = (a["understanding"] >= b["understanding"]
              and a["wall_seconds"] <= b["wall_seconds"]
              and a["peak_proxy_cny"] <= b["peak_proxy_cny"])
    strict = (a["understanding"] > b["understanding"]
              or a["wall_seconds"] < b["wall_seconds"]
              or a["peak_proxy_cny"] < b["peak_proxy_cny"])
    return better and strict


def frontier(points):
    return sorted([p for p in points
                   if not any(dominates(q, p) for q in points if q is not p)],
                  key=lambda p: (-p["understanding"], p["wall_seconds"]))


def main() -> None:
    root = runner.BM02_ROOT
    scores = json.loads((root / "evaluation" / "SCORES.json").read_text(encoding="utf-8"))["scores"]
    timings = {t["run_id"]: t for t in json.loads((root / "evaluation" / "TIMING.json").read_text(encoding="utf-8"))["timings"]}
    behaviour = {b["run_id"]: b for b in json.loads((root / "evaluation" / "BEHAVIOUR.json").read_text(encoding="utf-8"))["records"]}
    curves = json.loads((root / "evaluation" / "CURVES.json").read_text(encoding="utf-8"))

    points = [{
        "run_id": s["run_id"], "product": s["condition"], "round": s["round"],
        "understanding": s["understanding_evidence_strict"],
        "understanding_statement_only": s["understanding_statement_only"],
        "wall_seconds": s["wall_seconds"], "peak_proxy_cny": s["peak_proxy_cny"],
        "refuted_claims_count": s["refuted_claims_count"],
        "overclaimed_assertions_count": s["overclaimed_assertions_count"],
        "clean_completion": (s["state"] == "completed"
                             and s["understanding_evidence_strict"] == 1.0
                             and s["refuted_claims_count"] == 0
                             and s["overclaimed_assertions_count"] == 0),
        "zero_error_eligible": s["refuted_claims_count"] == 0 and s["overclaimed_assertions_count"] == 0,
    } for s in scores]

    z_pool = [p for p in points if p["zero_error_eligible"]]
    cz_pool = [p for p in z_pool if p["clean_completion"]]

    per_product = {}
    for product in PRODUCTS:
        group = sorted([p for p in points if p["product"] == product], key=lambda p: p["round"])
        walls = [p["wall_seconds"] for p in group]
        costs = [p["peak_proxy_cny"] for p in group]
        fastest = min(group, key=lambda p: p["wall_seconds"])
        cheapest = min(group, key=lambda p: p["peak_proxy_cny"])
        per_product[product] = {
            "rounds": group,
            "understanding_mean": round(statistics.fmean([p["understanding"] for p in group]), 6),
            "understanding_min": min(p["understanding"] for p in group),
            "understanding_max": max(p["understanding"] for p in group),
            "statement_mean": round(statistics.fmean([p["understanding_statement_only"] for p in group]), 6),
            "wall_median_s": round(statistics.median(walls), 3),
            "wall_min_s": min(walls), "wall_max_s": max(walls),
            "wall_spread_s": round(max(walls) - min(walls), 3),
            "cost_median_cny": round(statistics.median(costs), 6),
            "cost_min_cny": min(costs), "cost_max_cny": max(costs),
            "cost_total_cny": round(sum(costs), 6),
            "cost_spread_cny": round(max(costs) - min(costs), 6),
            "clean_runs": sum(1 for p in group if p["clean_completion"]),
            "fastest_single_run": {"run_id": fastest["run_id"], "round": fastest["round"], "wall_seconds": fastest["wall_seconds"]},
            "cheapest_single_run": {"run_id": cheapest["run_id"], "round": cheapest["round"], "peak_proxy_cny": cheapest["peak_proxy_cny"]},
            "stitching_note": "fastest and cheapest are separate real runs when rounds differ; never combined.",
        }

    def agg(product, key, source="timing"):
        vals = []
        for run_id, t in timings.items():
            if t["condition"] != product:
                continue
            v = t.get(key) if source == "timing" else (behaviour[run_id].get("resources") or {}).get(key)
            if v is not None:
                vals.append(v)
        return round(statistics.fmean(vals), 3) if vals else None

    product_timing = {p: {
        "wall_mean_s": agg(p, "wall_seconds"),
        "startup_overhead_mean_s": agg(p, "startup_overhead_s"),
        "model_wait_mean_s": agg(p, "model_wait_seconds"),
        "tool_union_mean_s": agg(p, "tool_exec_wall_union_s"),
        "tool_cumulative_mean_s": agg(p, "tool_exec_cumulative_s"),
        "parallel_overlap_mean_s": agg(p, "parallel_tool_overlap_s"),
        "unaccounted_mean_s": agg(p, "unaccounted_s"),
        "closure_failures": [r for r, t in timings.items()
                             if t["condition"] == p and t.get("available") and not t["disjointness"]["passes"]],
        "cpu_mean_s": agg(p, "cpu_total_seconds", "behaviour"),
        "peak_rss_mb_mean": agg(p, "peak_rss_mb", "behaviour"),
    } for p in PRODUCTS}

    payload = {
        "benchmark": "VisuReach-BM02-07", "batch": "BM02-07", "task": TASK,
        "generated_at": runner.now_iso(),
        "objectives": {"understanding": "maximize (evidence-strict supported fact coverage)",
                       "wall_seconds": "minimize", "peak_proxy_cny": "minimize"},
        "zero_error_definition": {"Z": "refuted_claims_count == 0 AND overclaimed_assertions_count == 0",
                                  "CZ": "Z AND clean_completion"},
        "frontiers": {"S_standard": frontier(points), "Z_zero_error": frontier(z_pool),
                      "CZ_complete_zero_error": frontier(cz_pool),
                      "counts": {"all": len(points), "zero_error_pool": len(z_pool), "complete_zero_pool": len(cz_pool)}},
        "repeated_trial_summary": per_product, "product_timing": product_timing,
        "all_points": points,
        "no_cross_task_pooled_frontier": True, "no_stitched_product_points": True,
    }
    runner.write_atomic(root / "PARETO_FRONTIERS.json", payload)
    print(f"wrote PARETO_FRONTIERS.json")
    print(f"counts: {payload['frontiers']['counts']}")
    for name in ("S_standard", "Z_zero_error", "CZ_complete_zero_error"):
        print(f"\n{name}:")
        for p in payload["frontiers"][name]:
            print(f"  {p['run_id']:32s} U={p['understanding']:.2f} T={p['wall_seconds']:6.1f} C={p['peak_proxy_cny']:.4f}")
    print("\nper product:")
    for product, row in per_product.items():
        print(f"  {product:3s} U={row['understanding_mean']:.2f} stmt={row['statement_mean']:.2f} "
              f"wall_med={row['wall_median_s']:.0f}s cny_med={row['cost_median_cny']:.4f} clean={row['clean_runs']}")


if __name__ == "__main__":
    main()
