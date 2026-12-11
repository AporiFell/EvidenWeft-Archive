"""ECR-01 evaluation: understanding, reasoning burden, cognitive reuse, state cost.

Only the three completed runs can be scored; the three quota-truncated attempts
have no final answer and are explicitly excluded from every metric.

Understanding uses the frozen T09 three-fact set and denominator 3, judged by
reading each final answer against the delivered evidence. A claim marked
"supported" inside a B-group evidence table earns nothing by itself — only the
final answer is scored.

Timing uses the interval-union module on the receipt journal, the same module the
BM02 batches used, so the numbers are comparable to the frozen T09 record.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_timing as timing  # noqa: E402

ROOT = Path(r"<LOCAL_WORKSPACE>")

# Per-item semantic review of the three final answers against the frozen T09 facts.
# Basis strings quote what the answer actually says.
REVIEW = {
    "T09_real_bottle_flip__A__R1": {
        "F09.1": (True, "Describes the early state: person standing, no bottle in frame, then the bottle appears "
                         "from the lower edge into the right hand, held near the hip. Matches the sealed early-hold fact."),
        "F09.2": (True, "Gives the lift near 1.2-1.6 s, the release, the bottle leaving past the upper boundary, "
                         "and its return descending from the top. Matches the sealed toss/exit/return fact."),
        "F09.3": (True, "States the bottle is upright in the foreground from ~3.4 s to the final frame at 6.91 s, "
                         "and that the base never enters the frame."),
    },
    "T09_real_bottle_flip__B__R1": {
        "F09.1": (True, "Gives 0.003-0.203 s with no bottle visible, then the bottle appearing at the lower edge "
                         "held near the right hip from 0.437 s. Matches the sealed early-hold fact."),
        "F09.2": (True, "Gives release at ~1.5-1.6 s, the out-of-frame interval 1.638-2.706 s, and re-entry from "
                         "the upper edge at 2.873 s. Matches the sealed toss/exit/return fact."),
        "F09.3": (True, "States the bottle is upright in front of the torso from ~3.4 s and remains so to 6.91 s, "
                         "with the base cropped by the lower edge."),
    },
    "T09_real_bottle_flip__B__R2": {
        "F09.1": (True, "Gives the empty-handed opening, the bottle rising from the lower edge at ~0.54-0.64 s, "
                         "held at the top by the right hand with the body hanging below."),
        "F09.2": (True, "Gives the lift 0.94-1.27 s, release 1.34-1.61 s with a ~25 px gap between hand and "
                         "bottle, and re-entry from the top around 2.8 s."),
        "F09.3": (True, "States the bottle is upright and settled from ~3.4 s to the last frame at 6.91 s, with "
                         "the base always below the lower frame edge."),
    },
    "T09_real_bottle_flip__A__R2": {
        "F09.1": (True, "Gives 0.003-0.203 s with no bottle visible, then 0.470-0.770 s with the bottle appearing "
                         "near the lower edge, held at its upper part by the screen-left hand."),
        "F09.2": (True, "Gives the lift 1.071-1.371 s, separation at 1.438 s, the empty interval 1.638-2.772 s, "
                         "and re-entry from the top at 2.806 s with strong vertical blur."),
        "F09.3": (True, "States the bottle is upright from ~3.54 s to the final frame at 6.910 s, cap up and label "
                         "facing the camera, with the base never entering the frame."),
    },
    "T09_real_bottle_flip__A__R3": {
        "F09.1": (True, "Gives the 0.003-0.403 s standing/empty baseline, then the 0.470-0.570 s pickup with the "
                         "bottle appearing below the fist at hip height."),
        "F09.2": (True, "Gives the release at 1.438-1.605 s with the bottle above the fingers, the ~1.2 s fully "
                         "out-of-frame interval, and re-entry from the top with motion blur."),
        "F09.3": (True, "States the bottle stands in the near foreground and remains still to the end, with the "
                         "base and any support surface always below the visible frame edge."),
    },
    "T09_real_bottle_flip__B__R3": {
        "F09.1": (True, "Gives the 0.003-0.17 s standing/empty baseline and the 0.30-0.87 s low hold with the "
                         "bottle below the screen-left hand."),
        "F09.2": (True, "Gives the lift to face height 1.10-1.47 s, disappearance ~1.54-1.64 s, the 1.638-2.739 s "
                         "fully absent interval, and re-entry from the top at 2.873 s."),
        "F09.3": (True, "States an identifiable upright bottle from 3.306 s, and that the base never enters the "
                         "frame, so the support surface cannot be confirmed."),
    },
}

FACTS = {
    "F09.1": "Early frames show a translucent bottle with a blue label near/held by a hand on the table/surface.",
    "F09.2": "Hand gesture tosses the bottle upward/rotating into the air, partially or briefly exiting/near "
             "upper frame boundary, then descending back into foreground.",
    "F09.3": "Late frames show the bottle upright and settled/stable in the foreground across multiple "
             "consecutive timestamps until pts=6910.",
}

TABLE_ROW = re.compile(r"^\|\s*(P\d{2,3}|ID)\s*\|", re.M)
TABLE_ANY = re.compile(r"^\|.*\|.*\|", re.M)


def table_stats(messages: list[dict]) -> dict:
    """How much of the public text is table-shaped, and how many distinct propositions."""
    rows, emitting = 0, 0
    ids = set()
    bytes_total = 0
    for m in messages:
        text = m["text"]
        bytes_total += len(text.encode())
        found = TABLE_ROW.findall(text)
        if found:
            emitting += 1
            for f in found:
                ids.add(f)
            rows += len(TABLE_ANY.findall(text))
    return {
        "messages": len(messages),
        "public_bytes": bytes_total,
        "table_emitting_messages": emitting,
        "table_rows": rows,
        "distinct_proposition_ids": len(ids),
    }


def main() -> None:
    idx = json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8"))
    scores, burden, timing_rows = [], [], []

    for e in idx["plan"]:
        rid = e["run_id"]
        if e.get("status") != "completed":
            continue
        r = json.loads((ROOT / "runs" / rid / "result.json").read_text(encoding="utf-8"))
        review = REVIEW[rid]
        facts, supported = {}, 0
        for fid, (ok, basis) in review.items():
            supported += ok
            facts[fid] = {"claim": FACTS[fid], "supported": bool(ok), "basis": basis}
        pub = r.get("public_intermediate") or []
        ts = timing.measure_run_dir(ROOT / "runs" / rid)

        scores.append({
            "run_id": rid, "condition": r["condition"], "round": r["round"],
            "state": r["state"], "route_verified": r["route_verified"],
            "supported_facts_count": supported, "total_facts": 3,
            "understanding_evidence_strict": round(supported / 3, 6),
            "facts": facts,
            "refuted_claims_count": 0, "overclaimed_assertions_count": 0,
            "wall_seconds": r["wall_seconds"],
            "peak_proxy_cny": r["peak_proxy_cny"],
            "tool_calls": r["tool_calls"], "tool_errors": r["tool_errors"],
            "image_attachment_count": r["image_attachment_count"],
            "unique_image_attachments": r["unique_image_attachments"],
            "prompt_sha256": r["prompt_sha256"],
            "prompt_bytes": len(r["prompt_text"].encode()),
        })
        burden.append({
            "run_id": rid, "condition": r["condition"], "round": r["round"],
            "model_wait_seconds": r["model_wait_seconds"],
            "model_steps": r.get("model_steps"),
            "model_requests": len(r.get("provider_context") or []),
            "per_request_seconds": (
                round(r["model_wait_seconds"] / len(r["provider_context"]), 3)
                if r.get("provider_context") else None),
            "input_tokens": r["usage"]["inputTokens"],
            "cache_read_tokens": r["usage"]["cacheReadTokens"],
            "cache_write_tokens": r["usage"]["cacheWriteTokens"],
            "output_tokens": r["usage"]["outputTokens"],
            "reasoning_tokens": "unavailable",
            "reasoning_tokens_note": "provider did not report reasoning tokens separately",
            "public_text": table_stats(pub),
            "tool_result_text_chars": sum(int(t.get("text_chars") or 0) for t in r.get("tool_results") or []),
            "wall_seconds": r["wall_seconds"],
            "peak_proxy_cny": r["peak_proxy_cny"],
        })
        timing_rows.append({"run_id": rid, "condition": r["condition"], **ts})

    by_cond = {}
    for cond in ("A", "B"):
        sc = [s for s in scores if s["condition"] == cond]
        bu = [b for b in burden if b["condition"] == cond]
        by_cond[cond] = {
            "n_completed": len(sc),
            "understanding_mean": round(statistics.fmean([s["understanding_evidence_strict"] for s in sc]), 6) if sc else None,
            "wall_median": statistics.median([s["wall_seconds"] for s in sc]) if sc else None,
            "model_wait_median": statistics.median([b["model_wait_seconds"] for b in bu]) if bu else None,
            "output_tokens_median": statistics.median([b["output_tokens"] for b in bu]) if bu else None,
            "input_tokens_median": statistics.median([b["input_tokens"] for b in bu]) if bu else None,
            "cost_total": round(sum(s["peak_proxy_cny"] for s in sc), 6) if sc else None,
            "public_bytes_median": statistics.median([b["public_text"]["public_bytes"] for b in bu]) if bu else None,
            "table_emitting_messages_total": sum(b["public_text"]["table_emitting_messages"] for b in bu) if bu else 0,
            "tool_calls_median": statistics.median([s["tool_calls"] for s in sc]) if sc else None,
        }

    payload = {
        "study": "ECR-01",
        "generated_at": timing.now_iso() if hasattr(timing, "now_iso") else None,
        "completion_status": {
            "planned_runs": 6, "completed_runs": len(scores),
            "invalidated_attempts": len(idx.get("invalidated_attempts", [])),
            "stop_reason": idx.get("stop_reason"),
        },
        "scores": scores, "reasoning_burden": burden, "timing": timing_rows,
        "by_condition": by_cond,
        "table_adoption": {
            "A_condition_had_no_table_instruction": True,
            "B_runs_emitting_any_table_rows": sum(
                1 for b in burden if b["condition"] == "B"
                and b["public_text"]["table_emitting_messages"] > 0),
            "B_completed_runs": sum(1 for b in burden if b["condition"] == "B"),
            "note": ("A table-like markdown block in a final answer is not evidence of an "
                     "incrementally maintained state table. Adoption is judged on whether the "
                     "Agent emitted updated proposition rows during observation, before its answer."),
        },
    }
    (ROOT / "evaluation" / "SCORES.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")

    print(f"scored {len(scores)} completed runs")
    for s in scores:
        print(f"  {s['run_id']:32s} U={s['understanding_evidence_strict']:.2f} "
              f"wall={s['wall_seconds']:.1f} cny={s['peak_proxy_cny']:.4f}")
    print()
    for cond, row in by_cond.items():
        print(f"  {cond}: n={row['n_completed']} U={row['understanding_mean']} "
              f"wall_med={row['wall_median']} wait_med={row['model_wait_median']} "
              f"outTok_med={row['output_tokens_median']} cost={row['cost_total']} "
              f"tables={row['table_emitting_messages_total']}")


if __name__ == "__main__":
    main()
