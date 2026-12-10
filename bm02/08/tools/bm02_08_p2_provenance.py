"""Frame matching that handles all three products' delivery geometry.

The delivered images differ structurally:
  C    native 658x480 frames, some composite sheets
  P1   content-cropped and upscaled to 798x462 (aspect 1.73, no letterbox)
  P2   512x374 with letterbox retained

A single resize therefore cannot register them. Two earlier attempts failed:
raw correlation capped at 0.72 for P1 (different crop), and letterbox-stripping
still failed for P1 because it has no letterbox at all - it is a crop with a
different aspect ratio.

This version normalises geometry explicitly:
  * source frames are reduced to their content box (letterbox removed);
  * delivered images are centre-cropped to the source content aspect ratio;
  * a small search over vertical crop offset absorbs imperfect framing;
  * the best correlation over the source frames is reported with its value, and
    anything below 0.95 is marked unresolved rather than assigned.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"<LOCAL_WORKSPACE>")
MEDIA = ROOT / "media" / "bm01_real_bottle_flip.webm"
FFMPEG = (r"<LOCAL_USER_HOME>"
          r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
          r"\ffmpeg-9.0.2-full_build\bin\ffmpeg.EXE")
FRAMES_DIR = ROOT / "evaluation" / "srcframes"
SIZE = (96, 54)
FPS = 208 / 6.952
THRESHOLD = 0.95
OFFSETS = (-8, -4, 0, 4, 8)

WINDOWS = {
    "T09": {"F09.1": (3, 1500), "F09.2": (1500, 5000), "F09.3": (5200, 6910)},
    "T11": {"F11.1": (1400, 1700), "F11.2": (1670, 2710), "F11.3": (2800, 6910)},
}


def content_box(im: Image.Image) -> Image.Image:
    a = np.asarray(im.convert("L"), dtype=np.float64)
    rows, cols = a.mean(axis=1), a.mean(axis=0)
    def span(v):
        lo, hi = 0, len(v) - 1
        while lo < len(v) - 1 and v[lo] < 8:
            lo += 1
        while hi > lo and v[hi] < 8:
            hi -= 1
        return lo, hi
    t, b = span(rows)
    l, r = span(cols)
    return im.crop((l, t, r + 1, b + 1))


def norm(a: np.ndarray) -> np.ndarray:
    a = a - a.mean()
    s = a.std()
    return (a / s).ravel() if s > 1e-6 else a.ravel()


def variants(im: Image.Image, aspect: float) -> list[np.ndarray]:
    """Normalise delivered geometry, returning one vector per crop offset."""
    c = content_box(im).convert("L")
    w, h = c.size
    target_h = int(round(w / aspect))
    out = []
    for off in OFFSETS:
        top = (h - target_h) // 2 + off
        top = max(0, min(h - target_h, top)) if target_h <= h else 0
        box = c.crop((0, top, w, min(h, top + target_h)))
        out.append(norm(np.asarray(box.resize(SIZE, Image.BILINEAR), dtype=np.float64)))
    return out


def build_source() -> tuple[np.ndarray, float]:
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(FRAMES_DIR.glob("src_*.png"))
    if len(files) != 208:
        for f in files:
            f.unlink()
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(MEDIA),
                        "-fps_mode", "passthrough", str(FRAMES_DIR / "src_%04d.png")], check=True)
        files = sorted(FRAMES_DIR.glob("src_*.png"))
    assert len(files) == 208, f"expected 208, got {len(files)}"
    vecs, aspects = [], []
    for f in files:
        c = content_box(Image.open(f)).convert("L")
        aspects.append(c.size[0] / c.size[1])
        vecs.append(norm(np.asarray(c.resize(SIZE, Image.BILINEAR), dtype=np.float64)))
    return np.stack(vecs), float(np.median(aspects))


def main() -> None:
    stack, aspect = build_source()
    index = json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8"))
    report = {"method": ("geometry-normalised exhaustive correlation against all 208 source "
                         "frames; vertical crop-offset search; <0.95 reported unresolved"),
              "source_content_aspect": round(aspect, 4), "threshold": THRESHOLD, "runs": {}}
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        rid = entry["run_id"]
        d = json.loads((ROOT / "runs" / rid / "result.json").read_text(encoding="utf-8"))
        task = rid.split("_")[0]
        objdir = ROOT / "runs" / rid / "data" / "attachments" / "v1" / "objects"
        hits, seen = [], set()
        for tr in d.get("tool_results") or []:
            for att in tr.get("image_attachments") or []:
                aid = att.get("attachmentId") or ""
                if not aid or aid in seen:
                    continue
                seen.add(aid)
                h = aid.split(":")[-1]
                p = objdir / h[:2] / h
                if not p.exists():
                    continue
                try:
                    im = Image.open(p)
                    vs = variants(im, aspect)
                except Exception:
                    continue
                best_corr, best_f = -1.0, 0
                for v in vs:
                    corr = stack @ v / v.size
                    i = int(np.argmax(corr))
                    if corr[i] > best_corr:
                        best_corr, best_f = float(corr[i]), i
                hits.append({"attachment": h[:12], "matched_source_frame": best_f,
                             "matched_pts_ms": int(round(best_f * 1000 / FPS)),
                             "corr": round(best_corr, 4), "resolved": best_corr >= THRESHOLD})
        hits.sort(key=lambda x: x["matched_source_frame"])
        res = [h for h in hits if h["resolved"]]
        pts = [h["matched_pts_ms"] for h in res]
        gaps = [b - a for a, b in zip(pts, pts[1:])]
        # A run whose delivery is dominated by composites or zoom crops cannot be
        # registered against full frames. Say so instead of reporting a false zero.
        registrable = len(res) >= max(3, int(0.5 * len(hits)))
        method = "image_matching" if registrable else "tool_reported_window_bounds"
        cov = {}
        for fid, (lo, hi) in WINDOWS[task].items():
            inwin = [h for h in res if lo <= h["matched_pts_ms"] <= hi]
            cov[fid] = {"frames_in_window": len(inwin),
                        "min_corr": min((h["corr"] for h in inwin), default=None)}
        report["runs"][rid] = {"coverage_method": method,
                               "registrable": registrable,
                               "unique_attachments": len(hits), "resolved_matches": len(res),
                               "unresolved": len(hits) - len(res),
                               "matched_pts_ms_range": [min(pts), max(pts)] if pts else None,
                               "max_gap_ms": max(gaps) if gaps else None,
                               "coverage_by_fact": cov, "matches": hits}
        print(f"{rid:44s} att={len(hits):3d} res={len(res):3d} "
              f"maxgap={max(gaps) if gaps else '-':>5}ms  " +
              " ".join(f"{k}={v['frames_in_window']}" for k, v in cov.items()))

    out = ROOT / "evaluation" / "FRAME_PROVENANCE.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
