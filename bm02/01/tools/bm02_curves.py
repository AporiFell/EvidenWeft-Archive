"""Compute real contemporaneous understanding curves from the receipt journals.

This is the only legitimate way to build AUBT/AUBC under the frozen protocol:
the understanding value at a checkpoint must come from *what the assistant had
actually written down at that moment*, using only the images *actually delivered
before that moment*. Nothing is interpolated from the final answer.

Timeline construction per run
-----------------------------
Iterate the fsync'd `sdk-receipts.jsonl` records in order. For each record:

* `tool/result` with image blocks   -> extend the delivered-timestamp set
* `assistant/message` with non-empty text -> a checkpoint: score that text
  against the task's verifiable facts, using the timestamps delivered so far,
  and read the cumulative token usage from the event payload.
* `assistant/message` usage         -> cumulative cost

The final assistant text is the *endpoint*; earlier texts are true intermediate
checkpoints. A run with no intermediate text is `endpoint_only` and gets no
curve, exactly as the protocol requires.
"""
from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_coverage as coverage  # noqa: E402
import bm02_evaluate as evaluate  # noqa: E402
import bm02_runner as runner  # noqa: E402
from bm02_receipts import read_committed  # noqa: E402

T_REF_S = 900.0
B_REF_CNY = 1.00


def understanding_at(answer_text: str, task_id: str, stamps_ms: set[int], total_ms: int) -> float:
    """Supported-fact coverage of one text, given what had been delivered so far."""
    spec = evaluate.SCORERS[task_id]
    sealed = evaluate.load_sealed()["tasks"][task_id]
    supported = 0
    total = 0
    for fact in sealed["verifiable_facts"]:
        scorer = spec["facts"].get(fact["id"])
        if scorer is None:
            continue
        total += 1
        verdict = scorer(answer_text, stamps_ms)
        lo, hi = fact["evidence_pts_range"]
        cover = coverage.coverage(stamps_ms, lo, hi, total_ms)
        if verdict["passed"] and cover["covered"]:
            supported += 1
    return round(supported / total, 6) if total else 0.0


