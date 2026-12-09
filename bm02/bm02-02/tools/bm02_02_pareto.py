"""Build BM02-02 aggregates, per-task Pareto frontiers and the repeated-trial summary.

Uses the corrected BM02-01 statistics: interval-union timing, Z requiring both
refuted and overclaim zero, and no stitched product points.

Runs with `understanding_status == pending_arbitration` are excluded from the Z
and CZ pools but kept in S with a marker. Treating "awaiting arbitration" as
"clean" would overstate reliability; treating it as "failed" would be worse.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_02_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402

TASK = "T03_micro_transient"


def dominates(a: dict, b: dict) -> bool:
    better = (
        a["understanding"] >= b["understanding"]
        and a["wall_seconds"] <= b["wall_seconds"]
        and a["peak_proxy_cny"] <= b["peak_proxy_cny"]
    )
    strict = (
        a["understanding"] > b["understanding"]
        or a["wall_seconds"] < b["wall_seconds"]
        or a["peak_proxy_cny"] < b["peak_proxy_cny"]
    )
    return better and strict


def frontier(points):
    return sorted(
        [p for p in points if not any(dominates(q, p) for q in points if q is not p)],
        key=lambda p: (-p["understanding"], p["wall_seconds"]),
    )


def main() -> None:
    scores = json.loads(
        (runner.BM02_ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8")
    )["scores"]
    timings = {
        t["run_id"]: t
        for t in json.loads(
            (runner.BM02_ROOT / "evaluation" / "TIMING.json").read_text(encoding="utf-8")
        )["timings"]
    }
    behaviour = {
        b["run_id"]: b
        for b in json.loads(
            (runner.BM02_ROOT / "evaluation" / "BEHAVIOUR.json").read_text(encoding="utf-8")
        )["records"]
    }

    points = []
    for s in scores:
        strict_u = s["understanding_evidence_strict"]
        disputed = s["understanding_status"] == "pending_arbitration"
        points.append(
            {
                "run_id": s["run_id"],
                "product": s["condition"],
                "round": s["round"],
                "understanding": strict_u,
                "understanding_statement_only": s["understanding_statement_only"],
                "understanding_status": s["understanding_status"],
                "wall_seconds": s["wall_seconds"],
                "peak_proxy_cny": s["peak_proxy_cny"],
                "refuted_claims_count": s["refuted_claims_count"],
                "overclaims_rule": s["overclaimed_assertions_count_rule"],
                "clean_completion": (
                    s["state"] == "completed"
                    and strict_u == 1.0
                    and s["refuted_claims_count"] == 0
                    and s["overclaimed_assertions_count_rule"] == 0
                ),
                "zero_error_eligible": (
                    s["refuted_claims_count"] == 0
                    and s["overclaimed_assertions_count_rule"] == 0
                    and not disputed
                ),
            }
        )

    standard = frontier(points)
    z_pool = [p for p in points if p["zero_error_eligible"]]
    cz_pool = [p for p in z_pool if p["clean_completion"]]

    # Per-product repeated-trial summary — each figure from one real run.
    per_product = {}
    for product in ("C", "P1", "P2"):
        group = sorted([p for p in points if p["product"] == product], key=lambda p: p["round"])
        walls = [p["wall_seconds"] for p in group]
        costs = [p["peak_proxy_cny"] for p in group]
        fastest = min(group, key=lambda p: p["wall_seconds"])
        cheapest = min(group, key=lambda p: p["peak_proxy_cny"])
        per_product[product] = {
            "rounds": group,
            "understanding_strict_mean": round(
                statistics.fmean([p["understanding"] for p in group]), 6
            ),
            "understanding_strict_min": min(p["understanding"] for p in group),
            "understanding_strict_max": max(p["understanding"] for p in group),
            "understanding_statement_mean": round(
                statistics.fmean([p["understanding_statement_only"] for p in group]), 6
            ),
            "wall_median_s": round(statistics.median(walls), 3),
            "wall_min_s": min(walls),
            "wall_max_s": max(walls),
            "wall_spread_s": round(max(walls) - min(walls), 3),
            "cost_median_cny": round(statistics.median(costs), 6),
            "cost_min_cny": min(costs),
            "cost_max_cny": max(costs),
            "cost_total_cny": round(sum(costs), 6),
            "cost_spread_cny": round(max(costs) - min(costs), 6),
            "clean_runs": sum(1 for p in group if p["clean_completion"]),
            "pending_arbitration_runs": sum(
                1 for p in group if p["understanding_status"] == "pending_arbitration"
            ),
            "fastest_single_run": {
                "run_id": fastest["run_id"],
                "round": fastest["round"],
                "wall_seconds": fastest["wall_seconds"],
                "understanding": fastest["understanding"],
                "peak_proxy_cny": fastest["peak_proxy_cny"],
            },
            "cheapest_single_run": {
                "run_id": cheapest["run_id"],
                "round": cheapest["round"],
                "wall_seconds": cheapest["wall_seconds"],
                "understanding": cheapest["understanding"],
                "peak_proxy_cny": cheapest["peak_proxy_cny"],
            },
            "stitching_note": (
                "fastest and cheapest are separate real runs when their rounds differ; "
                "never combine them into one hypothetical product point."
            ),
        }

    # Resource / timing aggregates.
    def agg(product: str, key: str, source: str = "timing"):
        values = []
        for run_id, t in timings.items():
            if t["condition"] != product:
                continue
            value = t.get(key) if source == "timing" else (behaviour[run_id].get("resources") or {}).get(key)
            if value is not None:
                values.append(value)
        return round(statistics.fmean(values), 3) if values else None

    product_timing = {}
    for product in ("C", "P1", "P2"):
        product_timing[product] = {
            "wall_mean_s": agg(product, "wall_seconds"),
            "startup_overhead_mean_s": agg(product, "startup_overhead_s"),
            "model_wait_mean_s": agg(product, "model_wait_seconds"),
            "tool_union_mean_s": agg(product, "tool_exec_wall_union_s"),
            "tool_cumulative_mean_s": agg(product, "tool_exec_cumulative_s"),
            "parallel_overlap_mean_s": agg(product, "parallel_tool_overlap_s"),
            "unaccounted_mean_s": agg(product, "unaccounted_s"),
            "closure_failures": [
                run_id
                for run_id, t in timings.items()
                if t["condition"] == product
                and t.get("available")
                and not t["disjointness"]["passes"]
            ],
            "cpu_mean_s": agg(product, "cpu_total_seconds", "behaviour"),
            "peak_rss_mb_mean": agg(product, "peak_rss_mb", "behaviour"),
        }

    payload = {
        "benchmark": "VisuReach-BM02-02",
        "batch": "BM02-02",
        "task": TASK,
        "generated_at": runner.now_iso(),
        "objectives": {
            "understanding": "maximize (evidence-strict supported fact coverage)",
            "wall_seconds": "minimize",
            "peak_proxy_cny": "minimize",
        },
        "zero_error_definition": {
            "Z": "refuted_claims_count == 0 AND overclaimed_assertions_count == 0 AND no score pending arbitration",
            "CZ": "Z AND clean_completion (state completed, strict understanding 1.0)",
        },
        "frontiers": {
            "S_standard": standard,
            "Z_zero_error": frontier(z_pool),
            "CZ_complete_zero_error": frontier(cz_pool),
            "counts": {
                "all": len(points),
                "zero_error_pool": len(z_pool),
                "complete_zero_pool": len(cz_pool),
                "pending_arbitration": sum(
                    1 for p in points if p["understanding_status"] == "pending_arbitration"
                ),
            },
            "excluded_from_Z": [
                {
                    "run_id": p["run_id"],
                    "refuted": p["refuted_claims_count"],
                    "overclaims": p["overclaims_rule"],
                    "pending_arbitration": p["understanding_status"] == "pending_arbitration",
                }
                for p in points
                if not p["zero_error_eligible"]
            ],
        },
        "repeated_trial_summary": per_product,
        "product_timing": product_timing,
        "all_points": points,
        "understanding_note": (
            "understanding has three reported forms: statement_only (does the text state the facts), "
            "evidence_strict (does delivered imagery also cover the transient window), and "
            "understanding_primary (null when the coverage measure itself is disputed). "
            "The P2 coverage flags were resolved by direct inspection of the delivered image "
            "attachments (evaluation/ARBITRATION.json): each received a frame with a burned-in "
            "14.52/14.64/14.56 s timecode showing the transient. Their evidence-strict score is "
            "now 1.00 and they are eligible for Z/CZ."
        ),
    }
    out = runner.BM02_ROOT / "PARETO_FRONTIERS.json"
    runner.write_atomic(out, payload)
    print(f"wrote {out}")
    print(f"\ncounts: {payload['frontiers']['counts']}")
    for name in ("S_standard", "Z_zero_error", "CZ_complete_zero_error"):
        print(f"\n{name}:")
        for p in payload["frontiers"][name]:
            print(
                f"  {p['run_id']:34s} U={p['understanding']:.2f} "
                f"T={p['wall_seconds']:6.1f} C={p['peak_proxy_cny']:.4f}"
            )
    print("\nper product:")
    for product, row in per_product.items():
        print(
            f"  {product:3s} U_mean={row['understanding_strict_mean']:.2f} "
            f"(stmt {row['understanding_statement_mean']:.2f}) "
            f"wall_med={row['wall_median_s']:.0f}s "
            f"cny_med={row['cost_median_cny']:.4f} total={row['cost_total_cny']:.4f} "
            f"pending={row['pending_arbitration_runs']}"
        )


if __name__ == "__main__":
    main()
