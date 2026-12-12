"""Build PERFORMANCE_BREAKDOWN.json and REASONING_TRACE_MANIFEST.json.

All numbers are read from evaluation/EXTRACT.json and the runs' own receipts;
nothing is estimated. Token figures are the host-reported usage fields only.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path("<local-path>")
EXTRACT = json.loads((ROOT / "evaluation" / "EXTRACT.json").read_text(encoding="utf-8"))
LOCK = json.loads((ROOT / "EXPERIMENT_LOCK.json").read_text(encoding="utf-8"))
A = EXTRACT["runs"]["A"]
B = EXTRACT["runs"]["B"]


def numbers(run: dict) -> dict:
    usage = run["usage"] or {}
    timing = run["timing"]
    resources = run["resources"] or {}
    return {
        "wall_seconds": run["wall_seconds"],
        "model_wait_seconds": run["model_wait_seconds"],
        "tool_execution_seconds_reported": run["tool_execution_seconds"],
        "tool_union_seconds_all": timing["all_tool_union_s"],
        "vision_tool_union_seconds": timing["vision_tool_union_s"],
        "vision_tool_cumulative_seconds": timing["vision_tool_cumulative_s"],
        "claim_tool_union_seconds": timing["claim_tool_union_s"],
        "claim_tool_cumulative_seconds": timing["claim_tool_cumulative_s"],
        "startup_and_other_seconds": round(
            (run["wall_seconds"] or 0)
            - (run["model_wait_seconds"] or 0)
            - timing["all_tool_union_s"],
            3,
        ),
        "model_steps": run["model_steps"],
        "turns": run["turns"],
        "tool_calls": run["tool_calls"],
        "tool_errors": run["tool_errors"],
        "vision_tool_calls": len(run["vision_calls"]),
        "claim_tool_calls": len(run["claim_calls"]),
        "image_attachment_count": run["image_attachment_count"],
        "unique_image_attachments": run["unique_image_attachments"],
        "evidence_ids_delivered": len(run["evidence"]),
        "usage": usage,
        "input_tokens": usage.get("inputTokens"),
        "cache_read_tokens": usage.get("cacheReadTokens"),
        "cache_write_tokens": usage.get("cacheWriteTokens"),
        "output_tokens": usage.get("outputTokens"),
        "total_tokens": usage.get("totalTokens"),
        "proxy_cost_cny": run["peak_proxy_cny"],
        "cpu_user_seconds": resources.get("cpu_user_seconds"),
        "cpu_system_seconds": resources.get("cpu_system_seconds"),
        "cpu_total_seconds": resources.get("cpu_total_seconds"),
        "peak_rss_mb": resources.get("peak_rss_mb"),
        "persistent_data_bytes": resources.get("persistent_data_bytes"),
        "cache_bytes": resources.get("cache_bytes"),
        "answer_chars": run["answer_chars"],
        "intermediate_public_messages": len(run["intermediate_assistant_messages"]),
    }


a = numbers(A)
b = numbers(B)

trace = B["claim_store"]["trace"]
latency_by_op: dict[str, dict] = {}
for row in trace:
    op = row.get("op")
    bucket = latency_by_op.setdefault(op, {"calls": 0, "total_ms": 0, "chars": 0, "max_ms": 0})
    bucket["calls"] += 1
    bucket["total_ms"] += row.get("elapsed_ms") or 0
    bucket["max_ms"] = max(bucket["max_ms"], row.get("elapsed_ms") or 0)
    bucket["chars"] += row.get("response_chars") or 0
for bucket in latency_by_op.values():
    bucket["mean_ms"] = round(bucket["total_ms"] / bucket["calls"], 3) if bucket["calls"] else None

claim_response_chars = sum(call["result_chars"] for call in B["claim_calls"])
vision_response_chars = sum(call["result_chars"] for call in B["vision_calls"])

claim_tool_schema_bytes = 6268  # measured in the engineering preflight (B schema minus A schema size)
preflight = json.loads((ROOT / "preflight" / "ENGINEERING_PREFLIGHT.json").read_text(encoding="utf-8"))
claim_tool_schema_bytes = preflight["conditions"]["B"]["cases"][0]["detail"]["claim_tool_schema_bytes"]
schema_delta_bytes = (
    preflight["conditions"]["B"]["initial_surface"]["schema_bytes"]
    - preflight["conditions"]["A"]["initial_surface"]["schema_bytes"]
)

# ---- confound: the two models chose different video_open analysis depths -----
import json as _json

a_args = _json.loads(next(c["arguments"] for c in __import__("json").loads(
    (ROOT / "runs" / "T09_real_bottle_flip__A__R1" / "result.json").read_text(encoding="utf-8"))["calls"]
    if c["name"] == "video_open"))
b_args = _json.loads(next(c["arguments"] for c in _json.loads(
    (ROOT / "runs" / "T09_real_bottle_flip__B__R1" / "result.json").read_text(encoding="utf-8"))["calls"]
    if c["name"] == "video_open"))
a_open = next(row for row in A["tool_timeline"] if row["name"] == "video_open")
b_open = next(row for row in B["tool_timeline"] if row["name"] == "video_open")

confound = {
    "id": "video_open_analysis_depth",
    "observed": {
        "A_video_open_arguments": a_args,
        "B_video_open_arguments": b_args,
        "A_video_open_seconds": a_open["duration_s"],
        "B_video_open_seconds": b_open["duration_s"],
    },
    "effect": (
        "Condition B voluntarily requested analysis=full, which runs the full measurement pass; condition A used the "
        "default source binding. This is a model choice inside the condition, not an effect of the claim tool, and it "
        "accounts for most of the raw wall-clock and vision-tool difference."
    ),
    "extra_seconds_relative_to_A_opening": round(b_open["duration_s"] - a_open["duration_s"], 3),
    "wall_seconds_if_opening_were_equal": round((B["wall_seconds"] or 0) - (b_open["duration_s"] - a_open["duration_s"]), 3),
    "consequence": (
        "The raw wall-clock and cost difference between A and B must not be read as the cost of the claim mechanism. "
        "No correction is applied to the reported numbers; the raw values and this confound are both reported."
    ),
}

breakdown = {
    "study": "ECR-03",
    "confounds": [confound],
    "generated_from": "evaluation/EXTRACT.json + run result.json + claim-store trace",
    "conditions": {"A": a, "B": b},
    "delta_b_minus_a": {
        "wall_seconds": round((b["wall_seconds"] or 0) - (a["wall_seconds"] or 0), 3),
        "model_wait_seconds": round((b["model_wait_seconds"] or 0) - (a["model_wait_seconds"] or 0), 3),
        "model_steps": (b["model_steps"] or 0) - (a["model_steps"] or 0),
        "model_requests": (b["turns"] or 0) - (a["turns"] or 0),
        "tool_calls": (b["tool_calls"] or 0) - (a["tool_calls"] or 0),
        "input_tokens": (b["input_tokens"] or 0) - (a["input_tokens"] or 0),
        "output_tokens": (b["output_tokens"] or 0) - (a["output_tokens"] or 0),
        "cache_read_tokens": (b["cache_read_tokens"] or 0) - (a["cache_read_tokens"] or 0),
        "total_tokens": (b["total_tokens"] or 0) - (a["total_tokens"] or 0),
        "proxy_cost_cny": round((b["proxy_cost_cny"] or 0) - (a["proxy_cost_cny"] or 0), 6),
        "cpu_total_seconds": round((b["cpu_total_seconds"] or 0) - (a["cpu_total_seconds"] or 0), 3),
        "peak_rss_mb": round((b["peak_rss_mb"] or 0) - (a["peak_rss_mb"] or 0), 3),
        "image_attachments": (b["image_attachment_count"] or 0) - (a["image_attachment_count"] or 0),
        "unique_image_attachments": (b["unique_image_attachments"] or 0) - (a["unique_image_attachments"] or 0),
        "evidence_ids_delivered": (b["evidence_ids_delivered"] or 0) - (a["evidence_ids_delivered"] or 0),
    },
    "claim_tool_specific": {
        "calls": len(B["claim_calls"]),
        "by_tool": dict(Counter(call["tool"] for call in B["claim_calls"])),
        "latency_by_operation": latency_by_op,
        "response_chars_total": claim_response_chars,
        "vision_response_chars_total": vision_response_chars,
        "store_journal_bytes": B["claim_store"]["journal_bytes"],
        "store_journal_files": B["claim_store"]["files"],
        "claims_stored": len(B["claim_store"]["claims"]),
        "versions_stored": sum(len(r["versions"]) for r in B["claim_store"]["claims"]),
        "latency_union_seconds": b["claim_tool_union_seconds"],
        "latency_cumulative_seconds": b["claim_tool_cumulative_seconds"],
    },
    "context_overhead": {
        "prompt_bytes_A": LOCK["conditions"]["A"]["prompt_bytes"],
        "prompt_bytes_B": LOCK["conditions"]["B"]["prompt_bytes"],
        "protocol_addendum_bytes": LOCK["conditions"]["B"]["addendum_bytes"],
        "claim_tool_schema_bytes": claim_tool_schema_bytes,
        "model_facing_schema_delta_bytes": schema_delta_bytes,
        "tokens_for_addendum_or_schema": "not separately measurable on this route; only the host-reported input token totals are used",
    },
    "turn_count_question": {
        "question": "do the added claim calls raise the model turn count enough to cancel any reuse benefit?",
        "model_steps_A": a["model_steps"],
        "model_steps_B": b["model_steps"],
        "tool_calls_A": a["tool_calls"],
        "tool_calls_B": b["tool_calls"],
        "interpretation_rule": (
            "n = 1 per condition. Any difference here is a descriptive observation about these two runs, not an "
            "estimate of an effect. A single faster or slower run is not evidence that the mechanism works."
        ),
    },
    "separations_required_by_spec": {
        "claim_write_seconds": b["claim_tool_union_seconds"],
        "claim_query_get_seconds_separate": {
            op: row["total_ms"] / 1000 for op, row in latency_by_op.items() if op in ("query", "get", "dependencies", "revise")
        },
        "vision_tool_seconds_separate": b["vision_tool_union_seconds"],
        "note": (
            "Claim-tool time is reported separately from vision-tool time everywhere. The engine is fast; the "
            "real cost of the mechanism is model turns and tokens, not store latency."
        ),
    },
    "budget": {
        "authorised_free_quota_only": True,
        "paid_api_calls": False,
        "total_peak_proxy_cny": round((a["proxy_cost_cny"] or 0) + (b["proxy_cost_cny"] or 0), 6),
        "actual_billed": "unknown",
        "pricing_usd_per_1m_tokens": LOCK["environment"]["pricing_usd_per_1m_tokens"],
        "fx_cny_per_usd": LOCK["environment"]["fx_cny_per_usd"],
    },
    "limitations": [
        "n = 1 per condition; all performance statements are descriptive only.",
        "proxy cost is a peak estimate from host-reported tokens, not a bill.",
        "tool latency is measured from host receipt timestamps, which include scheduling, not pure compute.",
        "reasoning tokens are not exposed on this route, so no reasoning-cost split can be reported.",
    ],
}
(ROOT / "PERFORMANCE_BREAKDOWN.json").write_text(
    json.dumps(breakdown, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# ---------------------------------------------------------------- reasoning manifest
import sys

sys.path.insert(0, str(Path("<local-path>")))
import bm02_runner as runner  # noqa: E402

manifest = {
    "study": "ECR-03",
    "route": LOCK["environment"]["route"],
    "recorded_rule": (
        "Only reasoning content and reasoning tokens that the normal interface actually provides are recorded. "
        "Nothing is reconstructed from output length or wall time."
    ),
    "availability": {},
    "event_types_observed": {},
    "reasoning_content_blocks": {},
    "conclusion": "unavailable",
}
any_reasoning_text = False
for condition, run_id in (("A", "T09_real_bottle_flip__A__R1"), ("B", "T09_real_bottle_flip__B__R1")):
    rows, _ = runner.read_committed(ROOT / "runs" / run_id / "sdk-receipts.jsonl")
    types = Counter()
    reasoning_blocks = 0
    reasoning_text_chars = 0
    reasoning_fields = []
    for row in rows:
        notification = row.get("notification") or {}
        if notification.get("method") != "session.event":
            continue
        event = notification["params"]["event"]
        kind = event.get("type")
        types[kind] += 1
        data = event.get("data") or {}
        if kind == "assistant/message":
            for block in (data.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "reasoning":
                    reasoning_blocks += 1
                    reasoning_text_chars += len(block.get("text") or "")
        for key in data:
            if "reason" in key.lower():
                reasoning_fields.append(key)
    manifest["event_types_observed"][condition] = dict(types)
    manifest["reasoning_content_blocks"][condition] = {
        "blocks": reasoning_blocks,
        "text_chars": reasoning_text_chars,
        "note": "the host emits a reasoning block marker but no text payload on this route",
    }
    manifest["availability"][condition] = {
        "reasoning_events": sum(count for kind, count in types.items() if "reason" in kind.lower()),
        "reasoning_token_fields": [],
        "reasoning_text": "unavailable",
        "evidence": (
            f"{reasoning_blocks} reasoning content block(s) observed, all with empty text; "
            "no event type carrying reasoning content or reasoning tokens was observed"
        ),
    }
    any_reasoning_text = any_reasoning_text or reasoning_text_chars > 0

manifest["availability"]["any_reasoning_text"] = any_reasoning_text
manifest["conclusion"] = "available" if any_reasoning_text else "unavailable"
manifest["consequence"] = (
    "CoT classification categories from §11 cannot be filled from reasoning content. Behaviour is reconstructed "
    "from the claim ledger, real tool timestamps, the vision-call sequence, read records and explicit dependency "
    "edges, and is labelled as behavioural evidence rather than internal reasoning."
)
(ROOT / "REASONING_TRACE_MANIFEST.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

print(json.dumps({
    "A": {k: a[k] for k in ("wall_seconds", "model_wait_seconds", "model_steps", "tool_calls", "input_tokens", "output_tokens", "total_tokens", "proxy_cost_cny")},
    "B": {k: b[k] for k in ("wall_seconds", "model_wait_seconds", "model_steps", "tool_calls", "input_tokens", "output_tokens", "total_tokens", "proxy_cost_cny")},
    "claim_calls": len(B["claim_calls"]),
    "reasoning": manifest["conclusion"],
}, ensure_ascii=False, indent=2))
