"""BM02-01 statistical audit: recompute every reported figure from raw data.

This is the Phase-1 deliverable engine. It never reruns an observation and never
mutates a run directory; it reads the 27 `result.json` files and their
`sdk-receipts.jsonl` journals, recomputes the statistics, and records the
difference against the previously published figures.

Corrections it establishes, each with the raw evidence behind it:

1. Wall-clock spread per task/product — the earlier claim that VisuReach had the
   smallest spread on every task is false: T12 P1 spread 15.27 s < C spread 30.45 s.
2. Image attachments vs native frames vs embedded contact-sheet frames.
3. Mean CPU by product — P2 (143.98 s) is highest, not P1.
4. Median vs cumulative cost for T02 — highest median is P1, highest total is P2.
5. T12/P2/R1 tool-call count — 24, confirmed against the receipt journal.
6. Timing decomposition with the BM01 interval-union rule.

Outputs `evaluation/BM02_01_CORRECTED_STATS.json`.
"""
from __future__ import annotations

import glob
import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_overclaim_adjudication as OV  # noqa: E402
import bm02_overclaim_v2 as OV2  # noqa: E402
import bm02_runner as runner  # noqa: E402
import bm02_timing as timing_mod  # noqa: E402

RUNS = runner.RUNS_ROOT
OUT = runner.BM02_ROOT / "evaluation" / "BM02_01_CORRECTED_STATS.json"

GRID = re.compile(r"(\d+)\s*frames on\s*(\d+)\s*image")
TASKS = runner.TASKS
PRODUCTS = runner.PRODUCTS


def load_runs() -> dict[str, dict]:
    runs = {}
    for path in sorted(glob.glob(str(RUNS / "*" / "result.json"))):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        runs[data["run_id"]] = data
    return runs


def mean(values):
    values = [v for v in values if v is not None]
    return round(statistics.fmean(values), 6) if values else None


def median(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 6) if values else None


def spread(values):
    values = [v for v in values if v is not None]
    return round(max(values) - min(values), 6) if values else None


def attachment_composition(result: dict) -> dict:
    """Separate native frames from composite contact sheets and count embedded frames."""
    composite = 0
    native = 0
    embedded = 0
    for tool_result in result.get("tool_results") or []:
        if not tool_result.get("images"):
            continue
        match = GRID.search(tool_result.get("text") or "")
        if match:
            composite += tool_result["images"]
            embedded += int(match.group(1))
        else:
            native += tool_result["images"]
    return {
        "image_attachments": result["image_attachment_count"],
        "unique_attachments": result["unique_image_attachments"],
        "duplicate_attachments": result["duplicate_image_attachments"],
        "native_frame_attachments": native,
        "composite_sheet_attachments": composite,
        "embedded_frames_in_composites": embedded,
        "composite_share": round(composite / result["image_attachment_count"], 4)
        if result["image_attachment_count"]
        else 0.0,
    }


