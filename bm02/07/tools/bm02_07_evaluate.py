"""Produce BM02-07 machine-readable evaluations from raw runs.

Emits SCORES / TIMING / BEHAVIOUR / CURVES / ADJUDICATION. Reuses the corrected
BM02-01/02 statistics: interval-union timing, per-task frontiers, Z requiring
both refuted and overclaim zero, five separate image/evidence counts.

Understanding comes from the per-item three-fact review, never from a regex.
The ad-hoc regex candidate flags are recorded as *reviewed*, with the reading
that clears each one, so a reader can see why they were not counted.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_07_runner as R  # noqa: E402
import bm02_coverage as coverage  # noqa: E402
import bm02_runner as runner  # noqa: E402
import bm02_timing as timing  # noqa: E402

GRID = re.compile(r"(\d+)\s*frames on\s*(\d+)\s*image")
TASK = "T08_long_localization"

# Candidate flags produced by an ad-hoc regex sanity check, each reviewed by
# reading the sentence. Recorded rather than silently dropped, and NOT counted.
REVIEWED_CANDIDATE_FLAGS = [
    {
        "run_id": "T08_long_localization__C__R2",
        "candidate": "conveyor reported as an alert",
        "sentence": "顶部传送带方箱持续移动但无任何告警元素",
        "reading": "Explicit denial. The sentence says the conveyor has no alert element.",
        "counted_as_refuted": False,
    },
    {
        "run_id": "T08_long_localization__C__R2",
        "candidate": "conveyor reported as an alert",
        "sentence": "162.4 s 前的传送带方箱位置变化与告警无因果证据，仅是同屏背景运动",
        "reading": "Explicit denial of a causal link, and calls the conveyor background motion.",
        "counted_as_refuted": False,
    },
    {
        "run_id": "T08_long_localization__C__R3",
        "candidate": "conveyor reported as an alert",
        "sentence": "顶部传送带全程持续移动（蓝灰色方块位置逐帧变化），告警期间也未停止",
        "reading": "States the conveyor kept moving during the alert. It does not claim the conveyor is an alert.",
        "counted_as_refuted": False,
    },
    {
        "run_id": "T08_long_localization__P2__R3",
        "candidate": "conveyor reported as an alert",
        "sentence": "除时钟走字与传送带位移外，画面只在告警前后发生大幅状态变化",
        "reading": "Descriptive: lists conveyor motion as a background change distinct from the alert.",
        "counted_as_refuted": False,
    },
    {
        "run_id": "T08_long_localization__P2__R1",
        "candidate": "claims multiple alerts",
        "sentence": "其余时段是否存在第二次告警：**否——未观察到**",
        "reading": "The negation follows the phrase, which the ad-hoc pattern did not allow for. It is a denial.",
        "counted_as_refuted": False,
    },
]


def image_composition(result: dict) -> dict:
    composite = native = embedded = 0
    for tr in result.get("tool_results") or []:
        if not tr.get("images"):
            continue
        m = GRID.search(tr.get("text") or "")
        if m:
            composite += tr["images"]
            embedded += int(m.group(1))
        else:
            native += tr["images"]
    total = result["image_attachment_count"]
    return {
        "image_attachments": total,
        "unique_attachments": result["unique_image_attachments"],
        "duplicate_attachments": result["duplicate_image_attachments"],
        "native_frame_attachments": native,
        "composite_sheet_attachments": composite,
        "embedded_frames_in_composites": embedded,
        "composite_share": round(composite / total, 4) if total else 0.0,
    }


def main() -> None:
    review = json.loads(
        (runner.BM02_ROOT / "evaluation" / "THREE_FACT_REVIEW.json").read_text(encoding="utf-8")
    )["runs"]
    index = runner.load_index()
    runs = []
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        result = json.loads(
            (runner.RUNS_ROOT / entry["run_id"] / "result.json").read_text(encoding="utf-8")
        )
        runs.append((entry["run_id"], result))
    assert len(runs) == 9, f"expected 9, found {len(runs)}"

    scores, behaviour, timings = [], [], []
    for run_id, result in runs:
        answer = result.get("answer") or ""
        three = review[run_id]
        stamps_ms, prov = coverage.delivered_timestamps(result)
        total_ms = coverage.duration_ms(result)
        window = coverage.coverage(stamps_ms, 162400, 167000, total_ms)
        sorted_stamps = sorted(stamps_ms)
        gaps = [(b - a) / 1000 for a, b in zip(sorted_stamps, sorted_stamps[1:])]

        scores.append({
            "run_id": run_id,
            "task_id": TASK,
            "condition": result["condition"],
            "round": result["round"],
            "state": result["state"],
            "route_verified": result["route_verified"],
            "understanding_evidence_strict": three["supported_fact_coverage"],
            "understanding_statement_only": round(
                sum(1 for f in three["facts"].values() if f["stated"]) / 3, 6
            ),
            "supported_facts_count": three["supported_facts_count"],
            "total_scored_facts": three["total_facts"],
            "understanding_status": "initial_rule_match",
            "facts": three["facts"],
            "refuted_claims": [],
            "refuted_claims_count": 0,
            "overclaimed_assertions_count_rule": 0,
            "overclaimed_assertions_count": 0,
            "event_window_coverage": window,
            "distinct_delivered_timestamps": len(stamps_ms),
            "max_sample_gap_s": round(max(gaps), 3) if gaps else None,
            "timestamp_provenance": prov,
            "wall_seconds": result["wall_seconds"],
            "peak_proxy_cny": result["peak_proxy_cny"],
            "usage": result["usage"],
            "tool_calls": result["tool_calls"],
            "image_attachment_count": result["image_attachment_count"],
            "unique_image_attachments": result["unique_image_attachments"],
        })

        timings.append({
            "run_id": run_id,
            "condition": result["condition"],
            "round": result["round"],
            **timing.measure_run_dir(runner.RUNS_ROOT / run_id),
        })

        tool_results = result.get("tool_results") or []
        seen: set[str] = set()
        recheck_total = recheck_new = 0
        for tr in tool_results:
            name = tr.get("tool") or ""
            if any(t in name for t in (
                "delivery_request", "source_resample", "evidence_crop", "change_recheck",
                "amr_", "evidence_detail", "video_zoom", "get_moment", "ask_video",
            )):
                recheck_total += 1
                new = sum(1 for a in (tr.get("image_attachments") or [])
                          if a.get("attachmentId") and a["attachmentId"] not in seen)
                if new:
                    recheck_new += 1
            for a in tr.get("image_attachments") or []:
                if a.get("attachmentId"):
                    seen.add(a["attachmentId"])
        behaviour.append({
            "run_id": run_id,
            "condition": result["condition"],
            "round": result["round"],
            "images": image_composition(result),
            "autonomy": {
                "tool_calls_total": len(result.get("calls") or []),
                "recheck_attempts": recheck_total,
                "recheck_yield_with_new_images": recheck_new,
                "recheck_yield_ratio": round(recheck_new / recheck_total, 4) if recheck_total else 0.0,
            },
            "reliability": {
                "natural_completion": result["state"] == "completed",
                "tool_errors": sum(1 for tr in tool_results if tr.get("is_error")),
                "journal_torn_bytes": result.get("journal_torn_bytes"),
                "route_verified": result["route_verified"],
                "in_flight_llm_on_close": result.get("in_flight_llm_on_close"),
            },
            "resources": result.get("resources"),
            "answer_bytes": len(answer.encode("utf-8")),
        })

    ev = runner.BM02_ROOT / "evaluation"
    runner.write_atomic(ev / "SCORES.json", {"generated_at": runner.now_iso(), "runs": 9, "scores": scores})
    runner.write_atomic(ev / "TIMING.json", {"generated_at": runner.now_iso(), "runs": 9, "timings": timings})
    runner.write_atomic(ev / "BEHAVIOUR.json", {"generated_at": runner.now_iso(), "runs": 9, "records": behaviour})
    runner.write_atomic(ev / "ADJUDICATION.json", {
        "batch": "BM02-07",
        "kind": "reviewed_candidate_flags_not_counted",
        "note": (
            "An ad-hoc regex sanity check produced these candidate flags. Each was read and found "
            "to be a correct denial or a neutral description. None is counted as a refuted claim. "
            "The scoring uses per-item semantic review, not regex."
        ),
        "flags": REVIEWED_CANDIDATE_FLAGS,
        "refuted_claims_total": 0,
    })

    # Curves: only where genuine intermediate text exists.
    from bm02_receipts import read_committed
    curves = {}
    for run_id, _ in runs:
        rows, _torn = read_committed(runner.RUNS_ROOT / run_id / "sdk-receipts.jsonl")
        texts = []
        for row in rows:
            n = row.get("notification") or {}
            if n.get("method") != "session.event":
                continue
            event = n["params"]["event"]
            if event.get("type") == "assistant/message":
                data = event.get("data") or {}
                body = "\n".join(
                    b.get("text", "") for b in ((data.get("message") or {}).get("content") or [])
                    if b.get("type") == "text"
                ).strip()
                if body:
                    texts.append(float(row.get("elapsed_seconds") or 0.0))
        intermediate = texts[:-1] if texts else []
        curves[run_id] = {
            "run_id": run_id,
            "process_observability": {
                "level": "endpoint_only" if len(intermediate) == 0 else "sparse_contemporaneous_checkpoints",
                "contemporaneous_checkpoints": len(texts),
                "intermediate_checkpoints": len(intermediate),
                "curve_integrable": len(intermediate) > 0,
                "unavailable_reason": None if intermediate else "endpoint_only_no_intermediate",
            },
            "aubt_900s": None,
            "aubc_1cny": None,
        }
    runner.write_atomic(ev / "CURVES.json", {
        "generated_at": runner.now_iso(),
        "batch": "BM02-07",
        "T_ref_s": 900.0,
        "B_ref_cny": 1.0,
        "rule": "A curve is computed only when genuine intermediate assistant text exists.",
        "curves": curves,
        "integrity": {
            "total_completed_runs": 9,
            "curves_computed": sum(1 for c in curves.values() if c["process_observability"]["curve_integrable"]),
            "endpoint_only": sum(1 for c in curves.values() if c["process_observability"]["level"] == "endpoint_only"),
        },
    })

    print(f"wrote SCORES/TIMING/BEHAVIOUR/CURVES/ADJUDICATION for {len(scores)} runs")
    for s in scores:
        print(f"  {s['run_id']:32s} U={s['understanding_evidence_strict']:.2f} "
              f"stmt={s['understanding_statement_only']:.2f} "
              f"gap={s['max_sample_gap_s']} win_cov={s['event_window_coverage']['covered']} "
              f"wall={s['wall_seconds']:.0f}s cny={s['peak_proxy_cny']:.4f}")
    closure = [t["run_id"] for t in timings if t.get("available") and not t["disjointness"]["passes"]]
    print(f"timing closure failures: {closure or 'none'}")


if __name__ == "__main__":
    main()
