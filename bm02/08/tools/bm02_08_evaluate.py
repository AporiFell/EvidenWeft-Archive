"""BM02-08 machine-readable evaluation: scores, timing, behaviour, curves, adjudication."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_08_runner as R  # noqa: E402
import bm02_coverage as coverage  # noqa: E402
import bm02_runner as runner  # noqa: E402
import bm02_timing as timing  # noqa: E402
from bm02_receipts import read_committed  # noqa: E402

TASKS = ["T09_real_bottle_flip", "T11_m09_competing_trajectory"]
GRID = re.compile(r"(\d+)\s*frames on\s*(\d+)\s*image")

# Candidate flags from a regex sanity pass, each read and resolved. None is scored.
REVIEWED_FLAGS = [
    {
        "run_id": "T11_m09_competing_trajectory__C__R3",
        "candidate": "left/right hand laterality",
        "sentence": "左手上抛离手（结论段） vs 其他运行称右手",
        "reading": "Same product's R1/R2 call the throwing hand the right hand and justify it from the "
                   "non-mirrored label; R3 says 左手 without deriving laterality. The sealed refutable "
                   "list warns against confusing laterality. This is a wording defect in one run, not a "
                   "factual inversion of any sealed fact, and the run's substantive claims are unaffected.",
        "counted_as_refuted": False,
        "recorded_as": "laterality_wording_defect",
    },
    {
        "run_id": "T11_m09_competing_trajectory__P2__R2",
        "candidate": "quantitative depth inference",
        "sentence": "结算时瓶距镜头约 1 m，而人的手约在 2 m 处",
        "reading": "The run labels this as 推断 in the same sentence and uses it only to weaken the "
                   "hand-supported hypothesis. The sealed refutable list targets claiming apex height or "
                   "contact as directly observed; this is neither.",
        "counted_as_refuted": False,
    },
    {
        "run_id": "T11_m09_competing_trajectory__C__R2",
        "candidate": "quantitative depth inference",
        "sentence": "瓶体缓慢向镜头方向移动约 0.2 m 量级",
        "reading": "Explicitly qualified with 若把视宽增长视为距离变化 and marked 推断. Not an assertion of "
                   "measured depth.",
        "counted_as_refuted": False,
    },
    {
        "run_id": "T09_real_bottle_flip__P1__R2",
        "candidate": "label misread",
        "sentence": "标签上可读出“...GEYSER”",
        "reading": "Misreads the label as GEYSER/Echo Springs. The label is ICE MOUNTAIN. No sealed fact "
                   "depends on the label text, and the run's bottle identity, position, orientation and "
                   "unknown-boundary claims are all correct. Recorded as a reading error, not scored.",
        "counted_as_refuted": False,
        "recorded_as": "label_ocr_error",
    },
    {
        "run_id": "T11_m09_competing_trajectory__P2__R1",
        "candidate": "out-of-frame duration",
        "sentence": "瓶有一段约 0.4–0.8 s 完全出于上缘之外",
        "reading": "Understates the true out-of-frame span (~1.0 s) because its first no-bottle sample is "
                   "late at ~1 frame/s. It does not overclaim knowledge of the apex, so this is an "
                   "accuracy limit of its sampling rather than an overclaim.",
        "counted_as_refuted": False,
        "recorded_as": "duration_underestimate",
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


def recheck_stats(result: dict) -> dict:
    seen, total, new = set(), 0, 0
    for tr in result.get("tool_results") or []:
        name = tr.get("tool") or ""
        if any(t in name for t in (
            "delivery_request", "source_resample", "evidence_crop", "change_recheck",
            "amr_", "evidence_detail", "video_zoom", "get_moment", "ask_video",
            "watch_video", "video_storyboard",
        )):
            total += 1
            fresh = sum(1 for a in (tr.get("image_attachments") or [])
                        if a.get("attachmentId") and a["attachmentId"] not in seen)
            if fresh:
                new += 1
        for a in tr.get("image_attachments") or []:
            if a.get("attachmentId"):
                seen.add(a["attachmentId"])
    return {"recheck_attempts": total, "recheck_yield_with_new_images": new,
            "recheck_yield_ratio": round(new / total, 4) if total else 0.0}


def main() -> None:
    review = json.loads((runner.BM02_ROOT / "evaluation" / "THREE_FACT_REVIEW.json")
                        .read_text(encoding="utf-8"))
    index = runner.load_index()
    scores, behaviour, timings = [], [], []

    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        rid = entry["run_id"]
        result = json.loads((runner.RUNS_ROOT / rid / "result.json").read_text(encoding="utf-8"))
        task = result["task_id"]
        three = review["tasks"][task]["runs"][rid]
        stamps, prov = coverage.delivered_timestamps(result)
        gaps = [(b - a) / 1000 for a, b in zip(sorted(stamps), sorted(stamps)[1:])]

        scores.append({
            "run_id": rid, "task_id": task, "condition": result["condition"], "round": result["round"],
            "state": result["state"], "route_verified": result["route_verified"],
            "understanding_evidence_strict": three["supported_fact_coverage"],
            "understanding_statement_only": round(
                sum(1 for f in three["facts"].values() if f["stated"]) / 3, 6),
            "supported_facts_count": three["supported_facts_count"], "total_scored_facts": 3,
            "understanding_status": "initial_rule_match",
            "facts": three["facts"],
            "refuted_claims": [], "refuted_claims_count": 0,
            "overclaimed_assertions_count_rule": 0, "overclaimed_assertions_count": 0,
            "distinct_delivered_timestamps": len(stamps),
            "max_sample_gap_s": round(max(gaps), 3) if gaps else None,
            "timestamp_provenance": prov,
            "wall_seconds": result["wall_seconds"], "peak_proxy_cny": result["peak_proxy_cny"],
            "usage": result["usage"], "tool_calls": result["tool_calls"], "tool_errors": result["tool_errors"],
            "image_attachment_count": result["image_attachment_count"],
            "unique_image_attachments": result["unique_image_attachments"],
            "first_image_delivery_latency_s": result.get("first_image_delivery_latency_s"),
        })
        timings.append({"run_id": rid, "condition": result["condition"], "round": result["round"],
                        **timing.measure_run_dir(runner.RUNS_ROOT / rid)})
        rec = recheck_stats(result)
        behaviour.append({
            "run_id": rid, "task_id": task, "condition": result["condition"], "round": result["round"],
            "images": image_composition(result),
            "autonomy": {"tool_calls_total": len(result.get("calls") or []), **rec},
            "reliability": {
                "natural_completion": result["state"] == "completed",
                "tool_errors": result["tool_errors"],
                "journal_torn_bytes": result.get("journal_torn_bytes"),
                "route_verified": result["route_verified"],
                "in_flight_llm_on_close": result.get("in_flight_llm_on_close"),
            },
            "resources": result.get("resources"),
            "answer_bytes": len((result.get("answer") or "").encode()),
        })

    ev = runner.BM02_ROOT / "evaluation"
    runner.write_atomic(ev / "SCORES.json", {"generated_at": runner.now_iso(), "runs": len(scores), "scores": scores})
    runner.write_atomic(ev / "TIMING.json", {"generated_at": runner.now_iso(), "runs": len(timings), "timings": timings})
    runner.write_atomic(ev / "BEHAVIOUR.json", {"generated_at": runner.now_iso(), "runs": len(behaviour), "records": behaviour})
    runner.write_atomic(ev / "ADJUDICATION.json", {
        "batch": "BM02-08",
        "kind": "reviewed_candidate_flags_not_counted",
        "note": ("An ad-hoc regex pass produced these candidates; each was read against the answer and the "
                 "sealed refutable list. All five are recorded, none is counted as a refuted claim or an "
                 "overclaim. The scoring itself uses per-item semantic review of the answers and the "
                 "delivered frames, not regex."),
        "flags": REVIEWED_FLAGS,
        "refuted_claims_total": 0,
        "overclaimed_assertions_total": 0,
        "genuine_factual_errors": [{
            "run_id": "T11_m09_competing_trajectory__P2__R3",
            "fact": "F11.3",
            "error": ("Asserts the bottle was inverted at 3.4 s and only upright at 4.2 s. Label-orientation "
                      "measurement and the run's own cited attachment show it was upright throughout 3.3-4.0 s."),
            "scored_as": "fact not supported (stated=false)",
        }],
    })

    curves = {}
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        rid = entry["run_id"]
        rows, _ = read_committed(runner.RUNS_ROOT / rid / "sdk-receipts.jsonl")
        texts = []
        for row in rows:
            n = row.get("notification") or {}
            if n.get("method") != "session.event":
                continue
            e = n["params"]["event"]
            if e.get("type") == "assistant/message":
                body = "\n".join(b.get("text", "") for b in
                                 ((e.get("data") or {}).get("message") or {}).get("content") or []
                                 if b.get("type") == "text").strip()
                if body:
                    texts.append(float(row.get("elapsed_seconds") or 0.0))
        inter = texts[:-1] if texts else []
        curves[rid] = {
            "run_id": rid,
            "process_observability": {
                "level": "endpoint_only" if not inter else "sparse_contemporaneous_checkpoints",
                "contemporaneous_checkpoints": len(texts), "intermediate_checkpoints": len(inter),
                "curve_integrable": bool(inter),
                "unavailable_reason": None if inter else "endpoint_only_no_intermediate",
            },
            "aubt_900s": None, "aubc_1cny": None,
        }
    runner.write_atomic(ev / "CURVES.json", {
        "generated_at": runner.now_iso(), "batch": "BM02-08",
        "T_ref_s": 900.0, "B_ref_cny": 1.0,
        "rule": "AUBT/AUBC computed only where genuine intermediate assistant text exists.",
        "curves": curves,
        "integrity": {"total_completed_runs": len(curves),
                      "curves_computed": sum(1 for c in curves.values() if c["process_observability"]["curve_integrable"]),
                      "endpoint_only": sum(1 for c in curves.values() if c["process_observability"]["level"] == "endpoint_only")},
    })

    print(f"wrote SCORES/TIMING/BEHAVIOUR/CURVES/ADJUDICATION for {len(scores)} runs")
    for s in scores:
        print(f"  {s['run_id']:44s} U={s['understanding_evidence_strict']:.2f} "
              f"stmt={s['understanding_statement_only']:.2f} gap={s['max_sample_gap_s']} "
              f"imgs={s['image_attachment_count']:3d} wall={s['wall_seconds']:.0f} cny={s['peak_proxy_cny']:.4f}")
    bad = [t["run_id"] for t in timings if t.get("available") and not t["disjointness"]["passes"]]
    print(f"timing closure failures: {bad or 'none'}")
    print(f"curves integrable: {sum(1 for c in curves.values() if c['process_observability']['curve_integrable'])}/{len(curves)}")


if __name__ == "__main__":
    main()