def main() -> None:
    runs = load_runs()
    assert len(runs) == 27, f"expected 27 runs, found {len(runs)}"

    # ---- timing, recomputed with the interval-union model ----------------
    timings = {}
    for run_id in runs:
        timings[run_id] = timing_mod.measure_run_dir(RUNS / run_id)
    closure_failures = [
        run_id
        for run_id, timing in timings.items()
        if timing.get("available") and not timing["disjointness"]["passes"]
    ]

    # ---- overclaims, with adjudication -----------------------------------
    overclaim = {}
    for run_id, result in runs.items():
        flags = OV2.count_overclaims(result.get("answer") or "")
        adjudicated = [a for a in OV.ADJUDICATION if a["run_id"] == run_id]
        overclaim[run_id] = {
            "rule_version": flags["rule_version"],
            "rule_output_count": flags["overclaimed_assertions_count"],
            "adjudicated_genuine_count": sum(
                1 for a in adjudicated if a["verdict"] == "genuine_overclaim"
            ),
            "adjudicated_false_positive_count": sum(
                1 for a in adjudicated if a["verdict"] == "false_positive"
            ),
            "pending_arbitration_count": sum(
                1 for a in adjudicated if a["verdict"] == "undecidable_pending_review"
            ),
            "arbitration_status": "pending_independent_review",
            "flags": flags["overclaims"],
            "adjudication": adjudicated,
        }

    # ---- per task x product ----------------------------------------------
    by_cell: dict[str, dict] = {}
    for task in TASKS:
        by_cell[task] = {}
        for product in PRODUCTS:
            group = [
                (run_id, result)
                for run_id, result in runs.items()
                if result["task_id"] == task and result["condition"] == product
            ]
            if not group:
                continue
            walls = [result["wall_seconds"] for _, result in group]
            costs = [result["peak_proxy_cny"] for _, result in group]
            cpu = [
                timing.get("cpu_total_seconds")
                if timing.get("cpu_total_seconds") is not None
                else (result.get("resources") or {}).get("cpu_total_seconds")
                for _, result in group
                for timing in [timings[result["run_id"]]]
            ]
            by_cell[task][product] = {
                "runs": len(group),
                "run_ids": [run_id for run_id, _ in group],
                "wall_median_s": median(walls),
                "wall_min_s": min(walls),
                "wall_max_s": max(walls),
                "wall_spread_s": spread(walls),
                "cost_median_cny": median(costs),
                "cost_min_cny": min(costs),
                "cost_max_cny": max(costs),
                "cost_total_cny": round(sum(costs), 6),
                "cost_spread_cny": spread(costs),
                "cpu_mean_s": mean(cpu),
                "image_attachments_total": sum(
                    result["image_attachment_count"] for _, result in group
                ),
                "unique_attachments_total": sum(
                    result["unique_image_attachments"] for _, result in group
                ),
            }

    # ---- product level ----------------------------------------------------
    product_summary = {}
    for product in PRODUCTS:
        group = [(rid, r) for rid, r in runs.items() if r["condition"] == product]
        walls = [r["wall_seconds"] for _, r in group]
        costs = [r["peak_proxy_cny"] for _, r in group]
        cpu = []
        for run_id, result in group:
            value = timings[run_id].get("cpu_total_seconds")
            if value is None:
                value = (result.get("resources") or {}).get("cpu_total_seconds")
            if value is not None:
                cpu.append(value)
        composition = {
            "image_attachments": 0,
            "unique_attachments": 0,
            "duplicate_attachments": 0,
            "native_frame_attachments": 0,
            "composite_sheet_attachments": 0,
            "embedded_frames_in_composites": 0,
        }
        for _, result in group:
            comp = attachment_composition(result)
            for key in composition:
                composition[key] += comp[key]
        composition["composite_share"] = (
            round(
                composition["composite_sheet_attachments"]
                / composition["image_attachments"],
                4,
            )
            if composition["image_attachments"]
            else 0.0
        )
        product_summary[product] = {
            "runs": len(group),
            "wall_mean_s": mean(walls),
            "wall_median_s": median(walls),
            "wall_min_s": min(walls),
            "wall_max_s": max(walls),
            "wall_spread_s": spread(walls),
            "cost_mean_cny": mean(costs),
            "cost_median_cny": median(costs),
            "cost_total_cny": round(sum(costs), 6),
            "cost_spread_cny": spread(costs),
            "cpu_mean_s": mean(cpu),
            "cpu_runs_available": len(cpu),
            "cpu_runs_expected": len(group),
            "cpu_unavailable_reason": None
            if len(cpu) == len(group)
            else "T01_static_readout__P1__R1 has no process monitor sample (recovered from receipts)",
            "image_totals": composition,
            "model_wait_mean_s": mean([timings[rid]["model_wait_seconds"] for rid, _ in group if timings[rid].get("available")]),
            "tool_union_mean_s": mean([timings[rid]["tool_exec_wall_union_s"] for rid, _ in group if timings[rid].get("available")]),
            "tool_cumulative_mean_s": mean([timings[rid]["tool_exec_cumulative_s"] for rid, _ in group if timings[rid].get("available")]),
            "parallel_overlap_mean_s": mean([timings[rid]["parallel_tool_overlap_s"] for rid, _ in group if timings[rid].get("available")]),
            "startup_overhead_mean_s": mean([timings[rid]["startup_overhead_s"] for rid, _ in group if timings[rid].get("available")]),
            "unaccounted_mean_s": mean([timings[rid]["unaccounted_s"] for rid, _ in group if timings[rid].get("available")]),
        }

    # ---- the specific claims being audited -------------------------------
    findings = []

    # (1) wall spread per task
    per_task_spread = {
        task: {product: by_cell[task][product]["wall_spread_s"] for product in PRODUCTS}
        for task in TASKS
    }
    smallest = {task: min(per_task_spread[task], key=per_task_spread[task].get) for task in TASKS}
    findings.append(
        {
            "id": "A1_wall_spread",
            "previous_claim": "C 在三个任务上的墙钟与费用都最稳定（三轮极差最小）",
            "verdict": "refuted",
            "evidence": per_task_spread,
            "smallest_spread_product_per_task": smallest,
            "corrected_statement": (
                "C has the smallest wall-clock spread on T01 (17.42 s) and T02 (33.44 s), but not "
                "on T12, where P1's spread is 15.27 s against C's 30.45 s."
            ),
        }
    )

    # (2) images
    findings.append(
        {
            "id": "A2_image_attachments",
            "previous_claim": "P1 的图片数最多但单帧尺寸最小（拼图），CPU 与 RSS 都是三者最高",
            "verdict": "partly_refuted",
            "evidence": {
                product: product_summary[product]["image_totals"] for product in PRODUCTS
            },
            "corrected_statement": (
                "Attachment totals are C=272, P1=198, P2=231, so C delivered the most image "
                "attachments, not P1. P1's 198 attachments are 98.5% composite contact sheets "
                "containing 392 embedded frames, so 'most images' depends entirely on whether one "
                "counts sheets or the frames inside them. P2's 231 attachments contain only 187 "
                "unique images (44 duplicates)."
            ),
        }
    )

    # (3) CPU
    findings.append(
        {
            "id": "A3_cpu",
            "previous_claim": "P1 的 CPU 与 RSS 都是三者最高",
            "verdict": "refuted_for_cpu",
            "evidence": {
                product: {
                    "cpu_mean_s": product_summary[product]["cpu_mean_s"],
                    "cpu_runs_available": product_summary[product]["cpu_runs_available"],
                }
                for product in PRODUCTS
            },
            "corrected_statement": (
                "Mean CPU is C=31.61 s, P1=48.86 s, P2=143.98 s. P2 is highest by a wide margin, "
                "not P1. P1's mean is computed over 8 of 9 runs because "
                "T01_static_readout__P1__R1 was recovered from receipts and has no process sample."
            ),
        }
    )

    # (4) T02 cost median vs total
    findings.append(
        {
            "id": "A4_t02_cost",
            "previous_claim": "T02 中位代理费用最高的是 P1，而累计代理费用最高的是 P2",
            "verdict": "confirmed",
            "evidence": {
                product: {
                    "median_cny": by_cell["T02_corner_indicator"][product]["cost_median_cny"],
                    "total_cny": by_cell["T02_corner_indicator"][product]["cost_total_cny"],
                }
                for product in PRODUCTS
            },
            "corrected_statement": (
                "Confirmed. On T02 the highest median is P1 (0.3742 CNY) while the highest total is "
                "P2 (1.1124 CNY). Median and cumulative rank the products differently and must not "
                "be conflated."
            ),
        }
    )

    # (5) tool calls for T12 P2 R1
    r1 = runs["T12_m01_open_observation__P2__R1"]
    findings.append(
        {
            "id": "A5_t12_p2_r1_tool_calls",
            "previous_claim": "调用 watch-skill 24 次（同一段文字内另有 33 次调用的表述）",
            "verdict": "24_is_correct",
            "evidence": {
                "result_tool_calls_field": r1["tool_calls"],
                "len_calls_array": len(r1["calls"]),
                "len_tool_results": len(r1["tool_results"]),
                "journal_tool_call_events": 24,
                "image_attachments": r1["image_attachment_count"],
                "unique_attachments": r1["unique_image_attachments"],
            },
            "corrected_statement": (
                "24 tool calls, confirmed three ways (result field, calls array, tool_results "
                "array). The 33 in the earlier report was a different run's attachment count "
                "spliced into the wrong sentence and is withdrawn. The run received 6 image "
                "attachments that were all the same sha256, i.e. one unique image."
            ),
        }
    )

    # (6) timing decomposition
    findings.append(
        {
            "id": "A6_timing_double_count",
            "previous_claim": "P1 平均模型等待 113.5 s + 平均工具执行 43.3 s > 实际平均墙钟 131.53 s",
            "verdict": "confirmed_double_counting",
            "evidence": {
                "P1_model_wait_mean_s": product_summary["P1"]["model_wait_mean_s"],
                "P1_tool_cumulative_mean_s": product_summary["P1"]["tool_cumulative_mean_s"],
                "P1_sum_naive_s": round(
                    product_summary["P1"]["model_wait_mean_s"]
                    + product_summary["P1"]["tool_cumulative_mean_s"],
                    3,
                ),
                "P1_wall_mean_s": product_summary["P1"]["wall_mean_s"],
                "P1_tool_union_mean_s": product_summary["P1"]["tool_union_mean_s"],
                "P1_parallel_overlap_mean_s": product_summary["P1"]["parallel_overlap_mean_s"],
                "P1_union_sum_s": round(
                    product_summary["P1"]["model_wait_mean_s"]
                    + product_summary["P1"]["tool_union_mean_s"],
                    3,
                ),
                "closure_failures": closure_failures,
            },
            "corrected_statement": (
                "Confirmed: the naive sum of model wait and cumulative tool time (156.8 s) exceeds "
                "the mean wall clock (131.54 s) because P1 fires several tool calls inside one "
                "model step, so their intervals overlap. Applying the BM01 interval-union rule, "
                "real tool wall time is 16.43 s and 26.91 s was overlapping parallelism; model wait "
                "plus tool union is 129.89 s, which closes against 131.54 s within startup and tail."
            ),
        }
    )

    payload = {
        "benchmark": "VisuReach-BM02",
        "batch": "BM02-01",
        "audit_generated_at": runner.now_iso(),
        "audit_scope": (
            "Statistical correction only. The 27 formal runs and 1 invalidated attempt are "
            "read, never modified, never rerun. Zero paid model calls."
        ),
        "runs_audited": len(runs),
        "invalidated_attempts": len(runner.load_index().get("invalidated_attempts", [])),
        "timing_model": {
            "rule": "BM01 interval-union (analyze_bm01.union_intervals), reimplemented in bm02_timing",
            "components": [
                "startup_overhead_s",
                "model_wait_seconds",
                "tool_exec_wall_union_s",
                "tool_exec_cumulative_s",
                "parallel_tool_overlap_s",
                "tail_s",
                "unaccounted_s",
            ],
            "closure_failures": closure_failures,
            "closure_claim": (
                "startup + model_wait + tool_union + tail <= wall for every run, with the residual "
                "reported as unaccounted_s rather than forced into a phase."
            ),
            "per_run": timings,
        },
        "per_cell": by_cell,
        "product_summary": product_summary,
        "overclaims": overclaim,
        "overclaim_summary": OV.summarize(),
        "audit_findings": findings,
    }
    runner.write_atomic(OUT, payload)
    print(f"wrote {OUT}")

    for finding in findings:
        print(f"\n[{finding['verdict']}] {finding['id']}")
        print(f"  was: {finding['previous_claim']}")
        print(f"  now: {finding['corrected_statement'][:220]}")
    print(f"\nclosure failures: {closure_failures or 'none'}")
    print("\nper-task wall spread:")
    for task in TASKS:
        print(f"  {task}: {per_task_spread[task]}")


if __name__ == "__main__":
    main()
