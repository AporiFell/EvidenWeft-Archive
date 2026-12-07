"""Per-condition telemetry and tool-error breakdown across <LOCAL_VBM01_RUNTIME>/runs."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

RUNS_ROOT = Path("<LOCAL_VBM01_RUNTIME>/runs")


def main() -> None:
    by_cond: dict[str, dict] = {}
    all_errs: list[dict] = []
    for rd in sorted(RUNS_ROOT.iterdir()):
        res_p = rd / "result.json"
        if not rd.is_dir() or not res_p.exists():
            continue
        res = json.loads(res_p.read_text(encoding="utf-8"))
        cond = res["condition"]
        b = by_cond.setdefault(
            cond,
            {
                "runs": 0,
                "completed": 0,
                "calls": 0,
                "tools": Counter(),
                "wall": 0.0,
                "cny": 0.0,
                "imgs": 0,
                "errs": 0,
            },
        )
        b["runs"] += 1
        if res.get("state") == "completed":
            b["completed"] += 1
        b["wall"] += res.get("wall_seconds", 0.0)
        b["cny"] += res.get("peak_proxy_cny", 0.0)
        b["imgs"] += len(res.get("images", []))
        for c in res.get("calls", []):
            b["calls"] += 1
            b["tools"][c["name"]] += 1

        rows = [
            json.loads(line)
            for line in (rd / "sdk-receipts.jsonl").read_bytes().splitlines()
            if line.strip()
        ]
        cmap = {c.get("callId"): c for c in res.get("calls", [])}
        for r in rows:
            ev = r.get("notification", {}).get("params", {}).get("event", {})
            if ev.get("type") == "tool/result":
                m = ev["data"].get("message", {})
                if ev["data"].get("error") or m.get("isError"):
                    b["errs"] += 1
                    cid = m.get("toolCallId")
                    txt = "".join(x.get("text", "") for x in m.get("content", []) if x.get("type") == "text")
                    all_errs.append({
                        "run_id": rd.name,
                        "tool": cmap.get(cid, {}).get("name"),
                        "error_line": txt.splitlines()[0][:160] if txt else str(ev["data"].get("error")),
                    })

    summary = {
        "by_condition": {
            k: {
                "completed": f"{v['completed']}/{v['runs']}",
                "calls": v["calls"],
                "errs": v["errs"],
                "imgs": v["imgs"],
                "wall_s": round(v["wall"], 3),
                "cny": round(v["cny"], 4),
                "tools": dict(v["tools"].most_common()),
            }
            for k, v in by_cond.items()
        },
        "all_errors": all_errs,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
