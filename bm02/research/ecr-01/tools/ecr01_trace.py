"""ECR-01 state-update trace and Pareto frontiers.

The trace records every public assistant emission with its receipt timestamp and
cumulative cost, so the state of understanding at each moment can be rebuilt
offline without back-filling later evidence. A-group runs have no intermediate
checkpoints of this kind and are left endpoint-only, as the protocol requires.

Frontiers use real single-run coordinates. With one A run and two B runs there is
no averaging and no stitching; every point is one run.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_timing as timing  # noqa: E402

ROOT = Path(r"<LOCAL_WORKSPACE>")
PRICE = {"inputTokens": 0.30, "cacheReadTokens": 0.006,
         "cacheWriteTokens": 0.30, "outputTokens": 1.20}
FX = 7.50


def progressive_cost(usage: dict) -> float:
    usd = sum(usage.get(k, 0) * v for k, v in PRICE.items()) / 1_000_000
    return round(usd * FX, 6)


def build_trace() -> dict:
    idx = json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8"))
    runs = {}
    for e in idx["plan"]:
        if e.get("status") != "completed":
            continue
        rid = e["run_id"]
        r = json.loads((ROOT / "runs" / rid / "result.json").read_text(encoding="utf-8"))
        answer = (r.get("answer") or "").strip()
        rows = [json.loads(l) for l in
                (ROOT / "runs" / rid / "sdk-receipts.jsonl").read_text(encoding="utf-8").splitlines()
                if l.strip()]
        checkpoints, cumulative = [], {"inputTokens": 0, "cacheReadTokens": 0,
                                       "cacheWriteTokens": 0, "outputTokens": 0}
        for row in rows:
            n = row.get("notification") or {}
            if n.get("method") != "session.event":
                continue
            ev = n["params"]["event"]
            if ev.get("type") != "assistant/message":
                continue
            d = ev.get("data") or {}
            usage = d.get("usage") or (d.get("message") or {}).get("usage") or {}
            for k in cumulative:
                v = usage.get(k)
                if isinstance(v, int) and not isinstance(v, bool):
                    cumulative[k] += v
            content = (d.get("message") or {}).get("content") or []
            text = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
            if not text.strip():
                continue
            checkpoints.append({
                "t_seconds": round(float(row.get("elapsed_seconds") or 0.0), 3),
                "cumulative_proxy_cny": progressive_cost(cumulative),
                "is_final_answer": text.strip() == answer,
                "public_text_chars": len(text),
                "public_text_sha256": __import__("hashlib").sha256(text.encode()).hexdigest()[:16],
                "public_text_head": text[:80].replace("\n", " "),
                # Understanding is evaluated only at the final answer. Intermediate
                # emissions carry no scorable claim set, so no understanding value is
                # assigned to them - back-filling would violate the protocol.
                "understanding_at_checkpoint": None,
            })
        runs[rid] = {
            "condition": r["condition"], "round": r["round"],
            "wall_seconds": r["wall_seconds"],
            "peak_proxy_cny": r["peak_proxy_cny"],
            "checkpoints": checkpoints,
            "checkpoint_count": len(checkpoints),
            "process_observability": (
                "contemporaneous_public_checkpoints" if checkpoints else "endpoint_only"),
        }
    return {
        "study": "ECR-01",
        "rule": ("Every public assistant emission is recorded with its own receipt timestamp and "
                 "the cumulative proxy cost at that moment. Intermediate understanding is left "
                 "null rather than reconstructed, because no scorable claim set exists at those "
                 "moments and using later evidence would be back-filling."),
        "a_condition_note": ("A runs emit fewer public messages; their intermediate emissions are "
                             "progress prose, not scorable state. They remain endpoint-only for "
                             "understanding, as the protocol requires."),
        "runs": runs,
    }


def build_pareto(trace: dict) -> dict:
    pts = []
    for rid, r in trace["runs"].items():
        sc = json.loads((ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8"))
        score = next(s for s in sc["scores"] if s["run_id"] == rid)
        burden = next(b for b in sc["reasoning_burden"] if b["run_id"] == rid)
        run_timing = next(t for t in sc["timing"] if t["run_id"] == rid)
        pts.append({
            "run_id": rid, "condition": r["condition"], "round": r["round"],
            "understanding": score["understanding_evidence_strict"],
            "wall_seconds": r["wall_seconds"],
            "peak_proxy_cny": r["peak_proxy_cny"],
            "tool_wall_union_s": run_timing.get("tool_exec_wall_union_s"),
            "model_wait_seconds": run_timing.get("model_wait_seconds"),
            "tool_errors": score["tool_errors"],
            "clean_completion": score["understanding_evidence_strict"] == 1.0,
        })
    return {"study": "ECR-01",
            "note": "One A run and two B runs completed. Points are real single runs; no averaging, no stitching.",
            "points": pts}


def main() -> None:
    trace = build_trace()
    (ROOT / "STATE_UPDATE_TRACE.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    pareto = build_pareto(trace)
    (ROOT / "PARETO_FRONTIERS.json").write_text(
        json.dumps(pareto, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    print("state trace:")
    for rid, r in trace["runs"].items():
        print(f"  {rid:32s} checkpoints={r['checkpoint_count']:2d} "
              f"level={r['process_observability']}")
    print("\nfrontier points:")
    for p in pareto["points"]:
        print(f"  {p['run_id']:32s} {p['condition']} U={p['understanding']:.2f} "
              f"wall={p['wall_seconds']:.1f} cny={p['peak_proxy_cny']:.4f} "
              f"tool_union={p['tool_wall_union_s']} wait={p['model_wait_seconds']}")


if __name__ == "__main__":
    main()
