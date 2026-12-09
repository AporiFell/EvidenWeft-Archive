"""Re-derive a run's `result.json` from its existing receipts. Zero model calls.

Used for runs whose observation finished on the wire but whose
`result.json` was written by an older/buggy classifier. It never contacts a
provider, never re-runs an observation, and refuses to touch a run directory
that does not already contain a dispatch + receipts.

The recomputed record is written to `result.recomputed.json` first and only
promoted to `result.json` when `--promote` is passed; the original is kept as
`result.original.json` for auditability.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402
from bm02_receipts import read_committed  # noqa: E402


def recompute(run_dir: Path) -> dict:
    dispatch = json.loads((run_dir / "dispatch.json").read_text(encoding="utf-8"))
    rows, torn = read_committed(run_dir / "sdk-receipts.jsonl")
    events = [
        row["notification"]["params"]["event"]
        for row in rows
        if row.get("notification", {}).get("method") == "session.event"
    ]
    parsed = runner.parse_events(events)
    condition = dispatch["condition"]
    timing = runner.compute_timing(rows, events, condition)

    headers = [
        {key: (event.get("data", {}).get("config") or {}).get(key) for key in runner.ROUTE}
        for event in events
        if event.get("type") == "request/header"
    ]
    route_ok = (
        parsed["route_verified"]
        and bool(headers)
        and all(cfg == runner.ROUTE for cfg in headers)
        and all(
            row.get("provider") == runner.ROUTE["provider"]
            and row.get("model") == runner.ROUTE["model"]
            for row in parsed["provider_context"]
        )
    )

    turn_end = parsed["turn_end_reason"]
    if isinstance(turn_end, dict):
        stop = {"kind": turn_end.get("kind"), "detail": turn_end}
    else:
        stop = {"kind": turn_end}

    # A run is complete only if the host said so AND the wire shows a real
    # answer AND the route was the locked one AND nothing was torn.
    completed = (
        isinstance(stop, dict)
        and stop.get("kind") == "completed"
        and route_ok
        and bool(parsed["final_answer_text"].strip())
        and len(torn) == 0
    )

    usage = parsed["usage"]
    peak_usd = float(runner.cost_usd(usage))
    wall = round(float(rows[-1]["elapsed_seconds"]), 3) if rows else 0.0

    result_path = run_dir / "result.json"
    # A run that was killed before its result.json was written still has a full
    # wire record; rebuild the base from the dispatch record instead of failing.
    if result_path.exists():
        record = dict(json.loads(result_path.read_text(encoding="utf-8")))
    else:
        record = {
            "run_id": dispatch.get("run_id"),
            "task_id": dispatch.get("task_id"),
            "condition": condition,
            "round": dispatch.get("round"),
            "session_id": dispatch.get("session_id"),
            "started_at": dispatch.get("started_at"),
            "product_label": runner.profile_mod.PRODUCTS[condition]["label"],
            "product_version": runner.profile_mod.PRODUCTS[condition]["version"],
            "media": dispatch.get("media"),
            "media_sha256": dispatch.get("media_sha256"),
            "media_duration_s": runner.MEDIA_DURATION_S,
            "route": runner.ROUTE,
            "prompt_text": None,
            "prompt_sha256": None,
            "recovered_from_dispatch": True,
        }
    record.update(
        {
            "state": "completed" if completed else "incomplete",
            "stop": stop,
            "turn_end_reason": turn_end,
            "route_verified": route_ok,
            "observed_configs": parsed["observed_configs"],
            "provider_context": parsed["provider_context"],
            "usage": usage,
            "peak_proxy_usd": peak_usd,
            "peak_proxy_cny": round(peak_usd * 7.5, 6),
            "answer": parsed["final_answer_text"],
            "public_intermediate": parsed["public_intermediate"],
            "calls": [
                {
                    "event_index": c["event_index"],
                    "name": c["name"],
                    "arguments": c["arguments"],
                }
                for c in parsed["calls"]
            ],
            "tool_results": parsed["tool_results"],
            "images": parsed["images"],
            "image_attachment_count": len(parsed["images"]),
            "unique_image_attachments": parsed["unique_image_attachments"],
            "duplicate_image_attachments": parsed["duplicate_image_attachments"],
            "tool_calls": len(parsed["calls"]),
            "tool_errors": sum(1 for r in parsed["tool_results"] if r["is_error"]),
            "events": parsed["events"],
            "journal_lines": len(rows),
            "journal_torn_bytes": len(torn),
            "wall_seconds": wall,
            "rtf": round(wall / runner.MEDIA_DURATION_S, 3),
            "recomputed_from_receipts": True,
            "recomputed_at": runner.now_iso(),
        }
    )
    record.update(timing)
    record["actual_computation_coverage"] = (
        runner.compute_visureach_scope(run_dir) if condition == "C" else None
    )
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_ids", nargs="+", help="run ids under runs/")
    parser.add_argument("--promote", action="store_true", help="replace result.json after backup")
    args = parser.parse_args()

    for run_id in args.run_ids:
        run_dir = runner.RUNS_ROOT / run_id
        if not (run_dir / "dispatch.json").exists():
            raise SystemExit(f"{run_id}: no dispatch.json")
        if not (run_dir / "sdk-receipts.jsonl").exists():
            raise SystemExit(f"{run_id}: no receipts")
        record = recompute(run_dir)
        out = run_dir / "result.recomputed.json"
        runner.write_atomic(out, record)
        print(
            f"{run_id}: state={record['state']} stop={record['stop']} "
            f"calls={record['tool_calls']} imgs={record['image_attachment_count']} "
            f"wall={record['wall_seconds']}s cny={record['peak_proxy_cny']:.4f}"
        )
        if args.promote:
            result_path = run_dir / "result.json"
            if result_path.exists():
                shutil.copy2(result_path, run_dir / "result.original.json")
            result_path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            runner.update_index_entry(
                run_id,
                status="completed" if record["state"] == "completed" else "failed",
                state=record["state"],
                stop=record["stop"],
                wall_seconds=record["wall_seconds"],
                peak_proxy_cny=record["peak_proxy_cny"],
                tool_calls=record["tool_calls"],
                image_attachment_count=record["image_attachment_count"],
                session_id=record["session_id"],
                result_path=str(result_path),
                receipts_path=str(run_dir / "sdk-receipts.jsonl"),
                failure_reason=None
                if record["state"] == "completed"
                else str(record["stop"]),
            )
            print(f"  promoted -> {result_path}")


if __name__ == "__main__":
    main()
