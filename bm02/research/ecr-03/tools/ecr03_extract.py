"""Extract ECR-03 evidence from the two real runs.

Deterministic post-processing only: no model calls, no re-scoring of any historical
benchmark. Reads each run's own receipts/result and the claim store's journals and
produces `evaluation/EXTRACT.json`, which every other evaluation deliverable is then
built from (so numbers are never retyped by hand).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path("<local-path>")
sys.path.insert(0, str(Path("<local-path>")))

import bm02_runner as runner  # noqa: E402

RUN_IDS = {"A": "T09_real_bottle_flip__A__R1", "B": "T09_real_bottle_flip__B__R1"}
CLAIM_TOOLS = {"claim_commit", "claim_query", "claim_get", "claim_revise", "claim_dependencies"}


def read_receipts(run_dir: Path) -> list[dict]:
    rows, _torn = runner.read_committed(run_dir / "sdk-receipts.jsonl")
    return rows


def event_rows(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        notification = row.get("notification") or {}
        if notification.get("method") != "session.event":
            continue
        event = notification["params"]["event"]
        out.append({
            "idx": len(out),
            "type": event.get("type"),
            "seq": event.get("seq"),
            "time_ms": event.get("time"),
            "elapsed": float(row.get("elapsed_seconds") or 0.0),
            "data": event.get("data") or {},
        })
    return out


def tool_timeline(events: list[dict]) -> list[dict]:
    """Match tool/call to tool/result by callId; keep both ends and the payload."""
    open_calls: dict[str, dict] = {}
    timeline = []
    for event in events:
        kind = event["type"]
        data = event["data"]
        if kind == "tool/call":
            call_id = str(data.get("callId") or "")
            entry = {
                "call_id": call_id,
                "name": data.get("name"),
                "arguments": data.get("arguments"),
                "call_event_index": event["idx"],
                "call_elapsed_s": event["elapsed"],
            }
            open_calls[call_id] = entry
            timeline.append(entry)
        elif kind == "tool/result":
            message = data.get("message") or {}
            call_id = str(data.get("callId") or message.get("toolCallId") or "")
            entry = open_calls.pop(call_id, None)
            if entry is None:
                continue
            blocks = message.get("content") or []
            text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
            entry["result_elapsed_s"] = event["elapsed"]
            entry["duration_s"] = round(event["elapsed"] - entry["call_elapsed_s"], 3)
            entry["is_error"] = bool(message.get("isError") or data.get("error"))
            entry["result_text"] = text
            entry["result_chars"] = len(text)
            entry["image_blocks"] = sum(1 for b in blocks if isinstance(b, dict) and b.get("type") == "image")
            entry["result_event_index"] = event["idx"]
    return [row for row in timeline if "result_elapsed_s" in row]


def union_seconds(intervals: list[tuple[float, float]]) -> float:
    if not intervals:
        return 0.0
    ordered = sorted(intervals)
    total = 0.0
    current_start, current_end = ordered[0]
    for start, end in ordered[1:]:
        if start > current_end:
            total += current_end - current_start
            current_start, current_end = start, end
        else:
            current_end = max(current_end, end)
    total += current_end - current_start
    return round(total, 3)


def evidence_events(timeline: list[dict]) -> list[dict]:
    """Evidence ids appearing in tool results, in the order the model could see them."""
    pattern = re.compile(r"(ev-[0-9a-f]{8,}|derived-[0-9a-f-]{8,}|pack-[0-9a-f-]{8,})")
    seen: dict[str, dict] = {}
    out = []
    for row in timeline:
        text = row.get("result_text") or ""
        for match in pattern.finditer(text):
            evidence_id = match.group(1)
            if evidence_id in seen:
                continue
            seen[evidence_id] = True
            pts_match = re.search(r"pts=(\d+)", text[max(0, match.start() - 120):match.start() + 200])
            out.append({
                "evidence_id": evidence_id,
                "via_tool": row["name"],
                "at_elapsed_s": row["result_elapsed_s"],
                "nearby_pts": int(pts_match.group(1)) if pts_match else None,
            })
    return out


def claim_calls(timeline: list[dict]) -> list[dict]:
    out = []
    for row in timeline:
        if row["name"] not in CLAIM_TOOLS:
            continue
        parsed_value = None
        try:
            parsed_value = json.loads(row.get("result_text") or "")
        except (ValueError, TypeError):
            parsed_value = None
        try:
            arguments = json.loads(row.get("arguments") or "{}")
        except (ValueError, TypeError):
            arguments = {}
        out.append({
            "call_id": row["call_id"],
            "tool": row["name"],
            "arguments": arguments,
            "value": parsed_value,
            "is_error": row["is_error"],
            "at_elapsed_s": row["call_elapsed_s"],
            "duration_s": row["duration_s"],
            "result_chars": row["result_chars"],
            "call_event_index": row["call_event_index"],
            "result_event_index": row["result_event_index"],
        })
    return out


def assistant_messages(events: list[dict]) -> list[dict]:
    out = []
    for event in events:
        if event["type"] != "assistant/message":
            continue
        message = event["data"].get("message") or {}
        blocks = message.get("content") or []
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        tool_calls = [b.get("name") for b in blocks if isinstance(b, dict) and b.get("type") == "tool-call"]
        reasoning_blocks = [b for b in blocks if isinstance(b, dict) and b.get("type") == "reasoning"]
        out.append({
            "event_index": event["idx"],
            "turn": event["data"].get("turn"),
            "step": event["data"].get("step"),
            "elapsed_s": event["elapsed"],
            "text_chars": len(text),
            "text": text,
            "tool_calls": tool_calls,
            "usage": event["data"].get("usage") or {},
            "reasoning_blocks": len(reasoning_blocks),
            "reasoning_block_text_chars": sum(
                len(b.get("text") or "") for b in reasoning_blocks if isinstance(b, dict)
            ),
        })
    return out


def final_answer_index(messages: list[dict]) -> int | None:
    """Index of the last assistant message that carries answer text and no tool call."""
    for message in reversed(messages):
        if message["text_chars"] > 0 and not message["tool_calls"]:
            return message["event_index"]
    return None


def cumulative_usage_at(events: list[dict], index: int) -> dict:
    total = {"inputTokens": 0, "outputTokens": 0, "cacheReadTokens": 0, "cacheWriteTokens": 0, "totalTokens": 0}
    for event in events:
        if event["idx"] > index or event["type"] != "assistant/message":
            continue
        for key, value in (event["data"].get("usage") or {}).items():
            if isinstance(value, int) and not isinstance(value, bool):
                total[key] = total.get(key, 0) + value
    return total


def cost_cny(usage: dict) -> float:
    return round(float(runner.cost_usd(usage)) * float(runner.CNY_PER_USD), 6)


def load_claim_store(run_dir: Path) -> dict:
    store_dir = run_dir / "claim-store"
    if not store_dir.exists():
        return {"present": False, "sessions": [], "claims": [], "events": [], "trace": [], "edges": []}
    sessions = []
    claims: dict[str, dict] = {}
    events: list[dict] = []
    edges: list[dict] = []
    trace: list[dict] = []
    for journal in sorted(store_dir.glob("claims-*.jsonl")):
        session_key = journal.name[len("claims-"):-len(".jsonl")]
        sessions.append(session_key)
        for line in journal.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            event = json.loads(line)
            events.append({"session_key": session_key, **event})
            if event["op"] in ("commit", "revise"):
                snapshot = event["snapshot"]
                record = claims.setdefault(snapshot["claim_id"], {
                    "claim_id": snapshot["claim_id"],
                    "session_key": session_key,
                    "versions": [],
                })
                record["versions"].append(snapshot)
                record["current"] = snapshot
                for dep in snapshot.get("context_support") or []:
                    key = (dep["claim_id"], snapshot["claim_id"], dep.get("relation"))
                    existing = next((row for row in edges if (row["upstream"], row["downstream"], row["relation"]) == key), None)
                    if existing is None:
                        edges.append({
                            "upstream": dep["claim_id"],
                            "downstream": snapshot["claim_id"],
                            "relation": dep.get("relation"),
                            "recorded_in_versions": [snapshot["version_id"]],
                        })
                    elif snapshot["version_id"] not in existing["recorded_in_versions"]:
                        existing["recorded_in_versions"].append(snapshot["version_id"])
            elif event["op"] == "invalidate":
                for claim_id in event["claim_ids"]:
                    claims.setdefault(claim_id, {"claim_id": claim_id, "versions": [], "session_key": session_key})
                    claims[claim_id].setdefault("invalidations", []).append({
                        "invalidated_by": event["invalidated_by"],
                        "reason": event["reason"],
                        "at": event["at"],
                    })
    for journal in sorted(store_dir.glob("trace-*.jsonl")):
        for line in journal.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                trace.append(json.loads(line))
    return {
        "present": True,
        "sessions": sessions,
        "claims": list(claims.values()),
        "events": events,
        "trace": trace,
        "edges": edges,
        "journal_bytes": sum(p.stat().st_size for p in store_dir.glob("*.jsonl")),
        "files": sorted(p.name for p in store_dir.glob("*")),
    }


def extract_run(condition: str) -> dict:
    run_id = RUN_IDS[condition]
    run_dir = ROOT / "runs" / run_id
    result = runner.read_json(run_dir / "result.json")
    rows = read_receipts(run_dir)
    events = event_rows(rows)
    timeline = tool_timeline(events)
    messages = assistant_messages(events)
    answer_index = final_answer_index(messages)
    store = load_claim_store(run_dir)
    evidence = evidence_events(timeline)
    calls = claim_calls(timeline)

    vision_calls = [row for row in timeline if row["name"] not in CLAIM_TOOLS]
    store_calls = [row for row in timeline if row["name"] in CLAIM_TOOLS]

    # Per-claim-commit snapshot: what evidence and budget existed at that moment.
    commits = []
    for call in calls:
        if call["tool"] != "claim_commit":
            continue
        value = call["value"] or {}
        accepted = [item.get("claim_id") for item in (value.get("accepted") or [])]
        before = [e for e in evidence if e["at_elapsed_s"] <= call["at_elapsed_s"]]
        usage = cumulative_usage_at(events, call["call_event_index"])
        commits.append({
            "call_id": call["call_id"],
            "at_elapsed_s": call["at_elapsed_s"],
            "before_final_answer": answer_index is None or call["call_event_index"] < answer_index,
            "accepted_claim_ids": accepted,
            "rejected": value.get("rejected") or [],
            "conflicts": value.get("conflicts") or [],
            "warnings": value.get("warnings") or [],
            "evidence_ids_already_obtained": len(before),
            "cumulative_usage_at_commit": usage,
            "cumulative_proxy_cny_at_commit": cost_cny(usage),
        })

    # Claim references: reads and citations.
    reads: dict[str, list[dict]] = {}
    for call in calls:
        value = call["value"] or {}
        ids = []
        if call["tool"] == "claim_get":
            ids = [c.get("claim_id") for c in (value.get("claims") or [])]
        elif call["tool"] == "claim_query":
            ids = [m.get("claim_id") for m in (value.get("matches") or [])]
        elif call["tool"] == "claim_dependencies":
            ids = [value.get("claim_id")] + [u.get("claim_id") for u in (value.get("upstream") or [])] \
                + [d for d in (value.get("downstream") or [])]
        for claim_id in ids:
            if claim_id:
                reads.setdefault(claim_id, []).append({
                    "tool": call["tool"],
                    "at_elapsed_s": call["at_elapsed_s"],
                    "event_index": call["call_event_index"],
                })

    citations: dict[str, list[dict]] = {}
    for call in calls:
        if call["tool"] != "claim_commit":
            continue
        for raw_claim in (call["arguments"].get("claims") or []):
            for dep in (raw_claim.get("context_support") or []):
                claim_id = dep.get("claim_id") if isinstance(dep, dict) else dep
                if claim_id:
                    citations.setdefault(claim_id, []).append({
                        "kind": "context_support",
                        "in_call": call["call_id"],
                        "at_elapsed_s": call["at_elapsed_s"],
                        "relation": dep.get("relation") if isinstance(dep, dict) else None,
                    })
    answer_text = result.get("answer") or ""
    for record in store["claims"]:
        if record["claim_id"] in answer_text:
            citations.setdefault(record["claim_id"], []).append({
                "kind": "final_answer_mention",
                "at_elapsed_s": None,
                "relation": None,
            })

    first_commit = next((c for c in commits), None)
    later_vision = []
    if first_commit is not None:
        later_vision = [
            {"tool": row["name"], "at_elapsed_s": row["call_elapsed_s"]}
            for row in vision_calls
            if row["call_elapsed_s"] > first_commit["at_elapsed_s"]
        ]

    public_text = [m for m in messages if m["text_chars"] > 0]
    intermediate_public = [
        {"elapsed_s": m["elapsed_s"], "chars": m["text_chars"]}
        for m in public_text
        if answer_index is None or m["event_index"] < answer_index
    ]

    return {
        "condition": condition,
        "run_id": run_id,
        "state": result.get("state"),
        "stop": result.get("stop"),
        "route_verified": result.get("route_verified"),
        "started_at": result.get("started_at"),
        "finished_at": result.get("finished_at"),
        "wall_seconds": result.get("wall_seconds"),
        "prompt_sha256": result.get("prompt_sha256"),
        "prompt_text": result.get("prompt_text"),
        "usage": result.get("usage"),
        "peak_proxy_cny": result.get("peak_proxy_cny"),
        "model_steps": result.get("model_steps"),
        "model_wait_seconds": result.get("model_wait_seconds"),
        "tool_execution_seconds": result.get("tool_execution_seconds"),
        "tool_calls": result.get("tool_calls"),
        "tool_errors": result.get("tool_errors"),
        "image_attachment_count": result.get("image_attachment_count"),
        "unique_image_attachments": result.get("unique_image_attachments"),
        "resources": result.get("resources"),
        "answer": answer_text,
        "answer_chars": len(answer_text),
        "answer_event_index": answer_index,
        "public_intermediate": result.get("public_intermediate"),
        "intermediate_assistant_messages": intermediate_public,
        "messages": [{k: v for k, v in m.items() if k != "text"} for m in messages],
        "turns": max((m["turn"] or 0) for m in messages) if messages else 0,
        "tool_timeline": [
            {k: row[k] for k in ("name", "call_id", "call_elapsed_s", "result_elapsed_s", "duration_s",
                                 "is_error", "result_chars", "image_blocks", "result_event_index")}
            for row in timeline
        ],
        "vision_calls": [
            {"name": row["name"], "at_elapsed_s": row["call_elapsed_s"], "duration_s": row["duration_s"],
             "is_error": row["is_error"], "result_chars": row["result_chars"]}
            for row in vision_calls
        ],
        "claim_calls": calls,
        "commits": commits,
        "first_commit": first_commit,
        "evidence": evidence,
        "claim_reads": reads,
        "claim_citations": citations,
        "vision_calls_after_first_commit": later_vision,
        "claim_store": store,
        "timing": {
            "vision_tool_union_s": union_seconds(
                [(r["call_elapsed_s"], r["result_elapsed_s"]) for r in vision_calls]
            ),
            "vision_tool_cumulative_s": round(sum(r["duration_s"] for r in vision_calls), 3),
            "claim_tool_union_s": union_seconds(
                [(r["call_elapsed_s"], r["result_elapsed_s"]) for r in store_calls]
            ),
            "claim_tool_cumulative_s": round(sum(r["duration_s"] for r in store_calls), 3),
            "all_tool_union_s": union_seconds(
                [(r["call_elapsed_s"], r["result_elapsed_s"]) for r in timeline]
            ),
        },
    }


def main() -> None:
    extract = {"generated_at": runner.now_iso(), "runs": {}}
    for condition in ("A", "B"):
        run_dir = ROOT / "runs" / RUN_IDS[condition]
        if not (run_dir / "result.json").exists():
            raise SystemExit(f"missing result for {condition}: {run_dir}")
        extract["runs"][condition] = extract_run(condition)
    out = ROOT / "evaluation" / "EXTRACT.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(extract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for condition, run in extract["runs"].items():
        print(
            f"{condition}: state={run['state']} wall={run['wall_seconds']}s "
            f"tools={run['tool_calls']} claim_calls={len(run['claim_calls'])} "
            f"commits={len(run['commits'])} claims={len(run['claim_store']['claims'])} "
            f"cny={run['peak_proxy_cny']:.4f} steps={run['model_steps']}"
        )
    print(f"-> {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
