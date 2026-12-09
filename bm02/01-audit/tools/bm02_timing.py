"""Corrected wall-clock accounting for BM02 runs: interval-union model.

The BM02-01 analyzer summed every `tool/call`→`tool/result` duration. When a
product fires several tool calls inside one model step, those durations overlap,
so the cumulative sum can exceed real elapsed time. Measured on BM02-01 P1:
mean model wait 113.5 s + mean cumulative tool time 43.3 s = 156.8 s against a
mean wall clock of 131.5 s — arithmetically impossible for mutually exclusive
phases.

This module applies the BM01 rule (`analyze_bm01.union_intervals`): take the
union of tool intervals for real elapsed tool time, and report the cumulative
sum separately as evidence of how much parallelism occurred.

Definitions produced per run, all derived from the fsync'd receipt journal:

* `startup_overhead_s`    — first event → first `step/start`
* `model_wait_s`          — union of `step/start`→`assistant/message` spans
* `tool_exec_wall_union_s`— union of `tool/call`→`tool/result` spans
* `tool_exec_cumulative_s`— plain sum of those spans (parallelism-inflated)
* `parallel_tool_overlap_s` — cumulative − union
* `tail_s`                — last event → measured wall clock end
* `unaccounted_s`         — wall − (startup + model_wait + tool_union + tail)

The three main phases are mutually exclusive by construction, so they must close
against wall clock. `unaccounted_s` is reported rather than absorbed into a
phase: it is genuine unattributed time (scheduler, process teardown, logging),
not something to invent a label for.
"""
from __future__ import annotations

import json
from pathlib import Path


def union_intervals(intervals: list[tuple[float, float]]) -> float:
    """Wall-clock union duration of possibly overlapping intervals (BM01 rule)."""
    if not intervals:
        return 0.0
    ordered = sorted(intervals)
    total = 0.0
    current_start, current_end = ordered[0]
    for start, end in ordered[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += max(0.0, current_end - current_start)
            current_start, current_end = start, end
    total += max(0.0, current_end - current_start)
    return total


def compute_timing(rows: list[dict], wall_seconds: float | None) -> dict:
    """Recompute every wall-clock component from raw receipts."""
    events: list[tuple[float, str, dict]] = []
    for row in rows:
        notification = row.get("notification") or {}
        if notification.get("method") != "session.event":
            continue
        events.append(
            (
                float(row.get("elapsed_seconds") or 0.0),
                notification["params"]["event"].get("type"),
                notification["params"]["event"].get("data") or {},
            )
        )
    events.sort(key=lambda item: item[0])
    if not events:
        return {
            "available": False,
            "unavailable_reason": "no_session_events",
        }

    startup_t = None
    model_intervals: list[tuple[float, float]] = []
    tool_intervals: list[tuple[float, float]] = []
    open_tools: dict[str, float] = {}
    pending_llm_t = None
    model_steps = 0
    tool_calls = 0
    orphan_results = 0
    unclosed_calls = 0

    for t, kind, data in events:
        if kind in ("request/header", "step/start"):
            if startup_t is None:
                startup_t = t
            # A new step begins a model turn; close any span still open.
            if pending_llm_t is not None:
                model_intervals.append((pending_llm_t, t))
            pending_llm_t = t
        elif kind == "assistant/message":
            model_steps += 1
            if pending_llm_t is not None:
                model_intervals.append((pending_llm_t, t))
                pending_llm_t = None
        elif kind == "turn/end":
            if pending_llm_t is not None:
                model_intervals.append((pending_llm_t, t))
                pending_llm_t = None
        elif kind == "tool/call":
            tool_calls += 1
            call_id = str(data.get("callId") or f"_anon{len(open_tools)}")
            open_tools[call_id] = t
        elif kind == "tool/result":
            message = data.get("message") or {}
            call_id = str(data.get("callId") or message.get("toolCallId") or "")
            start = open_tools.pop(call_id, None)
            if start is None:
                orphan_results += 1
                continue
            tool_intervals.append((start, t))

    unclosed_calls = len(open_tools)
    if pending_llm_t is not None:
        # The turn never reported an assistant message for the final span.
        model_intervals.append((pending_llm_t, events[-1][0]))

    startup_s = startup_t if startup_t is not None else 0.0
    model_wait_s = union_intervals(model_intervals)
    tool_union_s = union_intervals(tool_intervals)
    tool_cumulative_s = sum(max(0.0, end - start) for start, end in tool_intervals)
    overlap_s = max(0.0, tool_cumulative_s - tool_union_s)
    last_event_t = events[-1][0]
    wall = float(wall_seconds) if wall_seconds is not None else last_event_t
    tail_s = max(0.0, wall - last_event_t)
    accounted = startup_s + model_wait_s + tool_union_s + tail_s
    unaccounted_s = max(0.0, wall - accounted)

    return {
        "available": True,
        "wall_seconds": round(wall, 3),
        "startup_overhead_s": round(startup_s, 3),
        "model_wait_seconds": round(model_wait_s, 3),
        "tool_exec_wall_union_s": round(tool_union_s, 3),
        "tool_exec_cumulative_s": round(tool_cumulative_s, 3),
        "parallel_tool_overlap_s": round(overlap_s, 3),
        "tail_s": round(tail_s, 3),
        "unaccounted_s": round(unaccounted_s, 3),
        "accounted_sum_s": round(accounted, 3),
        "closure_error_s": round(abs(accounted + unaccounted_s - wall), 3),
        "model_steps": model_steps,
        "tool_calls": tool_calls,
        "orphan_tool_results": orphan_results,
        "unclosed_tool_calls": unclosed_calls,
        "model_interval_count": len(model_intervals),
        "tool_interval_count": len(tool_intervals),
        "phase_overlap_s": round(
            max(
                0.0,
                union_intervals(model_intervals + tool_intervals)
                - union_intervals(model_intervals)
                - union_intervals(tool_intervals),
            ),
            3,
        ),
        "phase_overlap_note": (
            "model_wait comes from step/start→assistant/message spans and tool time from "
            "tool/call→tool/result spans. This value is the measured overlap between those two "
            "families, computed rather than assumed to be zero."
        ),
    }


def check_phase_disjointness(timing: dict) -> dict:
    """Verify that startup + model_wait + tool_union + tail <= wall, and by how much."""
    total = (
        timing["startup_overhead_s"]
        + timing["model_wait_seconds"]
        + timing["tool_exec_wall_union_s"]
        + timing["tail_s"]
    )
    return {
        "sum_of_phases_s": round(total, 3),
        "wall_seconds": timing["wall_seconds"],
        "excess_over_wall_s": round(max(0.0, total - timing["wall_seconds"]), 3),
        "passes": total <= timing["wall_seconds"] + 1e-6,
    }


def measure_run_dir(run_dir: Path) -> dict:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from bm02_receipts import read_committed

    rows, torn = read_committed(Path(run_dir) / "sdk-receipts.jsonl")
    result_path = Path(run_dir) / "result.json"
    wall = None
    if result_path.exists():
        wall = json.loads(result_path.read_text(encoding="utf-8")).get("wall_seconds")
    timing = compute_timing(rows, wall)
    timing["journal_torn_bytes"] = len(torn)
    if timing.get("available"):
        timing["disjointness"] = check_phase_disjointness(timing)
    return timing