def build_curve(run_id: str, task_id: str) -> dict:
    run_dir = runner.RUNS_ROOT / run_id
    receipts = run_dir / "sdk-receipts.jsonl"
    rows, torn = read_committed(receipts)
    total_ms = 24_000

    stamps: set[int] = set()
    cumulative_usage: dict[str, int] = {}
    checkpoints: list[dict] = []
    texts: list[dict] = []

    for row in rows:
        notification = row.get("notification") or {}
        if notification.get("method") != "session.event":
            continue
        elapsed = float(row.get("elapsed_seconds") or 0.0)
        event = notification["params"]["event"]
        kind = event.get("type")
        data = event.get("data") or {}

        if kind == "tool/result":
            message = data.get("message") or {}
            blocks = message.get("content") or []
            if any(b.get("type") == "image" for b in blocks):
                text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
                stamps |= coverage.timestamps_from_text(text)

        elif kind == "assistant/message":
            message = data.get("message") or {}
            usage = data.get("usage") or message.get("usage") or {}
            for key, value in usage.items():
                if isinstance(value, int) and not isinstance(value, bool):
                    cumulative_usage[key] = cumulative_usage.get(key, 0) + value
            blocks = message.get("content") or []
            body = "\n".join(
                b.get("text", "") for b in blocks if b.get("type") == "text"
            ).strip()
            if body:
                cost_cny = float(
                    runner.cost_usd(cumulative_usage) * runner.CNY_PER_USD
                )
                texts.append(
                    {
                        "elapsed_s": round(elapsed, 3),
                        "cost_cny": round(cost_cny, 6),
                        "text": body,
                        "stamps_so_far": set(stamps),
                    }
                )

    endpoint_only = len(texts) <= 1
    intermediate_texts = texts[:-1] if texts else []
    if len(intermediate_texts) < 1:
        return {
            "run_id": run_id,
            "task_id": task_id,
            "process_observability": {
                "level": "endpoint_only" if texts else "incomplete",
                "contemporaneous_checkpoints": 0,
                "curve_integrable": False,
                "unavailable_reason": "endpoint_only_no_intermediate",
            },
            "aubt_900s": None,
            "aubc_1cny": None,
            "checkpoints": [],
            "journal_torn_bytes": len(torn),
        }

    # Score every text against what had been delivered at that instant.
    checkpoints = []
    for record in texts:
        value = understanding_at(
            record["text"], task_id, record["stamps_so_far"], total_ms
        )
        checkpoints.append(
            {
                "elapsed_s": record["elapsed_s"],
                "cost_cny": record["cost_cny"],
                "understanding": value,
                "is_endpoint": record is texts[-1],
            }
        )
    # Deduplicate consecutive identical states only for display; the integral
    # keeps the full step function.
    level = "sparse_contemporaneous_checkpoints"
    if len(intermediate_texts) >= 4:
        level = "dense_contemporaneous_checkpoints"

    wall = checkpoints[-1]["elapsed_s"] if checkpoints else 0.0
    max_gap = 0.0
    for previous, current in zip(checkpoints, checkpoints[1:]):
        max_gap = max(max_gap, current["elapsed_s"] - previous["elapsed_s"])
    if wall > 0 and max_gap / wall > 0.50:
        level = "sparse_contemporaneous_checkpoints"

    # ---- AUBT over [0, T_REF] via right-continuous step hold ---------------
    aubt = None
    if wall > 0:
        area = 0.0
        previous_t = 0.0
        previous_u = 0.0
        for point in checkpoints:
            t = min(point["elapsed_s"], T_REF_S)
            if t > previous_t:
                area += previous_u * (t - previous_t)
                previous_t = t
            previous_u = point["understanding"]
        if T_REF_S > previous_t:
            area += previous_u * (T_REF_S - previous_t)
        aubt = round(area / T_REF_S, 6)

    # ---- AUBC over [0, B_REF] --------------------------------------------
    aubc = None
    if checkpoints:
        area = 0.0
        previous_c = 0.0
        previous_u = 0.0
        for point in checkpoints:
            c = min(point["cost_cny"], B_REF_CNY)
            if c > previous_c:
                area += previous_u * (c - previous_c)
                previous_c = c
            previous_u = point["understanding"]
        if B_REF_CNY > previous_c:
            area += previous_u * (B_REF_CNY - previous_c)
        aubc = round(area / B_REF_CNY, 6)

    return {
        "run_id": run_id,
        "task_id": task_id,
        "process_observability": {
            "level": level,
            "contemporaneous_checkpoints": len(checkpoints),
            "intermediate_checkpoints": len(intermediate_texts),
            "curve_integrable": True,
            "max_inter_checkpoint_gap_s": round(max_gap, 3),
            "max_gap_ratio": round(max_gap / wall, 4) if wall else None,
            "step_hold_assumption": "right-continuous zero-order hold between observed checkpoints",
        },
        "aubt_900s": aubt,
        "aubc_1cny": aubc,
        "checkpoints": checkpoints,
        "journal_torn_bytes": len(torn),
    }


def main() -> None:
    index = runner.load_index()
    results = {}
    out = {"generated_at": runner.now_iso(), "T_ref_s": T_REF_S, "B_ref_cny": B_REF_CNY, "curves": {}}
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        run_id = entry["run_id"]
        task_id = entry["task_id"]
        curve = build_curve(run_id, task_id)
        out["curves"][run_id] = curve

    integrable = [c for c in out["curves"].values() if c["process_observability"]["curve_integrable"]]
    out["integrity"] = {
        "total_completed_runs": len(out["curves"]),
        "curves_computed": len(integrable),
        "endpoint_only": sum(
            1 for c in out["curves"].values() if c["process_observability"]["level"] == "endpoint_only"
        ),
        "rule": "a curve is computed only when at least one true intermediate assistant text exists",
    }
    target = runner.BM02_ROOT / "evaluation" / "CURVES.json"
    runner.write_atomic(target, out)
    print(f"wrote {target}")
    for run_id, curve in out["curves"].items():
        obs = curve["process_observability"]
        print(
            f"  {run_id:44s} {obs['level']:36s} cp={obs['contemporaneous_checkpoints']:2d} "
            f"aubt={curve['aubt_900s']} aubc={curve['aubc_1cny']}"
        )
    print("integrity:", out["integrity"])


if __name__ == "__main__":
    main()
