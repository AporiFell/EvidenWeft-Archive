"""Model-free inspector for completed VisuReach-BM01 trajectories."""
from __future__ import annotations

import json
import sys
from pathlib import Path

RUNS_ROOT = Path("<LOCAL_VBM01_RUNTIME>/runs")


def inspect_run(run_dir: Path) -> dict:
    res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    rows = [
        json.loads(line)
        for line in (run_dir / "sdk-receipts.jsonl").read_bytes().splitlines()
        if line.strip()
    ]
    events = [
        r["notification"]["params"]["event"]
        for r in rows
        if r.get("notification", {}).get("method") == "session.event"
    ]
    call_map = {c.get("callId"): c for c in res.get("calls", [])}
    errs = []
    for e in events:
        if e.get("type") != "tool/result":
            continue
        m = e.get("data", {}).get("message", {})
        if e.get("data", {}).get("error") or m.get("isError"):
            cid = m.get("toolCallId")
            txt = "".join(b.get("text", "") for b in m.get("content", []) if b.get("type") == "text")
            errs.append({
                "callId": cid,
                "tool": call_map.get(cid, {}).get("name"),
                "args": call_map.get(cid, {}).get("arguments"),
                "error": txt[:300],
            })
    return {
        "run_id": run_dir.name,
        "task_id": res.get("task_id"),
        "condition": res.get("condition"),
        "state": res.get("state"),
        "wall_seconds": res.get("wall_seconds"),
        "peak_proxy_cny": res.get("peak_proxy_cny"),
        "calls": len(res.get("calls", [])),
        "images": len(res.get("images", [])),
        "errors": errs,
        "public_intermediate_count": len(res.get("public_intermediate", [])),
        "answer": res.get("answer", ""),
    }


def main() -> None:
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    out = []
    if RUNS_ROOT.exists():
        for d in sorted(RUNS_ROOT.iterdir()):
            if d.is_dir() and (d / "result.json").exists() and (not prefix or d.name.startswith(prefix)):
                out.append(inspect_run(d))
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
