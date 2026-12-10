"""Unified delivered-coverage measurement across the three products.

Each product delivers differently, so one measurement cannot serve all three:

  C    native frames + composites. Full-frame matching registers 53-90 of its
       attachments at correlation 1.00, which is enough to measure coverage.
  P1   video_zoom returns composite sheets plus zoom crops whose from/to window is
       recorded in the tool arguments. Full-frame matching cannot register a sheet
       (it contains several frames), so P1 coverage is measured from the declared
       sampling windows and cross-checked against the matched subset.
  P2   native 512x374 frames; every attachment matches at correlation 1.00, so
       coverage is measured directly.

Reporting a single "frames in window" number for all three would be wrong: for P1
it would understate coverage badly (a sheet holds several frames), and for C the
composites would be miscounted. This module picks the right measure per run and
records which one it used.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"<LOCAL_WORKSPACE>")

WINDOWS = {
    "T09": {"F09.1": (3, 1500), "F09.2": (1500, 5000), "F09.3": (5200, 6910)},
    "T11": {"F11.1": (1400, 1700), "F11.2": (1670, 2710), "F11.3": (2800, 6910)},
}
GRID = re.compile(r"(\d+)\s*frames on\s*(\d+)\s*image")


def declared_windows(result: dict) -> list[tuple[float, float]]:
    """Explicit from/to sampling windows declared by the product's own tool calls."""
    spans = []
    for tr in result.get("tool_results") or []:
        if not (tr.get("image_attachments")):
            continue
        raw = tr.get("arguments")
        if not raw:
            continue
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            continue
        # C declares start/end; P1 declares from/to. Accept either spelling.
        lo = args.get("from", args.get("start"))
        hi = args.get("to", args.get("end"))
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and hi > lo:
            spans.append((float(lo) * 1000.0, float(hi) * 1000.0))
    return spans


def window_frames_estimate(result: dict) -> int:
    """Frames embedded in composite sheets, from the product's own sheet captions."""
    n = 0
    for tr in result.get("tool_results") or []:
        m = GRID.search(tr.get("text") or "")
        if m:
            n += int(m.group(1))
    return n


def main() -> None:
    prov = json.loads((ROOT / "evaluation" / "FRAME_PROVENANCE.json").read_text(encoding="utf-8"))["runs"]
    index = json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8"))
    out = {"method_note": (
        "Coverage is measured per product with the measure its delivery format allows: "
        "image matching for native frames, declared tool sampling windows for composite "
        "deliveries. Each run records which measure was used."),
        "windows": WINDOWS, "runs": {}}

    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        rid = entry["run_id"]
        r = json.loads((ROOT / "runs" / rid / "result.json").read_text(encoding="utf-8"))
        task = rid.split("_")[0]
        product = r["condition"]
        pv = prov[rid]
        spans = declared_windows(r)
        sheet_frames = window_frames_estimate(r)

        per_fact = {}
        for fid, (lo, hi) in WINDOWS[task].items():
            matched = pv["coverage_by_fact"][fid]["frames_in_window"]
            covered_ms = 0.0
            for a, b in spans:
                ov = max(0.0, min(b, hi) - max(a, lo))
                covered_ms += ov
            per_fact[fid] = {
                "matched_native_frames": matched,
                "declared_window_coverage_ms": int(covered_ms),
                "declared_window_coverage_ratio": round(
                    min(1.0, covered_ms / (hi - lo)), 4) if hi > lo else 0.0,
            }

        if product == "P1":
            method = "declared_sampling_windows"
            evidence = "composite sheets register as multi-frame; windows come from video_zoom from/to"
        elif pv["registrable"]:
            method = "image_matching"
            evidence = f"{pv['resolved_matches']}/{pv['unique_attachments']} attachments registered"
        else:
            method = "image_matching_partial"
            evidence = f"only {pv['resolved_matches']}/{pv['unique_attachments']} registered"

        out["runs"][rid] = {
            "task": task, "product": product, "coverage_method": method, "evidence": evidence,
            "unique_attachments": pv["unique_attachments"],
            "matched_native_frames": pv["resolved_matches"],
            "embedded_sheet_frames": sheet_frames,
            "declared_windows": [[int(a), int(b)] for a, b in spans],
            "max_gap_ms_native": pv["max_gap_ms"],
            "per_fact": per_fact,
        }
        cells = " ".join(
            f"{fid}={pf['matched_native_frames']}/{int(pf['declared_window_coverage_ratio']*100)}%"
            for fid, pf in per_fact.items())
        print(f"{rid:44s} {method:26s} att={pv['unique_attachments']:3d} "
              f"native={pv['resolved_matches']:3d} sheets={sheet_frames:3d}  {cells}")

    (ROOT / "evaluation" / "DELIVERED_COVERAGE.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    print(f"\nwrote {ROOT / 'evaluation' / 'DELIVERED_COVERAGE.json'}")


if __name__ == "__main__":
    main()
