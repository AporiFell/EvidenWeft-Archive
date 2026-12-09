"""Compute real contemporaneous understanding curves for BM02-02.

Same rule as BM02-01: a curve is built only when genuine intermediate assistant
text exists in the fsync'd receipt journal. Each checkpoint is scored against
only the frames delivered before it. Runs whose sole text is the final answer are
`endpoint_only` and reported as unavailable — no interpolation from the final
score, no inference from image counts.

T03 has three scoreable facts (F03.2 transient, F03.3 S-04 denial,
F03.4 rotor distractor), so the checkpoint understanding value is their supported
fraction using the same scorer as the final-answer evaluation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_02_runner as R  # noqa: E402
import bm02_02_score as scorer  # noqa: E402
import bm02_coverage as coverage  # noqa: E402
import bm02_runner as runner  # noqa: E402
from bm02_receipts import read_committed  # noqa: E402

T_REF_S = 900.0
B_REF_CNY = 1.00
TRANSIENT_START_MS = 14200
TRANSIENT_END_MS = 14640


def understanding_at(text: str, stamps_ms: set[int], total_ms: int) -> float:
    base = scorer.score(text)
    facts = base["facts"]
    supported = 0
    total = 0

    # F03.2 needs both the statement and delivered coverage of the window.
    total += 1
    if facts["F03.2_s03_transient"]["passed"]:
        cov = coverage.coverage(stamps_ms, TRANSIENT_START_MS, TRANSIENT_END_MS, total_ms)
        if cov["covered"]:
            supported += 1
    # F03.3 and F03.4 are full-clip statements: any delivered frame satisfies coverage.
    for key in ("F03.3_s04_unchanged", "F03.4_rotor_distractor"):
        total += 1
        if facts[key]["passed"] and stamps_ms:
            supported += 1
    return round(supported / total, 6) if total else 0.0


def build_curve(run_id: str) -> dict:
    run_dir = runner.RUNS_ROOT / run_id
    rows, torn = read_committed(run_dir / "sdk-receipts.jsonl")
    total_ms = 30_000

    stamps: set[int] = set()
    usage: dict[str, int] = {}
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
            for key, value in (data.get("usage") or message.get("usage") or {}).items():
                if isinstance(value, int) and not isinstance(value, bool):
                    usage[key] = usage.get(key, 0) + value
            body = "\n".join(
                b.get("text", "") for b in (message.get("content") or []) if b.get("type") == "text"
            ).strip()
            if body:
                texts.append(
                    {
                        "elapsed_s": round(elapsed, 3),
                        "cost_cny": round(
                            float(runner.cost_usd(usage) * runner.CNY_PER_USD), 6
                        ),
                        "text": body,
                        "stamps_so_far": set(stamps),
                    }
                )

    intermediate = texts[:-1] if texts else []
    if not intermediate:
        return {
            "run_id": run_id,
            "process_observability": {
                "level": "endpoint_only" if texts else "incomplete",
                "contemporaneous_checkpoints": 0,
                "intermediate_checkpoints": 0,
                "curve_integrable": False,
                "unavailable_reason": "endpoint_only_no_intermediate",
            },
            "aubt_900s": None,
            "aubc_1cny": None,
            "checkpoints": [],
        }

    checkpoints = [
        {
            "elapsed_s": rec["elapsed_s"],
            "cost_cny": rec["cost_cny"],
            "understanding": understanding_at(rec["text"], rec["stamps_so_far"], total_ms),
            "is_endpoint": rec is texts[-1],
        }
        for rec in texts
    ]

    wall = checkpoints[-1]["elapsed_s"]
    max_gap = max(
        (b["elapsed_s"] - a["elapsed_s"] for a, b in zip(checkpoints, checkpoints[1:])),
        default=0.0,
    )
    level = (
        "dense_contemporaneous_checkpoints"
        if len(intermediate) >= 4 and (wall == 0 or max_gap / wall <= 0.50)
        else "sparse_contemporaneous_checkpoints"
    )

    area = 0.0
    prev_t, prev_u = 0.0, 0.0
    for p in checkpoints:
        t = min(p["elapsed_s"], T_REF_S)
        if t > prev_t:
            area += prev_u * (t - prev_t)
            prev_t = t
        prev_u = p["understanding"]
    if T_REF_S > prev_t:
        area += prev_u * (T_REF_S - prev_t)
    aubt = round(area / T_REF_S, 6)

    area = 0.0
    prev_c, prev_u = 0.0, 0.0
    for p in checkpoints:
        c = min(p["cost_cny"], B_REF_CNY)
        if c > prev_c:
            area += prev_u * (c - prev_c)
            prev_c = c
        prev_u = p["understanding"]
    if B_REF_CNY > prev_c:
        area += prev_u * (B_REF_CNY - prev_c)
    aubc = round(area / B_REF_CNY, 6)

    return {
        "run_id": run_id,
        "process_observability": {
            "level": level,
            "contemporaneous_checkpoints": len(checkpoints),
            "intermediate_checkpoints": len(intermediate),
            "curve_integrable": True,
            "max_inter_checkpoint_gap_s": round(max_gap, 3),
            "max_gap_ratio": round(max_gap / wall, 4) if wall else None,
            "step_hold_assumption": "right-continuous zero-order hold between observed checkpoints",
        },
        "aubt_900s": aubt,
        "aubc_1cny": aubc,
        "checkpoints": checkpoints,
    }


def main() -> None:
    index = runner.load_index()
    curves = {}
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        curves[entry["run_id"]] = build_curve(entry["run_id"])

    integrable = [c for c in curves.values() if c["process_observability"]["curve_integrable"]]
    payload = {
        "generated_at": runner.now_iso(),
        "batch": "BM02-02",
        "T_ref_s": T_REF_S,
        "B_ref_cny": B_REF_CNY,
        "rule": (
            "A curve is computed only when at least one true intermediate assistant text exists. "
            "Each checkpoint uses only frames delivered before it. Endpoint-only runs are "
            "unavailable; nothing is interpolated from the final score."
        ),
        "curves": curves,
        "integrity": {
            "total_completed_runs": len(curves),
            "curves_computed": len(integrable),
            "endpoint_only": sum(
                1 for c in curves.values() if c["process_observability"]["level"] == "endpoint_only"
            ),
        },
    }
    out = runner.BM02_ROOT / "evaluation" / "CURVES.json"
    runner.write_atomic(out, payload)
    print(f"wrote {out}")
    for run_id, c in curves.items():
        obs = c["process_observability"]
        print(
            f"  {run_id:34s} {obs['level']:36s} cp={obs['contemporaneous_checkpoints']:2d} "
            f"aubt={c['aubt_900s']} aubc={c['aubc_1cny']}"
        )
    print("integrity:", payload["integrity"])


if __name__ == "__main__":
    main()
