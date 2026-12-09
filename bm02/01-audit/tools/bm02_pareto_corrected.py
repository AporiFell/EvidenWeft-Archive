"""Per-task Pareto frontiers with the corrected zero-error definition.

Corrections against the BM02-01 release:

1. **Z now requires BOTH** `refuted_claims_count == 0` **and**
   `overclaimed_assertions_count == 0`. The earlier release filtered on refuted
   claims only, so a run could enter the zero-error frontier while making
   assertions the pixels cannot support.
2. **Per-task frontiers are the primary result.** A 100% understanding score on
   three different tasks does not represent equal observation work, so a pooled
   single-run frontier across tasks cannot rank products. The pooled frontier is
   retained as auxiliary statistics with an explicit limitation note.
3. **No stitched product points.** A product's frontier point must come from one
   real run. The per-product repeated-trial summary therefore reports the best
   single run on each axis separately and never combines one round's fastest time
   with another round's lowest cost.

Overclaim counts used here are the adjudicated ones: only flags that survive
manual reading count as genuine. Runs with an undecided flag are reported as
`disputed` and excluded from Z/CZ but kept in S with a marker, because silently
treating "pending review" as "clean" would overstate reliability.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402

STATS = runner.BM02_ROOT / "evaluation" / "BM02_01_CORRECTED_STATS.json"
SCORES = runner.BM02_ROOT / "evaluation" / "SCORES.json"
OUT = runner.BM02_ROOT / "PARETO_FRONTIERS_CORRECTED.json"

TASKS = runner.TASKS
PRODUCTS = runner.PRODUCTS


def dominates(a: dict, b: dict) -> bool:
    at_least_as_good = (
        a["understanding"] >= b["understanding"]
        and a["wall_seconds"] <= b["wall_seconds"]
        and a["peak_proxy_cny"] <= b["peak_proxy_cny"]
    )
    strictly_better = (
        a["understanding"] > b["understanding"]
        or a["wall_seconds"] < b["wall_seconds"]
        or a["peak_proxy_cny"] < b["peak_proxy_cny"]
    )
    return at_least_as_good and strictly_better


def frontier(points: list[dict]) -> list[dict]:
    return sorted(
        [
            candidate
            for candidate in points
            if not any(
                dominates(other, candidate) for other in points if other is not candidate
            )
        ],
        key=lambda p: (-p["understanding"], p["wall_seconds"]),
    )


def build_points(stats: dict, scores: dict) -> list[dict]:
    points = []
    for run_id, score in scores.items():
        over = stats["overclaims"][run_id]
        refuted = score["refuted_claims_count"]
        genuine_over = over["adjudicated_genuine_count"]
        disputed = over["pending_arbitration_count"]
        points.append(
            {
                "run_id": run_id,
                "task_id": score["task_id"],
                "product": score["condition"],
                "round": score["round"],
                "understanding": score["supported_fact_coverage"],
                "wall_seconds": score["wall_seconds"],
                "peak_proxy_cny": score["peak_proxy_cny"],
                "refuted_claims_count": refuted,
                "genuine_overclaims": genuine_over,
                "disputed_overclaims": disputed,
                "rule_flags": over["rule_output_count"],
                "clean_completion": score["clean_completion"],
                # Z and CZ require zero refuted AND zero genuine overclaims.
                "zero_error_eligible": refuted == 0 and genuine_over == 0 and disputed == 0,
                "zero_error_eligible_including_disputed": refuted == 0
                and genuine_over == 0,
            }
        )
    return points


def main() -> None:
    stats = json.loads(STATS.read_text(encoding="utf-8"))
    scores_payload = json.loads(SCORES.read_text(encoding="utf-8"))
    scores = {s["run_id"]: s for s in scores_payload["scores"]}
    points = build_points(stats, scores)

    def bundle(subset: list[dict]) -> dict:
        standard = frontier(subset)
        z_pool = [p for p in subset if p["zero_error_eligible"]]
        z_relaxed = [p for p in subset if p["zero_error_eligible_including_disputed"]]
        cz_pool = [p for p in z_pool if p["clean_completion"]]
        return {
            "S_standard": standard,
            "Z_zero_error": frontier(z_pool),
            "CZ_complete_zero_error": frontier(cz_pool),
            "counts": {
                "all": len(subset),
                "zero_error_pool": len(z_pool),
                "zero_error_pool_if_disputed_counted_clean": len(z_relaxed),
                "complete_zero_pool": len(cz_pool),
            },
            "excluded_from_Z": [
                {
                    "run_id": p["run_id"],
                    "refuted": p["refuted_claims_count"],
                    "genuine_overclaims": p["genuine_overclaims"],
                    "disputed": p["disputed_overclaims"],
                }
                for p in subset
                if not p["zero_error_eligible"]
            ],
        }

    per_task = {task: bundle([p for p in points if p["task_id"] == task]) for task in TASKS}
    pooled = bundle(points)

    # Per-product repeated-trial summary: each figure comes from one real run.
    product_rounds = {}
    for task in TASKS:
        product_rounds[task] = {}
        for product in PRODUCTS:
            group = sorted(
                [p for p in points if p["task_id"] == task and p["product"] == product],
                key=lambda p: p["round"],
            )
            if not group:
                continue
            fastest = min(group, key=lambda p: p["wall_seconds"])
            cheapest = min(group, key=lambda p: p["peak_proxy_cny"])
            product_rounds[task][product] = {
                "rounds": [
                    {
                        "round": p["round"],
                        "run_id": p["run_id"],
                        "understanding": p["understanding"],
                        "wall_seconds": p["wall_seconds"],
                        "peak_proxy_cny": p["peak_proxy_cny"],
                        "zero_error_eligible": p["zero_error_eligible"],
                    }
                    for p in group
                ],
                "understanding_mean": round(
                    statistics.fmean([p["understanding"] for p in group]), 6
                ),
                "understanding_min": min(p["understanding"] for p in group),
                "understanding_max": max(p["understanding"] for p in group),
                "wall_median_s": round(
                    statistics.median([p["wall_seconds"] for p in group]), 3
                ),
                "wall_min_s": min(p["wall_seconds"] for p in group),
                "wall_max_s": max(p["wall_seconds"] for p in group),
                "cost_median_cny": round(
                    statistics.median([p["peak_proxy_cny"] for p in group]), 6
                ),
                "cost_min_cny": min(p["peak_proxy_cny"] for p in group),
                "cost_max_cny": max(p["peak_proxy_cny"] for p in group),
                "cost_total_cny": round(sum(p["peak_proxy_cny"] for p in group), 6),
                "clean_runs": sum(1 for p in group if p["clean_completion"]),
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
                    "fastest_single_run and cheapest_single_run are DIFFERENT real runs when their "
                    "rounds differ. They are reported separately and must never be combined into "
                    "one hypothetical product point."
                ),
            }

    payload = {
        "benchmark": "VisuReach-BM02",
        "batch": "BM02-01",
        "kind": "corrected_frontiers",
        "generated_at": runner.now_iso(),
        "domination_definition": "p dominates q iff U_p>=U_q and T_p<=T_q and C_p<=C_q with at least one strict inequality",
        "objectives": {
            "understanding": "maximize supported_fact_coverage",
            "wall_seconds": "minimize",
            "peak_proxy_cny": "minimize",
        },
        "zero_error_definition": {
            "Z": "refuted_claims_count == 0 AND genuine adjudicated overclaimed_assertions_count == 0 AND no flag pending arbitration",
            "CZ": "Z and clean_completion",
            "change_from_previous_release": (
                "The previous release filtered Z on refuted_claims_count only. Overclaims are now "
                "counted as errors too, which is what the frozen Z definition requires."
            ),
        },
        "primary_result": "per_task",
        "per_task": per_task,
        "auxiliary": {
            "pooled_all_tasks": pooled,
            "limitation": (
                "A pooled frontier across tasks compares runs that did different work. All three "
                "tasks reach 100% coverage, so the pooled frontier is ordered almost entirely by "
                "speed and cost and cannot support a product-competitiveness claim. Use "
                "per_task for any product comparison."
            ),
        },
        "repeated_trial_summary": product_rounds,
        "all_points": points,
    }
    runner.write_atomic(OUT, payload)
    print(f"wrote {OUT}")
    for task in TASKS:
        counts = per_task[task]["counts"]
        print(
            f"\n{task}  all={counts['all']} Z={counts['zero_error_pool']} "
            f"CZ={counts['complete_zero_pool']}"
        )
        for name in ("S_standard", "Z_zero_error", "CZ_complete_zero_error"):
            entries = per_task[task][name]
            print(f"  {name}: {len(entries)}")
            for p in entries:
                print(
                    f"     {p['run_id']:44s} U={p['understanding']:.2f} "
                    f"T={p['wall_seconds']:6.1f} C={p['peak_proxy_cny']:.4f}"
                )
        for entry in per_task[task]["excluded_from_Z"]:
            print(
                f"  EXCLUDED {entry['run_id']}: refuted={entry['refuted']} "
                f"genuine_over={entry['genuine_overclaims']} disputed={entry['disputed']}"
            )


if __name__ == "__main__":
    main()
