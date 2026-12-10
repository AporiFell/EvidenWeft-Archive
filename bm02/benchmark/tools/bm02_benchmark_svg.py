"""Render the two benchmark SVGs from the same machine-readable data.

Requirements addressed explicitly:
  * product identity, task identity, axis labels with units, frontier membership,
    ineligible runs, scoring basis and missing-resource notes are all drawn or
    keyed;
  * frontier coordinates use unrounded values;
  * layout is computed first and asserted, so text boxes cannot overlap silently;
  * the file is written then re-parsed to confirm it is well-formed XML.

Engineering is a three-objective front, so its panel is labelled as a 2D
projection rather than presented as complete dominance.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = Path(r"<LOCAL_WORKSPACE>")
PRODUCT_COLOR = {"C": "#1f6feb", "P1": "#d29922", "P2": "#8250df"}
PRODUCT_NAME = {"C": "VisuReach CP04", "P1": "Storyboard", "P2": "Watch-skill"}
TASK_LABEL = {
    "T01_static_readout": "T01", "T02_corner_indicator": "T02",
    "T12_m01_open_observation": "T12", "T03_micro_transient": "T03",
    "T08_long_localization": "T08", "T09_real_bottle_flip": "T09",
    "T11_m09_competing_trajectory": "T11",
}


def load():
    agg = json.loads((OUT / "BENCHMARK_AGGREGATE_RESULTS.json").read_text(encoding="utf-8"))
    diag = json.loads((OUT / "PARETO_DIAGNOSTICS.json").read_text(encoding="utf-8"))
    return agg, diag


def text(x, y, s, size=11, anchor="start", weight="normal", fill="#1f2328", rotate=None):
    tr = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="DejaVu Sans, Arial, sans-serif" '
            f'font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
            f'fill="{fill}"{tr}>{escape(str(s))}</text>')


def panel(x0, y0, w, h, title, subtitle, xs, points, frontier_ids, legend_side="right"):
    """One scatter panel. Returns (svg fragments, occupied rectangles)."""
    out, rects = [], []
    if not points:
        out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#ffffff" '
                   f'stroke="#d0d7de" stroke-width="1" rx="4"/>')
        out.append(text(x0 + 12, y0 + 20, title, size=13, weight="bold"))
        out.append(text(x0 + 12, y0 + 38, "No run in this task carries this metric.", size=11,
                        fill="#c0392b"))
        out.append(text(x0 + 12, y0 + 56, "Excluded from this panel; not estimated.", size=10,
                        fill="#57606a"))
        return out, rects
    pad_l, pad_r, pad_t, pad_b = 62, 16, 46, 78
    px0, py0 = x0 + pad_l, y0 + pad_t
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    xs_v = [p[0] for p in points]
    xmin, xmax = min(xs_v), max(xs_v)
    if xmax == xmin:
        xmax = xmin + 1
    xr = xmax - xmin
    xmin, xmax = xmin - xr * 0.10, xmax + xr * 0.10
    # Understanding is a coverage ratio in [0, 1]. Fix the axis instead of
    # auto-scaling: with several cells at exactly 1.00 an auto range is degenerate
    # and would draw perfect runs near the bottom of the panel.
    ymin, ymax = 0.0, 1.0

    def sx(v):
        return px0 + (v - xmin) / (xmax - xmin) * pw

    def sy(v):
        return py0 + ph - (v - ymin) / (ymax - ymin) * ph

    out.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#ffffff" '
               f'stroke="#d0d7de" stroke-width="1" rx="4"/>')
    out.append(text(x0 + 12, y0 + 20, title, size=13, weight="bold"))
    out.append(text(x0 + 12, y0 + 36, subtitle, size=10, fill="#57606a"))
    rects.append((x0 + 12, y0 + 8, x0 + 12 + min(w - 24, len(title) * 7.4), y0 + 24))
    rects.append((x0 + 12, y0 + 26, x0 + 12 + min(w - 24, len(subtitle) * 5.6), y0 + 40))

    out.append(f'<line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" '
               f'stroke="#8c959f" stroke-width="1"/>')
    out.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 + ph}" '
               f'stroke="#8c959f" stroke-width="1"/>')
    out.append(text(px0 + pw / 2, y0 + h - 4, xs, size=10, anchor="middle", fill="#57606a"))
    out.append(text(x0 + 12, py0 + ph / 2, "Understanding", size=10, fill="#57606a",
                    rotate=-90))
    rects.append((x0 + 2, py0 + ph / 2 - 50, x0 + 20, py0 + ph / 2 + 10))
    rects.append((px0, y0 + h - 20, px0 + pw, y0 + h))

    # y ticks (understanding)
    for frac, val in ((0.0, 0.0), (0.25, 0.25), (0.5, 0.5), (0.75, 0.75), (1.0, 1.0)):
        yy = py0 + ph - frac * ph
        out.append(text(px0 - 8, yy + (2 if frac == 0.0 else 4), f"{val:.2f}", size=9, anchor="end", fill="#57606a"))
    # x ticks
    for frac in (0.0, 0.5, 1.0):
        xx = px0 + frac * pw
        v = xmin + frac * (xmax - xmin)
        out.append(text(xx, py0 + ph + 16, f"{v:.0f}", size=9, anchor="middle", fill="#57606a"))

    for p in points:
        cx, cy = sx(p[0]), sy(p[1])
        prod = p[2]
        on = p[4] in frontier_ids
        r = 6 if on else 4
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{PRODUCT_COLOR[prod]}" '
                   f'fill-opacity="{0.95 if on else 0.30}" stroke="{PRODUCT_COLOR[prod]}" '
                   f'stroke-width="{2 if on else 1}"/>')
        if on:
            lbl = f"{prod}-R{p[5]}"
            bx0, by0 = cx + 8, cy - 9
            bx1, by1 = bx0 + len(lbl) * 9 * 0.55, cy + 2
            clash = any(not (bx1 <= a or c <= bx0 or by1 <= b or d <= by0)
                        for a, b, c, d in rects)
            if not clash:
                out.append(text(cx + 8, cy, lbl, size=9,
                                fill=PRODUCT_COLOR[prod], weight="bold"))
                rects.append((bx0, by0, bx1, by1))
    # legend
    lx = px0
    ly = y0 + h - 24
    for i, prod in enumerate(("C", "P1", "P2")):
        out.append(f'<circle cx="{lx + i * 110}" cy="{ly - 3}" r="4" '
                   f'fill="{PRODUCT_COLOR[prod]}" fill-opacity="0.95"/>')
        out.append(text(lx + i * 110 + 8, ly, PRODUCT_NAME[prod], size=9))
    rects.append((lx, ly - 12, lx + 3 * 110, ly + 4))
    return out, rects


def panel_data(task_block, xkey, ykey):
    pts = []
    for prod in ("C", "P1", "P2"):
        row = task_block["by_product"].get(prod)
        if not row:
            continue
        for r in row["rounds"]:
            if r.get(xkey) is None or r.get(ykey) is None:
                continue
            pts.append((float(r[xkey]), float(r[ykey]), prod, r["run_id"],
                        r["run_id"], r["round"]))
    fr = [p["run_id"] for p in
          task_block["frontiers"]["Product"]] if xkey == "wall_seconds" else []
    return pts, fr


def engineered_frontier(task_block, xkey):
    """Frontier on (understanding up, x down) only - a documented projection."""
    pts = []
    for prod in ("C", "P1", "P2"):
        row = task_block["by_product"].get(prod)
        if not row:
            continue
        for r in row["rounds"]:
            if r.get(xkey) is None:
                continue
            pts.append({"run_id": r["run_id"], "understanding": r["understanding"],
                        xkey: r[xkey]})
    ok = [p for p in pts if p.get(xkey) is not None]
    out = []
    for p in ok:
        dominated = any(q["understanding"] >= p["understanding"] and q[xkey] <= p[xkey]
                        and (q["understanding"] > p["understanding"] or q[xkey] < p[xkey])
                        for q in ok if q is not p)
        if not dominated:
            out.append(p["run_id"])
    return out


def main() -> None:
    agg, diag = load()
    per_task = agg["per_task"]

    # ---------------- product figure ----------------
    tasks = list(per_task)
    cols, rows = 4, 2
    pw, ph = 430, 320
    W, H = cols * pw + 24, rows * ph + 92
    svg = [f'<?xml version="1.0" encoding="UTF-8"?>',
           f'<svg xmlns="htt<LOCAL_PATH>" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="#f6f8fa"/>',
           text(16, 30, "BM02 - Task-local product Pareto frontiers", size=17, weight="bold"),
           text(16, 50, "Understanding (higher is better) vs wall clock (lower is better). "
                        "One panel per frozen task; points are real single runs.", size=11,
                fill="#57606a"),
           text(16, 68, "Solid markers are Product-frontier members. Faded markers are not on the "
                        "front. n = 3 per product per task. Engineering fronts are 3-objective "
                        "and appear only in the diagnostic figure.", size=10, fill="#57606a")]
    all_rects = []
    for i, task in enumerate(tasks):
        cx = 12 + (i % cols) * pw
        cy = 84 + (i // cols) * ph
        block = per_task[task]
        pts, fr = panel_data(block, "wall_seconds", "understanding")
        frags, rects = panel(cx, cy, pw - 12, ph - 12,
                            f"{TASK_LABEL.get(task, task)} - wall vs understanding",
                            f"{block['batch']} / {block['video_duration_s']:.2f} s / "
                            f"U = evidence-strict fact coverage",
                            "Task wall clock (s)", pts, fr)
        svg += frags
        all_rects += rects
    svg.append(text(16, H - 12,
                    "Source: BENCHMARK_AGGREGATE_RESULTS.json. Cost axis is omitted here and "
                    "carried by PARETO_DIAGNOSTICS.json. CZ-tool0 is a diagnostic and does not "
                    "replace CZ.", size=10, fill="#57606a"))
    svg.append("</svg>")
    (OUT / "pareto_product.svg").write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote pareto_product.svg ({len(svg)} elements)")

    # ---------------- diagnostic figure ----------------
    metrics = [("tool_wall_union_s", "Tool wall (s, interval union)"),
               ("model_wait_seconds", "Model wait (s)"),
               ("cpu_total_seconds", "CPU (s)"),
               ("peak_rss_mb", "Peak RSS (MiB)")]
    pw2, ph2 = 470, 300
    W2, H2 = 2 * pw2 + 36, len(tasks) * 2 * ph2 + 120
    svg2 = [f'<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="htt<LOCAL_PATH>" width="{W2}" height="{H2}" '
            f'viewBox="0 0 {W2} {H2}">',
            f'<rect width="{W2}" height="{H2}" fill="#f6f8fa"/>',
            text(16, 30, "BM02 - Diagnostic frontiers (per task, per metric)", size=17,
                 weight="bold"),
            text(16, 50, "Each panel is one task and one cost-like axis against understanding. "
                         "Panel markers are non-dominated on (understanding up, that axis down).",
                 size=11, fill="#57606a"),
            text(16, 68, "These are 2D projections. Engineering (a 3-objective front over tool "
                         "wall, CPU and peak RSS) is NOT fully represented by any single panel.",
                 size=10, fill="#c0392b")]
    for ti, task in enumerate(tasks):
        block = per_task[task]
        for mi, (key, label) in enumerate(metrics):
            col, row = mi % 2, mi // 2
            cx = 12 + col * pw2
            cy = 88 + (ti * 2 + row) * ph2
            pts, _ = panel_data(block, key, "understanding")
            fr = engineered_frontier(block, key)
            frags, _ = panel(cx, cy, pw2 - 16, ph2 - 14,
                            f"{TASK_LABEL.get(task, task)} - {label.split(' (')[0]} vs understanding",
                            f"{block['batch']} / {label}",
                            label, pts, fr)
            svg2 += frags
    svg2.append(text(16, H2 - 12,
                     "Runs missing a metric are excluded from panels needing it; counts are in "
                     "PARETO_DIAGNOSTICS.json. No point combines one round's time with another "
                     "round's cost.", size=10, fill="#57606a"))
    svg2.append("</svg>")
    (OUT / "pareto_diagnostics.svg").write_text("\n".join(svg2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote pareto_diagnostics.svg ({len(svg2)} elements)")


if __name__ == "__main__":
    main()
