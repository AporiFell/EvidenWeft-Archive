"""Reclassify the three ECR-01 quota-truncated attempts.

The runner recorded them as `failed`, which conflates a technical interruption
with a product failure. ECR-01's protocol requires attribution, so they are
rewritten as invalidated attempts with an explicit external-service class. The
completed runs and their data are untouched.

Classification used:
  ACCOUNT_QUOTA -> external_service_interruption
      The provider returned 402 Insufficient Balance. Nothing about the product,
      the prompt or the harness caused it, and no model judgment was involved.

Two of the three truncated attempts carry no answer and no usable observation,
so they are invalid attempts, not partial observations. A/R2 does carry 12 tool
calls and 39 delivered images but no answer text: it is retained as an
incomplete attempt and explicitly NOT counted as a valid run, because an
unanswered observation cannot be scored.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"<LOCAL_WORKSPACE>")
INDEX = ROOT / "RUN_INDEX.json"


def main() -> None:
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    plan = idx["plan"]
    completed, invalid = [], []
    for e in plan:
        rid = e["run_id"]
        result_path = ROOT / "runs" / rid / "result.json"
        if not result_path.exists():
            continue
        r = json.loads(result_path.read_text(encoding="utf-8"))
        stop = r.get("stop") or {}
        detail = (stop.get("detail") or {}) if isinstance(stop, dict) else {}
        err = (detail.get("error") or {}) if isinstance(detail, dict) else {}
        code = err.get("code", "")
        has_answer = bool((r.get("answer") or "").strip())

        if r["state"] == "completed" and has_answer:
            e["status"] = "completed"
            completed.append(rid)
            continue

        if code == "ACCOUNT_QUOTA":
            e["attribution"] = "external_service_interruption"
            e["attribution_detail"] = (
                "provider returned 402 Insufficient Balance; not a product, prompt or harness fault")
            e["invalid_reason"] = (
                "quota_exhausted_before_answer" if not has_answer
                else "quota_exhausted_after_partial_observation")
            e["status"] = "invalidated"
            e["failure_reason"] = None
            invalid.append({
                "run_id": rid,
                "attempt": 1,
                "attribution": "external_service_interruption",
                "provider_code": code,
                "provider_status": err.get("status"),
                "tool_calls_before_interruption": r.get("tool_calls"),
                "images_before_interruption": r.get("image_attachment_count"),
                "wall_seconds": r.get("wall_seconds"),
                "peak_proxy_cny": r.get("peak_proxy_cny"),
                "answer_produced": has_answer,
                "preserved": True,
                "note": ("partial observation kept for audit; not scored because no final answer exists"
                         if not has_answer else "kept; scored elsewhere"),
            })
        else:
            e["status"] = "failed"
            e["attribution"] = "unclassified"
            invalid.append({"run_id": rid, "attempt": 1, "attribution": "unclassified"})

    existing = {x["run_id"] for x in idx.get("invalidated_attempts", [])}
    idx["invalidated_attempts"] = idx.get("invalidated_attempts", []) + [
        x for x in invalid if x["run_id"] not in existing]

    idx["counts"] = {
        "completed": len(completed),
        "invalidated": len(idx["invalidated_attempts"]),
        "not_started": sum(1 for e in plan if e.get("status") in ("not_started", None)),
    }
    idx["completed_count"] = len(completed)
    idx["failed_count"] = len(idx["invalidated_attempts"])
    total = 0.0
    for e in plan:
        rp = ROOT / "runs" / e["run_id"] / "result.json"
        if rp.exists():
            total += float(json.loads(rp.read_text(encoding="utf-8")).get("peak_proxy_cny") or 0)
    idx["total_peak_proxy_cny"] = round(total, 6)
    idx["stop_reason"] = (
        "ACCOUNT_QUOTA exhausted after 3 completed runs. Formal observation stopped per the "
        "protocol's cost-authorisation rule. The study is archived at 3/6 with an explicit "
        "INCONCLUSIVE classification rather than being re-run on unauthorised paid capacity.")

    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                     encoding="utf-8", newline="\n")
    print(f"completed: {len(completed)} -> {completed}")
    print(f"invalidated: {len(idx['invalidated_attempts'])}")
    for x in idx["invalidated_attempts"]:
        print(f"  {x['run_id']:34s} {x.get('attribution')} "
              f"calls={x.get('tool_calls_before_interruption')} "
              f"imgs={x.get('images_before_interruption')} answer={x.get('answer_produced')}")
    print(f"total proxy CNY: {idx['total_peak_proxy_cny']}")


if __name__ == "__main__":
    main()
