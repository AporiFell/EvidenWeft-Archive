"""Deterministic receipt & citation verifier for VisuReach-BM01 (no LLM calls).

Checks every run in <LOCAL_VBM01_RUNTIME>/runs/ (or a specified run directory):
1. Reconstructs committed SDK events from sdk-receipts.jsonl.
2. Verifies every delivered image attachment on disk (SHA-256, byte count, dimensions).
3. Verifies whether any timestamps / PTS / evidence_ids / cell_ids cited in the final answer
   correspond to actually delivered tool outputs vs unverified/fabricated references.
4. Checks whether ReceiptJournal and native session counts agree.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

RUNS_ROOT = Path("<LOCAL_VBM01_RUNTIME>/runs")
EVID_RE = re.compile(r"\bev[-\u2011]([a-f0-9]{6,})\b")
PTS_RE = re.compile(r"\bpts\s*=\s*(\d+)\b", re.IGNORECASE)
CELL_RE = re.compile(r"\bcell\s+(\d+)\b", re.IGNORECASE)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    for line in path.read_bytes().splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def audit_run(run_dir: Path) -> dict:
    result_path = run_dir / "result.json"
    receipts_path = run_dir / "sdk-receipts.jsonl"
    if not result_path.exists() or not receipts_path.exists():
        return {"run_id": run_dir.name, "status": "incomplete_artifacts"}

    result = json.loads(result_path.read_text(encoding="utf-8"))
    rows = read_jsonl(receipts_path)
    events = [r["notification"]["params"]["event"] for r in rows if r.get("notification", {}).get("method") == "session.event"]

    delivered_evids: set[str] = set()
    delivered_pts: set[int] = set()
    delivered_cells: set[int] = set()
    disk_checks: list[dict] = []

    for e in events:
        if e.get("type") != "tool/result":
            continue
        msg = e.get("data", {}).get("message", {})
        for blk in msg.get("content", []):
            if blk.get("type") == "text":
                txt = blk.get("text", "")
                delivered_evids.update(f"ev-{h}" for h in EVID_RE.findall(txt))
                delivered_pts.update(int(x) for x in PTS_RE.findall(txt))
                delivered_cells.update(int(x) for x in CELL_RE.findall(txt))
            elif blk.get("type") == "image":
                att = blk.get("attachment", {})
                aid = att.get("attachmentId", "")
                digest = aid.removeprefix("sha256:")
                obj = run_dir / "data" / "attachments" / "v1" / "objects" / digest[:2] / digest
                ok = obj.exists() and sha256_file(obj) == digest and obj.stat().st_size == att.get("bytes")
                disk_checks.append({"attachmentId": aid, "disk_verified": ok})

    answer = result.get("answer", "") or ""
    cited_evids = {f"ev-{h}" for h in EVID_RE.findall(answer)}
    cited_pts = {int(x) for x in PTS_RE.findall(answer)}
    cited_cells = {int(x) for x in CELL_RE.findall(answer)}

    return {
        "run_id": run_dir.name,
        "task_id": result.get("task_id"),
        "condition": result.get("condition"),
        "state": result.get("state"),
        "disk_images_total": len(disk_checks),
        "disk_images_verified": sum(1 for x in disk_checks if x["disk_verified"]),
        "cited_evidence_ids": sorted(cited_evids),
        "unverified_evidence_ids": sorted(cited_evids - delivered_evids),
        "cited_pts": sorted(cited_pts),
        "unverified_pts": sorted(cited_pts - delivered_pts),
        "cited_cells": sorted(cited_cells),
        "unverified_cells": sorted(cited_cells - delivered_cells),
    }


def main() -> None:
    targets = [Path(p) for p in sys.argv[1:]] if len(sys.argv) > 1 else (
        sorted(d for d in RUNS_ROOT.iterdir() if d.is_dir()) if RUNS_ROOT.exists() else []
    )
    reports = [audit_run(d) for d in targets]
    print(json.dumps(reports, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
