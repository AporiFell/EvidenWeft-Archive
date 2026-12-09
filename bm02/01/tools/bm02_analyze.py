"""Compute BM02-01 aggregates, curves and Pareto frontiers from SCORES.json.

Everything here is derived, never hand-entered. Two rules from the frozen
protocol are enforced in code:

1. Process metrics (AUBT / AUBC) are computed **only** when the run has real
   contemporaneous understanding records. A run with a single endpoint answer is
   reported as `endpoint_only` and gets `unavailable` — never a fabricated curve
   interpolated from the final score.
2. Three Pareto frontiers are kept in parallel: S (standard), Z (zero error) and
   CZ (complete and zero error). A fast cheap run with a wrong claim must not be
   allowed to dominate a correct one.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402

SCORES = runner.BM02_ROOT / "evaluation" / "SCORES.json"
OUT_JSON = runner.BM02_ROOT / "PARETO_FRONTIERS.json"

# Frozen curve reference limits from the BM01 metric specification.
B_REF_CNY = 1.00
B_CAP_CNY = 2.50
T_REF_S = 900.0


def load_scores() -> list[dict]:
    return json.loads(SCORES.read_text(encoding="utf-8"))["scores"]


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 6) if values else None


def mean(values):
    values = [v for v in values if v is not None]
    return round(statistics.fmean(values), 6) if values else None


def minimum(values):
    values = [v for v in values if v is not None]
    return min(values) if values else None


def maximum(values):
    values = [v for v in values if v is not None]
    return max(values) if values else None


def process_observability(score: dict, result: dict | None) -> dict:
    """Classify how much of the observation process was actually recorded.

    BM01 levels: dense / sparse / late_ledger_only / endpoint_only / incomplete.
    A run is `endpoint_only` when the only contemporaneous record is the final
    answer; process curves are then `unavailable` by protocol.
    """
    if score["state"] != "completed":
        return {"level": "incomplete", "curve_integrable": False}
    intermediates = (result or {}).get("public_intermediate") or []
    observations = (result or {}).get("observation_records") or []
    points = len(intermediates) + len(observations)
    wall = (result or {}).get("wall_seconds") or score.get("wall_seconds") or 0.0
    if points <= 0:
        return {
            "level": "endpoint_only",
            "curve_integrable": False,
            "unavailable_reason": "endpoint_only_no_intermediate",
            "contemporaneous_checkpoints": 0,
        }
    if points == 1:
        return {
            "level": "sparse_contemporaneous_checkpoints",
            "curve_integrable": False,
            "contemporaneous_checkpoints": 1,
            "note": "one intermediate record; still insufficient for a curve",
        }
    # More than one intermediate: let the analysis read section handle timing.
    return {
        "level": "sparse_contemporaneous_checkpoints",
        "curve_integrable": True,
        "contemporaneous_checkpoints": points,
        "wall_seconds_available": wall,
    }


def dominates(a: dict, b: dict) -> bool:
    """a dominates b on (understanding up, time down, cost down)."""
    better_or_equal = (
        a["understanding"] >= b["understanding"]
        and a["wall_seconds"] <= b["wall_seconds"]
        and a["peak_proxy_cny"] <= b["peak_proxy_cny"]
    )
    strictly_better = (
        a["understanding"] > b["understanding"]
        or a["wall_seconds"] < b["wall_seconds"]
        or a["peak_proxy_cny"] < b["peak_proxy_cny"]
    )
    return better_or_equal and strictly_better


def pareto(points: list[dict]) -> list[dict]:
    frontier = []
    for candidate in points:
        if not any(dominates(other, candidate) for other in points if other is not candidate):
            frontier.append(candidate)
    return sorted(frontier, key=lambda p: (-p["understanding"], p["wall_seconds"]))


def build_point(score: dict) -> dict:
    return {
        "run_id": score["run_id"],
        "task_id": score["task_id"],
        "product": score["condition"],
        "round": score["round"],
        "understanding": score["supported_fact_coverage"],
        "wall_seconds": score["wall_seconds"],
        "peak_proxy_cny": score["peak_proxy_cny"],
        "clean_completion": score["clean_completion"],
        "refuted_claims_count": score["refuted_claims_count"],
        "unknown_preserved": score["unknown_preserved"],
        "tool_calls": score["tool_calls"],
        "images": score["image_attachment_count"],
    }


def main() -> None:
    scores = load_scores()
    results = {}
    for score in scores:
        path = runner.RUNS_ROOT / score["run_id"] / "result.json"
        if path.exists():
            results[score["run_id"]] = json.loads(path.read_text(encoding="utf-8"))

    # ---- per task x product aggregation -----------------------------------
    aggregation: dict[str, dict] = {}
    for task_id in runner.TASKS:
        aggregation[task_id] = {}
        for product in runner.PRODUCTS:
            group = [
                s for s in scores if s["task_id"] == task_id and s["condition"] == product
            ]
            if not group:
                continue
            walls = [s["wall_seconds"] for s in group]
            costs = [s["peak_proxy_cny"] for s in group]
            ucov = [s["supported_fact_coverage"] for s in group]
            aggregation[task_id][product] = {
                "runs": len(group),
                "clean_zero_error_successes": sum(1 for s in group if s["clean_completion"]),
                "understanding_mean": mean(ucov),
                "understanding_min": minimum(ucov),
                "understanding_max": maximum(ucov),
                "wall_median_s": median(walls),
                "wall_min_s": minimum(walls),
                "wall_max_s": maximum(walls),
                "cost_median_cny": median(costs),
                "cost_min_cny": minimum(costs),
                "cost_max_cny": maximum(costs),
                "cost_total_cny": round(sum(costs), 6),
                "tool_calls_mean": mean([s["tool_calls"] for s in group]),
                "images_mean": mean([s["image_attachment_count"] for s in group]),
                "refuted_claims_total": sum(s["refuted_claims_count"] for s in group),
                "completed_runs": sum(1 for s in group if s["state"] == "completed"),
                "observation_route_variation": {
                    "tool_calls_range": [
                        minimum([s["tool_calls"] for s in group]),
                        maximum([s["tool_calls"] for s in group]),
                    ],
                    "images_range": [
                        minimum([s["image_attachment_count"] for s in group]),
                        maximum([s["image_attachment_count"] for s in group]),
                    ],
                },
            }

    # ---- Pareto frontiers (per task, and pooled) -------------------------
    points = [build_point(s) for s in scores]

    def frontier_bundle(subset: list[dict]) -> dict:
        standard = pareto(subset)
        zero_error_pool = [p for p in subset if p["refuted_claims_count"] == 0]
        zero_error = pareto(zero_error_pool)
        complete_zero = [p for p in zero_error_pool if p["clean_completion"]]
        return {
            "S_standard": standard,
            "Z_zero_error": zero_error,
            "CZ_complete_zero_error": pareto(complete_zero),
            "counts": {
                "all": len(subset),
                "zero_error_pool": len(zero_error_pool),
                "complete_zero_pool": len(complete_zero),
            },
        }

    frontiers = {
        "pooled_all_tasks": frontier_bundle(points),
        "per_task": {task_id: frontier_bundle([p for p in points if p["task_id"] == task_id]) for task_id in runner.TASKS},
    }

    # ---- real process curves (computed from receipt journals) -------------
    curve_path = runner.BM02_ROOT / "evaluation" / "CURVES.json"
    curve_file = json.loads(curve_path.read_text(encoding="utf-8")) if curve_path.exists() else {"curves": {}}
    curves = {}
    for score in scores:
        curve = curve_file["curves"].get(score["run_id"], {})
        observability = curve.get(
            "process_observability",
            {
                "level": "unknown",
                "curve_integrable": False,
                "contemporaneous_checkpoints": 0,
                "unavailable_reason": "curve_not_computed",
            },
        )
        curves[score["run_id"]] = {
            "run_id": score["run_id"],
            "task_id": score["task_id"],
            "product": score["condition"],
            "final_understanding": score["supported_fact_coverage"],
            "wall_seconds": score["wall_seconds"],
            "peak_proxy_cny": score["peak_proxy_cny"],
            "process_observability": observability,
            "aubt_900s": curve.get("aubt_900s"),
            "aubc_1cny": curve.get("aubc_1cny"),
            "checkpoints": curve.get("checkpoints", []),
            "unavailable_reason": None
            if observability.get("curve_integrable")
            else observability.get(
                "unavailable_reason", "no_contemporaneous_understanding_records"
            ),
        }

    # Per-product curve means, only over runs that genuinely have a curve.
    curve_summary = {}
    for product in runner.PRODUCTS:
        integrable = [
            c
            for c in curves.values()
            if c["product"] == product and c["process_observability"].get("curve_integrable")
        ]
        curve_summary[product] = {
            "runs_with_curve": len(integrable),
            "runs_endpoint_only_or_missing": sum(
                1 for c in curves.values() if c["product"] == product
            )
            - len(integrable),
            "aubt_900s_mean": mean([c["aubt_900s"] for c in integrable]),
            "aubc_1cny_mean": mean([c["aubc_1cny"] for c in integrable]),
            "checkpoint_count_mean": mean(
                [c["process_observability"]["contemporaneous_checkpoints"] for c in integrable]
            ),
        }

    # ---- resources and speed aggregates ----------------------------------
    def product_resource_summary(product: str) -> dict:
        group = [s for s in scores if s["condition"] == product]
        resources = [s.get("resources") or {} for s in group]
        return {
            "runs": len(group),
            "cpu_total_seconds_mean": mean([r.get("cpu_total_seconds") for r in resources]),
            "cpu_total_seconds_max": maximum([r.get("cpu_total_seconds") for r in resources]),
            "peak_rss_mb_mean": mean([r.get("peak_rss_mb") for r in resources]),
            "peak_rss_mb_max": maximum([r.get("peak_rss_mb") for r in resources]),
            "persistent_data_bytes_mean": mean([r.get("persistent_data_bytes") for r in resources]),
            "rebuildable_cache_bytes_mean": mean(
                [r.get("rebuildable_cache_bytes") for r in resources]
            ),
            "first_image_delivery_latency_s_mean": mean(
                [s.get("first_image_delivery_latency_s") for s in group]
            ),
            "first_image_delivery_latency_s_median": median(
                [s.get("first_image_delivery_latency_s") for s in group]
            ),
            "model_wait_seconds_mean": mean([s.get("model_wait_seconds") for s in group]),
            "tool_execution_seconds_mean": mean([s.get("tool_execution_seconds") for s in group]),
            "model_wait_share_of_wall": (
                round(
                    sum(s.get("model_wait_seconds") or 0 for s in group)
                    / max(1e-9, sum(s.get("wall_seconds") or 0 for s in group)),
                    4,
                )
            ),
        }

    payload = {
        "benchmark": "VisuReach-BM02-01",
        "generated_at": runner.now_iso(),
        "runs_scored": len(scores),
        "reference_limits": {
            "B_ref_cny": B_REF_CNY,
            "B_cap_cny": B_CAP_CNY,
            "T_ref_s": T_REF_S,
        },
        "domination_definition": "p dominates q iff U_p>=U_q and T_p<=T_q and C_p<=C_q with at least one strict inequality",
        "frontiers": frontiers,
        "aggregation_by_task_product": aggregation,
        "product_summary": {product: product_resource_summary(product) for product in runner.PRODUCTS},
        "curves": {
            "note": (
                "AUBT/AUBC come from real contemporaneous assistant text in the fsync'd receipt "
                "journal: each checkpoint is scored against only the frames delivered before that "
                "instant. A run whose only text is the final answer is endpoint_only and gets no "
                "curve. The post-completion tail holds the final value to T_ref=900s, which is the "
                "frozen zero-order-hold assumption, not additional observation."
            ),
            "summary_by_product": curve_summary,
            "entries": curves,
            "integrity": {
                "runs_with_real_same_time_records": sum(
                    1 for c in curves.values() if c["process_observability"].get("curve_integrable")
                ),
                "runs_endpoint_only": sum(
                    1
                    for c in curves.values()
                    if c["process_observability"].get("level") == "endpoint_only"
                ),
                "T_ref_s": T_REF_S,
                "B_ref_cny": B_REF_CNY,
            },
        },
    }
    runner.write_atomic(OUT_JSON, payload)
    print(f"wrote {OUT_JSON}")
    for task_id, products in aggregation.items():
        print(f"\n{task_id}")
        for product, row in products.items():
            print(
                f"  {product:3s} n={row['runs']} clean={row['clean_zero_error_successes']}/{row['runs']} "
                f"U_mean={row['understanding_mean']:.2f} "
                f"wall_med={row['wall_median_s']:.0f}s "
                f"cny_med={row['cost_median_cny']:.4f} total={row['cost_total_cny']:.4f}"
            )


if __name__ == "__main__":
    main()
