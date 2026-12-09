"""Per-run evidence, autonomy and reliability metrics for BM02-01.

These are the dimensions that cannot be read off the answer text alone: they
count what the observer actually did with the tools, from the receipt journal and
the tool results.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402

# Tools that constitute a self-initiated blind-spot recheck, per the frozen
# Autonomy definition. Kept product-agnostic where the semantics match.
RECHECK_TOOLS = {
    # VisuReach
    "source_resample",
    "delivery_request",
    "evidence_crop",
    "change_recheck",
    "amr_refine",
    "amr_scope",
    "compare_object_views",
    "evidence_detail",
    "relation_figure2",
    "observation_query",
    # storyboard
    "video_zoom",
    "video_locate",
    # watch-skill
    "mcp__watch_skill__get_moment",
    "mcp__watch_skill__ask_video",
    "mcp__watch_skill__analyze_hook",
    "mcp__watch_skill__extract_bug_report",
    "mcp__watch_skill__watch_video",
}

# Tools that produce a first coarse glance rather than a targeted recheck.
COARSE_TOOLS = {
    "video_open",
    "video_probe",
    "video_storyboard",
    "mcp__watch_skill__watch_video",
    "mcp__watch_skill__list_videos",
    "catalog_search",
    "observation_coverage",
    "observer_guide",
}


def classify_tool(name: str | None) -> str:
    if not name:
        return "other"
    if name in COARSE_TOOLS:
        return "coarse"
    if name in RECHECK_TOOLS:
        return "recheck"
    return "other"


def measure_run(result: dict, score: dict) -> dict:
    tool_results = result.get("tool_results") or []
    calls = result.get("calls") or []

    # ---- evidence ------------------------------------------------------
    total_images = result.get("image_attachment_count") or 0
    unique_images = result.get("unique_image_attachments") or 0
    cited = score.get("delivered_unique_timestamps") or 0
    answer = result.get("answer") or ""

    # Did the answer cite a timestamp it actually received? Count how many of the
    # delivered timestamps appear in the final answer text.
    answer_times = set()
    for match in re.finditer(r"(?<![\d:])(\d{1,2}):([0-5]\d)(?:\.(\d{1,2}))?", answer):
        minutes, seconds, frac = match.groups()
        ms = (int(minutes) * 60 + int(seconds)) * 1000 + (int((frac + "00")[:3]) if frac else 0)
        answer_times.add(ms)
    for match in re.finditer(r"(?<![\d.])(\d{1,2}\.\d{1,2})\s*(?:s\b|秒)", answer):
        answer_times.add(int(round(float(match.group(1)) * 1000)))
    delivered_sample = set(score.get("delivered_timestamp_sample_ms") or [])
    cited_delivered = len(answer_times & delivered_sample)

    # ---- autonomy ------------------------------------------------------
    acted_after_first_image = False
    recheck_attempts = 0
    recheck_with_new_images = 0
    seen_image_ids: set[str] = set()
    for tool_result in tool_results:
        if tool_result.get("images"):
            acted_after_first_image = True
        kind = classify_tool(tool_result.get("tool"))
        if kind == "recheck":
            recheck_attempts += 1
            new = 0
            for attachment in tool_result.get("image_attachments") or []:
                key = attachment.get("attachmentId")
                if key and key not in seen_image_ids:
                    new += 1
            if new:
                recheck_with_new_images += 1
        for attachment in tool_result.get("image_attachments") or []:
            key = attachment.get("attachmentId")
            if key:
                seen_image_ids.add(key)

    # ---- reliability ---------------------------------------------------
    tool_errors = sum(1 for r in tool_results if r.get("is_error"))
    error_tool_names = sorted(
        {r.get("tool") for r in tool_results if r.get("is_error")}
    )
    recovered = 0
    for previous, current in zip(tool_results, tool_results[1:]):
        if previous.get("is_error") and current.get("tool") == previous.get("tool") and not current.get("is_error"):
            recovered += 1

    return {
        "run_id": result["run_id"],
        "task_id": result["task_id"],
        "product": result["condition"],
        "round": result["round"],
        "evidence": {
            "images_delivered": total_images,
            "unique_images": unique_images,
            "duplicate_images": total_images - unique_images,
            "duplicate_ratio": round((total_images - unique_images) / total_images, 4)
            if total_images
            else 0.0,
            "delivered_unique_timestamps": cited,
            "answer_cited_timestamps": len(answer_times),
            "answer_cited_delivered_timestamps": cited_delivered,
            "cited_delivered_ratio": round(cited_delivered / len(delivered_sample), 4)
            if delivered_sample
            else 0.0,
            "answer_bytes": len(answer.encode("utf-8")),
        },
        "autonomy": {
            "tool_calls_total": len(calls),
            "first_image_then_more_work": acted_after_first_image,
            "blindspot_recheck_attempts": recheck_attempts,
            "blindspot_recheck_with_new_images": recheck_with_new_images,
            "recheck_yield_ratio": round(
                recheck_with_new_images / recheck_attempts, 4
            )
            if recheck_attempts
            else 0.0,
            "tool_call_sequence": [c.get("name") for c in calls],
        },
        "reliability": {
            "natural_completion": result.get("state") == "completed",
            "tool_error_count": tool_errors,
            "tool_error_tools": error_tool_names,
            "exception_recovery_count": recovered,
            "journal_torn_bytes": result.get("journal_torn_bytes"),
            "route_verified": result.get("route_verified"),
            "in_flight_llm_on_close": result.get("in_flight_llm_on_close"),
        },
    }


def main() -> None:
    index = runner.load_index()
    scores = {
        s["run_id"]: s
        for s in json.loads(
            (runner.BM02_ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8")
        )["scores"]
    }
    records = []
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        run_id = entry["run_id"]
        result = json.loads((runner.RUNS_ROOT / run_id / "result.json").read_text(encoding="utf-8"))
        records.append(measure_run(result, scores[run_id]))
    out = runner.BM02_ROOT / "evaluation" / "BEHAVIOUR.json"
    runner.write_atomic(
        out,
        {"generated_at": runner.now_iso(), "runs": len(records), "records": records},
    )
    print(f"wrote {out}")
    for r in records:
        print(
            f"  {r['run_id']:44s} imgs={r['evidence']['images_delivered']:3d} "
            f"uniq={r['evidence']['unique_images']:3d} "
            f"recheck={r['autonomy']['blindspot_recheck_attempts']:2d} "
            f"err={r['reliability']['tool_error_count']}"
        )


if __name__ == "__main__":
    main()
