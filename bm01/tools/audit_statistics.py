"""Verify raw SDK usage totals, mutual exclusivity, proxy CNY, and full error classification."""
from __future__ import annotations

import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

RUNS_ROOT = Path("<LOCAL_VBM01_RUNTIME>/runs")
PEAK_USD_PER_M = {
    "inputTokens": Decimal("0.30"),
    "cacheReadTokens": Decimal("0.006"),
    "cacheWriteTokens": Decimal("0.30"),
    "outputTokens": Decimal("1.20"),
}
CNY_PER_USD = Decimal("7.50")


def main() -> None:
    rows_out = []
    error_records = []
    internal_failed_records = []
    cond_totals = {}

    for rd in sorted(RUNS_ROOT.iterdir()):
        if not rd.is_dir() or not (rd / "result.json").exists():
            continue
        res = json.loads((rd / "result.json").read_text(encoding="utf-8"))
        jrows = [json.loads(line) for line in (rd / "sdk-receipts.jsonl").read_bytes().splitlines() if line.strip()]
        raw = Counter()
        for r in jrows:
            ev = r.get("notification", {}).get("params", {}).get("event", {})
            if ev.get("type") == "assistant/message":
                data = ev.get("data", {})
                mu = data.get("usage") or data.get("message", {}).get("usage") or {}
                for k in ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens", "totalTokens"):
                    raw[k] += int(mu.get(k, 0) or 0)

        u = res.get("usage", {})
        parts_sum = raw["inputTokens"] + raw["cacheReadTokens"] + raw["cacheWriteTokens"] + raw["outputTokens"]
        buggy_sum = sum(int(v) for v in u.values() if isinstance(v, int))
        recalc_usd = sum(Decimal(raw[k]) * rate for k, rate in PEAK_USD_PER_M.items()) / Decimal(1_000_000)
        recalc_cny = float(recalc_usd * CNY_PER_USD)

        cond = res["condition"]
        ct = cond_totals.setdefault(cond, Counter())
        for k in ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens", "totalTokens"):
            ct[k] += raw[k]

        rows_out.append({
            "run_id": rd.name,
            "condition": cond,
            "raw_eq_res_usage": dict(raw) == {k: int(u.get(k, 0)) for k in raw},
            "parts_sum": parts_sum,
            "raw_totalTokens": raw["totalTokens"],
            "parts_eq_totalTokens": parts_sum == raw["totalTokens"],
            "buggy_exec_cost_sum": buggy_sum,
            "res_peak_proxy_cny": res["peak_proxy_cny"],
            "recalc_cny": round(recalc_cny, 8),
            "cny_diff": abs(res["peak_proxy_cny"] - recalc_cny),
            "stop": res.get("stop"),
        })

        cmap = {c.get("callId"): c for c in res.get("calls", [])}
        for r in jrows:
            ev = r.get("notification", {}).get("params", {}).get("event", {})
            if ev.get("type") != "tool/result":
                continue
            m = ev["data"].get("message", {})
            cid = m.get("toolCallId")
            tname = cmap.get(cid, {}).get("name")
            txt = "".join(b.get("text", "") for b in m.get("content", []) if b.get("type") == "text")
            if ev["data"].get("error") or m.get("isError"):
                error_records.append({
                    "run_id": rd.name,
                    "condition": cond,
                    "tool": tname,
                    "args": cmap.get(cid, {}).get("arguments"),
                    "text": txt[:260],
                })
            elif '"status":"failed"' in txt or '"status": "failed"' in txt:
                internal_failed_records.append({
                    "run_id": rd.name,
                    "condition": cond,
                    "tool": tname,
                    "args": cmap.get(cid, {}).get("arguments"),
                    "text": txt[:260],
                })

    report = {
        "runs": rows_out,
        "by_condition_exact_totalTokens": {k: dict(v) for k, v in cond_totals.items()},
        "grand_exact_totalTokens": sum(r["raw_totalTokens"] for r in rows_out),
        "grand_buggy_sum": sum(r["buggy_exec_cost_sum"] for r in rows_out),
        "all_parts_eq_total": all(r["parts_eq_totalTokens"] for r in rows_out),
        "all_raw_eq_res": all(r["raw_eq_res_usage"] for r in rows_out),
        "max_cny_diff": max(r["cny_diff"] for r in rows_out),
        "is_error_count": len(error_records),
        "is_error_records": error_records,
        "internal_status_failed_count": len(internal_failed_records),
        "internal_status_failed_records": internal_failed_records,
    }
    Path("<LOCAL_VBM01_RUNTIME>/stats_audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("parts_eq_total:", report["all_parts_eq_total"],
          "raw_eq_res:", report["all_raw_eq_res"],
          "max_cny_diff:", report["max_cny_diff"],
          "grand_exact:", report["grand_exact_totalTokens"],
          "grand_buggy:", report["grand_buggy_sum"],
          "is_error:", report["is_error_count"],
          "internal_failed:", report["internal_status_failed_count"])
    for k, v in report["by_condition_exact_totalTokens"].items():
        print(f"  {k}: total={v['totalTokens']:,} (in={v['inputTokens']:,}, cr={v['cacheReadTokens']:,}, cw={v['cacheWriteTokens']:,}, out={v['outputTokens']:,})")


if __name__ == "__main__":
    main()
