"""BM02 stage-level benchmark summary, built read-only from the archived batches.

Phase 1 of this task. It reads the machine-readable results of every completed
batch and emits the stage-level entry point. Nothing is hand-entered, so the
summary cannot drift from the per-run records.

Deliberate non-goals, enforced in code:
  * No cross-task pooled single-run frontier is used to rank products.
  * No product point is stitched from one round's fastest time and another
    round's lowest cost.
  * Video duration coverage and video type coverage are reported separately.
  * Two batches on M01 are not counted as independent capability coverage just
    because their task names differ.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm02_behaviour_compat as compat  # noqa: E402

BM01 = Path(r"<LOCAL_WORKSPACE>")
BM02 = Path(r"<LOCAL_WORKSPACE>")
BM07 = Path(r"<LOCAL_WORKSPACE>")
OUT = BM02 / "benchmark"

TASKS = {
    "T01_static_readout": {
        "batch": "BM02-01",
        "video": "M01_static_board",
        "demand": ["static_information", "localization"],
        "demand_note": "static field readout plus a negative control for change",
    },
    "T02_corner_indicator": {
        "batch": "BM02-01",
        "video": "M01_static_board",
        "demand": ["process_tracing", "reverse_localization"],
        "demand_note": "state sequence and boundaries of one local unit",
    },
    "T12_m01_open_observation": {
        "batch": "BM02-01",
        "video": "M01_static_board",
        "demand": ["open_observation"],
        "demand_note": "no preset component; identify units and changes",
    },
    "T03_micro_transient": {
        "batch": "BM02-02",
        "video": "M02_micro_transient",
        "demand": ["transient_micro_change", "distractor_rejection"],
        "demand_note": "sub-second transient plus rejection of large-scale distractor motion",
    },
    "T08_long_localization": {
        "batch": "BM02-07",
        "video": "M08_long_monitor",
        "demand": ["long_video_localization", "distractor_rejection"],
        "demand_note": "locate a unique alarm in a 240 s clip and exclude a second one",
    },
}

VIDEOS = {
    "M01_static_board": {"duration_s": 24.0, "frames": 600, "origin": "synthetic_controlled", "type": "static panel"},
    "M02_micro_transient": {"duration_s": 30.0, "frames": 750, "origin": "synthetic_controlled", "type": "transient with distractor"},
    "M08_long_monitor": {"duration_s": 240.0, "frames": 2400, "origin": "synthetic_controlled", "type": "long monitoring feed"},
}

PRODUCTS = ["C", "P1", "P2"]


def load_batch(path: Path) -> dict | None:
    index = path / "RUN_INDEX.json"
    if not index.exists():
        return None
    idx = json.loads(index.read_text(encoding="utf-8"))
    runs = {}
    for entry in idx["plan"]:
        result = path / "runs" / entry["run_id"] / "result.json"
        if result.exists():
            runs[entry["run_id"]] = json.loads(result.read_text(encoding="utf-8"))
    scores = path / "evaluation" / "SCORES.json"
    timing = path / "evaluation" / "TIMING.json"
    behaviour = path / "evaluation" / "BEHAVIOUR.json"
    curves = path / "evaluation" / "CURVES.json"
    return {
        "path": str(path),
        "index": idx,
        "runs": runs,
        "scores": {s["run_id"]: s for s in json.loads(scores.read_text(encoding="utf-8"))["scores"]} if scores.exists() else {},
        "timing": {t["run_id"]: t for t in json.loads(timing.read_text(encoding="utf-8"))["timings"]} if timing.exists() else {},
        "behaviour": {b["run_id"]: b for b in json.loads(behaviour.read_text(encoding="utf-8"))["records"]} if behaviour.exists() else {},
        "curves": json.loads(curves.read_text(encoding="utf-8")) if curves.exists() else {"curves": {}, "integrity": {}},
    }


def understanding_of(score: dict) -> float:
    """Best available understanding figure, whichever evaluation version produced it."""
    for key in (
        "understanding_evidence_strict",
        "supported_fact_coverage",
        "understanding_statement_only",
    ):
        if key in score:
            return float(score[key])
    return 0.0


def main() -> None:
    batches = {name: load_batch(path) for name, path in (
        ("BM02-01", BM01), ("BM02-02", BM02), ("BM02-07", BM07)
    )}
    present = {k: v for k, v in batches.items() if v}

    per_task = {}
    for task_id, spec in TASKS.items():
        batch = present.get(spec["batch"])
        if not batch:
            continue
        rows = []
        for run_id, score in batch["scores"].items():
            if score["task_id"] != task_id:
                continue
            result = batch["runs"].get(run_id, {})
            timing = batch["timing"].get(run_id, {})
            behaviour = batch["behaviour"].get(run_id, {})
            rows.append({
                "run_id": run_id,
                "product": score["condition"],
                "round": score["round"],
                "state": score["state"],
                "understanding": understanding_of(score),
                "refuted_claims_count": score.get("refuted_claims_count", 0),
                "overclaimed_assertions_count": score.get("overclaimed_assertions_count_rule", score.get("overclaimed_assertions_count", 0)),
                "wall_seconds": score.get("wall_seconds"),
                "peak_proxy_cny": score.get("peak_proxy_cny"),
                "tool_calls": score.get("tool_calls"),
                "image_attachments": score.get("image_attachment_count"),
                "unique_attachments": score.get("unique_image_attachments"),
                "model_wait_seconds": timing.get("model_wait_seconds"),
                "tool_exec_wall_union_s": timing.get("tool_exec_wall_union_s"),
                "tool_exec_cumulative_s": timing.get("tool_exec_cumulative_s"),
                "parallel_tool_overlap_s": timing.get("parallel_tool_overlap_s"),
                "cpu_total_seconds": (behaviour.get("resources") or {}).get("cpu_total_seconds"),
                "peak_rss_mb": (behaviour.get("resources") or {}).get("peak_rss_mb"),
                "understanding_status": score.get("understanding_status", "initial_rule_match"),
                "autonomy": compat.autonomy_of(behaviour),
                "resources": compat.resources_of(behaviour, result),
                "reliability_norm": compat.reliability_of(behaviour),
                "images_norm": compat.images_of(behaviour, result),
            })
        if not rows:
            continue
        by_product = {}
        for product in PRODUCTS:
            group = sorted([r for r in rows if r["product"] == product], key=lambda r: r["round"])
            if not group:
                continue
            walls = [r["wall_seconds"] for r in group if r["wall_seconds"] is not None]
            costs = [r["peak_proxy_cny"] for r in group if r["peak_proxy_cny"] is not None]
            und = [r["understanding"] for r in group]
            def mean_of(path):
                vals = []
                for r in group:
                    node = r
                    for key in path:
                        node = (node or {}).get(key) if isinstance(node, dict) else None
                    if isinstance(node, (int, float)):
                        vals.append(node)
                return round(statistics.fmean(vals), 3) if vals else None

            by_product[product] = {
                "rounds": group,
                "autonomy_mean": {
                    "tool_calls_total": mean_of(("autonomy", "tool_calls_total")),
                    "recheck_attempts": mean_of(("autonomy", "recheck_attempts")),
                    "recheck_with_new_images": mean_of(("autonomy", "recheck_with_new_images")),
                    "recheck_yield_ratio": mean_of(("autonomy", "recheck_yield_ratio")),
                },
                "resources_mean": {
                    "cpu_total_seconds": mean_of(("resources", "cpu_total_seconds")),
                    "peak_rss_mb": mean_of(("resources", "peak_rss_mb")),
                },
                "resources_coverage": {
                    "runs_with_cpu": sum(1 for r in group
                                         if isinstance((r.get("resources") or {}).get("cpu_total_seconds"), (int, float))),
                    "runs_total": len(group),
                },
                "understanding_mean": round(statistics.fmean(und), 6),
                "understanding_min": min(und),
                "understanding_max": max(und),
                "wall_median_s": round(statistics.median(walls), 3) if walls else None,
                "wall_min_s": min(walls) if walls else None,
                "wall_max_s": max(walls) if walls else None,
                "wall_spread_s": round(max(walls) - min(walls), 3) if walls else None,
                "cost_median_cny": round(statistics.median(costs), 6) if costs else None,
                "cost_min_cny": min(costs) if costs else None,
                "cost_max_cny": max(costs) if costs else None,
                "cost_total_cny": round(sum(costs), 6) if costs else None,
                "clean_runs": sum(1 for r in group if r["state"] == "completed" and r["understanding"] == 1.0 and r["refuted_claims_count"] == 0),
                "fastest_single_run": min(group, key=lambda r: r["wall_seconds"] or 1e9)["run_id"],
                "cheapest_single_run": min(group, key=lambda r: r["peak_proxy_cny"] or 1e9)["run_id"],
                "stitching_forbidden": True,
            }
        per_task[task_id] = {"spec": spec, "runs": rows, "by_product": by_product}

    total_runs = sum(len(b["runs"]) for b in present.values())
    total_invalidated = sum(len(b["index"].get("invalidated_attempts", [])) for b in present.values())
    total_cny = sum(float(b["index"].get("total_peak_proxy_cny") or 0) for b in present.values())

    matrix = {
        "generated_from": sorted(present),
        "videos": VIDEOS,
        "tasks": {
            t: {
                "batch": s["batch"], "video": s["video"], "demand": s["demand"],
                "demand_note": s["demand_note"],
                "video_duration_s": VIDEOS[s["video"]]["duration_s"],
            }
            for t, s in TASKS.items() if t in per_task
        },
        "coverage_separation": {
            "video_types_covered": sorted({s["video"] for t, s in TASKS.items() if t in per_task}),
            "video_duration_span_s": sorted({VIDEOS[s["video"]]["duration_s"] for t, s in TASKS.items() if t in per_task}),
            "demand_classes_covered": sorted({d for t, s in TASKS.items() if t in per_task for d in s["demand"]}),
            "note": (
                "Duration coverage and type coverage are different axes. Three tasks on M01 "
                "cover one video type and one duration, not three independent capabilities. "
                "T01/T02/T12 share M01_static_board, so they are not counted as independent "
                "video-type coverage."
            ),
        },
    }

    aggregate = {
        "generated_from": sorted(present),
        "formal_runs_total": total_runs,
        "invalidated_attempts_total": total_invalidated,
        "attempts_total": total_runs + total_invalidated,
        "proxy_cny_total": round(total_cny, 6),
        "actual_billed_amount": "unknown",
        "per_task": per_task,
        "no_cross_task_pooled_frontier": True,
        "no_stitched_product_points": True,
        "reliability": {
            b: {
                "formal_runs": len(v["runs"]),
                "natural_completions": sum(1 for r in v["runs"].values() if r.get("state") == "completed"),
                "invalidated_attempts": v["index"].get("invalidated_attempts", []),
            }
            for b, v in present.items()
        },
        "curves": {
            b: v["curves"].get("integrity", {})
            for b, v in present.items()
        },
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "BENCHMARK_COVERAGE_MATRIX.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    (OUT / "BENCHMARK_AGGREGATE_RESULTS.json").write_text(
        json.dumps(aggregate, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(f"batches present: {sorted(present)}")
    print(f"formal runs: {total_runs}  invalidated: {total_invalidated}  proxy CNY: {total_cny:.6f}")
    print(f"tasks with data: {sorted(per_task)}")
    for task, block in per_task.items():
        for product, row in block["by_product"].items():
            print(f"  {task:28s} {product:3s} n={len(row['rounds'])} U={row['understanding_mean']:.2f} "
                  f"wall_med={row['wall_median_s']} cny_med={row['cost_median_cny']} clean={row['clean_runs']}")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
