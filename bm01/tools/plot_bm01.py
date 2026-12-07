"""Generate SVG & PNG visualizations for VisuReach-BM01 (Benefit-Cost, Benefit-Time, Pareto Frontiers, Resources).

Zero third-party plotting dependency required (pure-Python SVG + Pillow PNG raster).
Follows METRIC_SPECIFICATION.md rules:
- Renders non-monotonic step curves for `observed_continuous` trajectories only.
- Never draws fabricated intermediate steps for `endpoint_only` or `late_ledger_only` runs (plots isolated markers only).
- Distinguishes Final Outcome Pareto Frontier vs In-Observation Achievable Frontier and flags false claims cleanly.
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent

COND_COLORS = {
    "A": "#2563eb",
    "B": "#7c3aed",
    "C": "#059669",
    "P1": "#d97706",
    "P2": "#db2777",
}


class Canvas:
    """Simultaneous crisp SVG + high-res PIL PNG drawer."""

    def __init__(self, width: int, height: int, bg: str = "#ffffff"):
        self.w = width
        self.h = height
        self.svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            'font-family="Segoe UI, Arial, sans-serif">',
            f'<rect x="0" y="0" width="{width}" height="{height}" fill="{bg}"/>',
        ]
        self.img = Image.new("RGB", (width, height), bg)
        self.draw = ImageDraw.Draw(self.img)
        try:
            self.font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 13)
            self.font_sm = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11)
            self.font_lg = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
        except Exception:
            self.font = ImageFont.load_default()
            self.font_sm = self.font
            self.font_lg = self.font

    def rect(self, x: float, y: float, w: float, h: float, fill: str = "none", stroke: str = "none", sw: float = 1.0, dash: str = "") -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.svg_parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{da}/>'
        )
        box = [int(round(x)), int(round(y)), int(round(x + w)), int(round(y + h))]
        if fill != "none":
            self.draw.rectangle(box, fill=fill)
        if stroke != "none":
            self.draw.rectangle(box, outline=stroke, width=max(1, int(round(sw))))

    def line(self, x1: float, y1: float, x2: float, y2: float, stroke: str = "#000000", sw: float = 1.5, dash: str = "") -> None:
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.svg_parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}"{da}/>'
        )
        self.draw.line([(x1, y1), (x2, y2)], fill=stroke, width=max(1, int(round(sw))))

    def polyline(self, pts: list[tuple[float, float]], stroke: str, sw: float = 2.0, dash: str = "") -> None:
        if len(pts) < 2:
            return
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.svg_parts.append(f'<polyline points="{pstr}" fill="none" stroke="{stroke}" stroke-width="{sw}"{da}/>')
        self.draw.line(pts, fill=stroke, width=max(1, int(round(sw))))

    def circle(self, cx: float, cy: float, r: float, fill: str = "#ffffff", stroke: str = "#000000", sw: float = 1.5) -> None:
        self.svg_parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
        box = [cx - r, cy - r, cx + r, cy + r]
        if fill != "none":
            self.draw.ellipse(box, fill=fill, outline=None if stroke == "none" else stroke, width=max(1, int(round(sw))))
        elif stroke != "none":
            self.draw.ellipse(box, outline=stroke, width=max(1, int(round(sw))))

    def diamond(self, cx: float, cy: float, r: float, fill: str = "none", stroke: str = "#000000", sw: float = 1.8) -> None:
        pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.svg_parts.append(f'<polygon points="{pstr}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        self.draw.polygon(pts, fill=None if fill == "none" else fill, outline=None if stroke == "none" else stroke)

    def cross(self, cx: float, cy: float, r: float, stroke: str = "#dc2626", sw: float = 2.0) -> None:
        self.line(cx - r, cy - r, cx + r, cy + r, stroke=stroke, sw=sw)
        self.line(cx - r, cy + r, cx + r, cy - r, stroke=stroke, sw=sw)

    def text(self, x: float, y: float, txt: str, fill: str = "#111827", size: int = 12, anchor: str = "start", bold: bool = False) -> None:
        fw = ' font-weight="bold"' if bold else ""
        self.svg_parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" text-anchor="{anchor}"{fw}>{html.escape(txt)}</text>'
        )
        fnt = self.font_lg if size >= 15 else (self.font_sm if size <= 11 else self.font)
        pil_anchor = {"start": "ls", "middle": "ms", "end": "rs"}.get(anchor, "ls")
        try:
            self.draw.text((x, y), txt, fill=fill, font=fnt, anchor=pil_anchor)
        except Exception:
            self.draw.text((x, max(0, y - size)), txt, fill=fill, font=fnt)

    def save(self, stem: Path) -> None:
        stem.parent.mkdir(parents=True, exist_ok=True)
        svg_path = stem.with_suffix(".svg")
        png_path = stem.with_suffix(".png")
        svg_path.write_text("\n".join(self.svg_parts) + "\n</svg>\n", encoding="utf-8")
        self.img.save(png_path)


def draw_legend(c: Canvas, x: float, y: float) -> None:
    cx = x
    for cond, col in COND_COLORS.items():
        c.line(cx, y, cx + 18, y, stroke=col, sw=2.6)
        c.circle(cx + 9, y, 3.5, fill=col, stroke=col, sw=1)
        c.text(cx + 24, y + 4, cond, size=12, bold=True)
        cx += 62
    c.circle(cx + 6, y, 4.5, fill="#ffffff", stroke="#374151", sw=1.6)
    c.text(cx + 15, y + 4, "Final endpoint (no continuous intermediate ledger)", size=11, fill="#4b5563")
    c.cross(cx + 315, y, 4.5, stroke="#dc2626", sw=2.0)
    c.text(cx + 324, y + 4, "False claim checkpoint (Refuted/Overclaimed)", size=11, fill="#b91c1c")


def plot_benefit_curves(report: dict, out_dir: Path, axis_mode: str) -> None:
    """axis_mode: 'cost' or 'time'."""
    is_cost = axis_mode == "cost"
    x_limit = float(report["normalization"]["b_ref_cny"] if is_cost else report["normalization"]["t_ref_s"])
    title = (
        f"VisuReach-BM01 Benefit-Cost Curves & Normalized AUBC (B_ref = CNY {x_limit:.2f})"
        if is_cost
        else f"VisuReach-BM01 Benefit-Time Curves & Normalized AUBT (T_ref = {x_limit:.0f}s)"
    )
    x_label = "Cumulative Proxy Cost (CNY)" if is_cost else "Elapsed Wall Time (s)"

    runs = report["runs"]
    tasks = sorted({r["task_id"] for r in runs})
    cols = 2
    rows = max(1, (len(tasks) + 1) // 2)
    pw, ph = 540, 310
    pad_l, pad_t = 40, 72
    c = Canvas(cols * pw + 60, rows * ph + 110)
    c.text(c.w / 2, 30, title, size=17, anchor="middle", bold=True)
    draw_legend(c, 50, 52)

    for i, tid in enumerate(tasks):
        gx = pad_l + (i % cols) * pw
        gy = pad_t + (i // cols) * ph
        ax_l, ax_r, ax_t, ax_b = gx + 55, gx + pw - 22, gy + 36, gy + ph - 48
        aw, ah = ax_r - ax_l, ax_b - ax_t
        c.rect(ax_l, ax_t, aw, ah, fill="#f9fafb", stroke="#d1d5db", sw=1)
        c.text(ax_l + aw / 2, gy + 20, tid, size=13, anchor="middle", bold=True)

        # Gridlines
        for yt in (0.0, 0.25, 0.5, 0.75, 1.0):
            yy = ax_b - yt * ah
            c.line(ax_l, yy, ax_r, yy, stroke="#e5e7eb", sw=1)
            c.text(ax_l - 8, yy + 4, f"{yt:.2f}", size=10, anchor="end", fill="#4b5563")
        for k in range(5):
            xv = x_limit * k / 4.0
            xx = ax_l + (xv / x_limit) * aw
            c.line(xx, ax_t, xx, ax_b, stroke="#e5e7eb", sw=1)
            lbl = f"{xv:.2f}" if is_cost else f"{xv:.0f}s"
            c.text(xx, ax_b + 16, lbl, size=10, anchor="middle", fill="#4b5563")
        c.text(ax_l + aw / 2, ax_b + 33, x_label, size=11, anchor="middle", fill="#374151")

        sub = [r for r in runs if r["task_id"] == tid]
        note_y = ax_b - 10
        for r in reversed(sub):
            cond = r["condition"]
            col = COND_COLORS.get(cond, "#111827")
            comp = r["process_observability"]
            cps = r["curves"]["checkpoints"]
            if r["curve_integrable"] and cps:
                # Non-monotonic right-continuous step curve (step_hold_assumption)
                pts = [(ax_l, ax_b)]
                prev_y = ax_b
                for cp in cps:
                    xv = min(float(cp["cost_cny"] if is_cost else cp["t_s"]), x_limit)
                    uv = float(cp["supported_fact_coverage"])
                    px = ax_l + (xv / x_limit) * aw
                    py = ax_b - uv * ah
                    pts.append((px, prev_y))
                    pts.append((px, py))
                    prev_y = py
                if r["reliability"]["natural_completion"]:
                    pts.append((ax_r, prev_y))
                is_sparse = comp == "sparse_contemporaneous_checkpoints"
                c.polyline(pts, stroke=col, sw=2.3, dash="6,3" if is_sparse else "")
                for cp in cps:
                    xv = min(float(cp["cost_cny"] if is_cost else cp["t_s"]), x_limit)
                    px = ax_l + (xv / x_limit) * aw
                    py = ax_b - float(cp["supported_fact_coverage"]) * ah
                    c.circle(px, py, 3.2, fill=col, stroke="#ffffff", sw=0.8)
                    if cp["false_claims"] > 0:
                        c.cross(px, py, 5.5, stroke="#dc2626", sw=2.0)
                auc_val = r["curves"]["aubc_norm_1_0_cny"] if is_cost else r["curves"]["aubt_norm_900s"]
                tag = " (sparse ZOH)" if is_sparse else ""
                c.text(ax_r - 8, note_y, f"{cond}: AUC={auc_val:.3f}{tag}" + (" [err!]" if r["understanding"]["false_claims_total"] > 0 else ""), size=10, fill=col, anchor="end", bold=True)
                note_y -= 13
            else:
                # Isolated endpoint only (NEVER invent steps!)
                fx = min(float(r["cost"]["peak_proxy_cny"] if is_cost else r["speed"]["wall_seconds"]), x_limit)
                fu = float(r["understanding"]["supported_fact_coverage"] or 0.0)
                px = ax_l + (fx / x_limit) * aw
                py = ax_b - fu * ah
                if comp == "incomplete":
                    c.cross(px, py, 5.5, stroke=col, sw=2.2)
                    c.text(ax_r - 8, note_y, f"{cond}: incomplete ({comp})", size=10, fill=col, anchor="end")
                else:
                    c.circle(px, py, 5.0, fill="#ffffff", stroke=col, sw=2.0)
                    c.text(ax_r - 8, note_y, f"{cond}: {comp} (AUC N/A)", size=10, fill=col, anchor="end")
                note_y -= 13

    c.save(out_dir / ("benefit_cost_by_task" if is_cost else "benefit_time_by_task"))


def plot_pareto(report: dict, out_dir: Path) -> None:
    pareto = report["pareto_by_task"]
    tasks = sorted(pareto.keys())
    cols = 2
    rows = max(1, (len(tasks) + 1) // 2)
    pw, ph = 540, 320
    pad_l, pad_t = 40, 74
    c = Canvas(cols * pw + 60, rows * ph + 110)
    c.text(c.w / 2, 30, "3-Objective Pareto Frontiers: Standard vs Zero-Error Strict & Final vs Achievable", size=16, anchor="middle", bold=True)
    c.text(c.w / 2, 50, "Bold Ring = Standard Final Pareto (*S) | Outer GreenHalo = Zero-Error Strict Pareto (*Z) | Diamond = Achievable Frontier | Red X = False Claims > 0", size=11, anchor="middle", fill="#4b5563")

    for i, tid in enumerate(tasks):
        pinfo = pareto[tid]
        final_pts = pinfo["final_outcome_candidates"]
        ach_pts = pinfo["in_observation_achievable_standard_pareto"]
        all_t = [x["t_s"] for x in final_pts + ach_pts] or [100.0]
        all_c = [x["c_cny"] for x in final_pts + ach_pts] or [1.0]
        max_t = max(all_t) * 1.12
        max_c = max(all_c) * 1.15

        gx = pad_l + (i % cols) * pw
        gy = pad_t + (i // cols) * ph
        ax_l, ax_r, ax_t, ax_b = gx + 60, gx + pw - 22, gy + 36, gy + ph - 48
        aw, ah = ax_r - ax_l, ax_b - ax_t
        c.rect(ax_l, ax_t, aw, ah, fill="#f9fafb", stroke="#d1d5db", sw=1)
        c.text(ax_l + aw / 2, gy + 20, f"{tid} (min Time, min Cost, max U)", size=12, anchor="middle", bold=True)

        for k in range(5):
            xv = max_t * k / 4.0
            xx = ax_l + (xv / max_t) * aw
            c.line(xx, ax_t, xx, ax_b, stroke="#e5e7eb", sw=1)
            c.text(xx, ax_b + 16, f"{xv:.0f}s", size=10, anchor="middle", fill="#4b5563")
            yv = max_c * k / 4.0
            yy = ax_b - (yv / max_c) * ah
            c.line(ax_l, yy, ax_r, yy, stroke="#e5e7eb", sw=1)
            c.text(ax_l - 8, yy + 4, f"{yv:.2f}", size=10, anchor="end", fill="#4b5563")
        c.text(ax_l + aw / 2, ax_b + 33, "Elapsed Time (s)", size=11, anchor="middle")
        c.text(ax_l - 42, ax_t + ah / 2, "CNY", size=11, anchor="middle")

        ach_sorted = sorted(ach_pts, key=lambda x: x["t_s"])
        if len(ach_sorted) >= 2:
            c.polyline(
                [(ax_l + (pt["t_s"] / max_t) * aw, ax_b - (pt["c_cny"] / max_c) * ah) for pt in ach_sorted],
                stroke="#6b7280",
                sw=1.4,
                dash="5,4",
            )
        for pt in ach_sorted:
            px = ax_l + (pt["t_s"] / max_t) * aw
            py = ax_b - (pt["c_cny"] / max_c) * ah
            col = COND_COLORS.get(pt["condition"], "#374151")
            c.diamond(px, py, 6.5, fill="none", stroke=col, sw=1.8)
            c.text(px + 8, py - 4, f"{pt['condition']}({pt['u']:.2f})", size=9, fill="#4b5563")

        for pt in final_pts:
            px = ax_l + (pt["t_s"] / max_t) * aw
            py = ax_b - (pt["c_cny"] / max_c) * ah
            col = COND_COLORS.get(pt["condition"], "#111827")
            is_std = pt["is_standard_pareto"]
            is_zero = pt["is_zero_error_strict_pareto"]
            if is_zero:
                c.circle(px, py, 10.5, fill="none", stroke="#059669", sw=2.0)
            c.circle(px, py, 7.5 if (is_std or is_zero) else 5.5, fill=col, stroke="#111827" if is_std else "#ffffff", sw=2.2 if is_std else 1.0)
            if pt["false_claims"] > 0:
                c.cross(px, py, 8.0, stroke="#dc2626", sw=2.2)
            tags = []
            if is_std:
                tags.append("S")
            if is_zero:
                tags.append("Z")
            lbl = f"{pt['condition']}*[{','.join(tags)}] U={pt['u']:.2f}" if tags else f"{pt['condition']}"
            c.text(px + 11, py + 4, lbl, size=10, fill=col, bold=bool(tags))

    c.save(out_dir / "pareto_final_vs_achievable")


def plot_latency_and_resources(report: dict, out_dir: Path) -> None:
    by_cond = report["by_condition"]
    conds = [k for k in ("A", "B", "C", "P1", "P2") if k in by_cond]
    c = Canvas(1120, 440)
    c.text(560, 30, "Condition Latency (First Image / Valid Evidence / RTF) & Storage Footprint (Persistent vs Rebuildable Cache)", size=15, anchor="middle", bold=True)

    # Panel 1: Mean First Image vs First Valid Evidence latency (s)
    l1, r1, t1, b1 = 75, 520, 75, 360
    c.rect(l1, t1, r1 - l1, b1 - t1, fill="#f9fafb", stroke="#d1d5db", sw=1)
    c.text((l1 + r1) / 2, 60, "Mean First Image vs First Valid Evidence Latency (s) + Mean RTF", size=12, anchor="middle", bold=True)
    max_lat = max([by_cond[k].get("mean_first_valid_evidence_s") or 10.0 for k in conds] + [100.0]) * 1.2
    for g in range(5):
        yv = max_lat * g / 4.0
        yy = b1 - (yv / max_lat) * (b1 - t1)
        c.line(l1, yy, r1, yy, stroke="#e5e7eb", sw=1)
        c.text(l1 - 6, yy + 4, f"{yv:.0f}s", size=10, anchor="end", fill="#4b5563")

    slot_w = (r1 - l1) / max(1, len(conds))
    for i, cond in enumerate(conds):
        d = by_cond[cond]
        cx = l1 + (i + 0.5) * slot_w
        v1 = d.get("mean_first_image_s") or 0.0
        v2 = d.get("mean_first_valid_evidence_s") or 0.0
        h1 = (v1 / max_lat) * (b1 - t1)
        h2 = (v2 / max_lat) * (b1 - t1)
        c.rect(cx - 24, b1 - h1, 20, h1, fill="#60a5fa", stroke="#1d4ed8", sw=1)
        c.rect(cx + 2, b1 - h2, 20, h2, fill="#34d399", stroke="#047857", sw=1)
        c.text(cx - 14, b1 - h1 - 5, f"{v1:.0f}s", size=9, anchor="middle")
        c.text(cx + 12, b1 - h2 - 5, f"{v2:.0f}s", size=9, anchor="middle")
        c.text(cx, b1 + 16, cond, size=12, anchor="middle", bold=True)
        c.text(cx, b1 + 32, f"RTF={d['mean_rtf']:.2f}", size=10, anchor="middle", fill="#4b5563")
    c.rect(l1 + 12, t1 + 10, 12, 12, fill="#60a5fa", stroke="#1d4ed8")
    c.text(l1 + 29, t1 + 20, "1st Image Delivery", size=10)
    c.rect(l1 + 150, t1 + 10, 12, 12, fill="#34d399", stroke="#047857")
    c.text(l1 + 167, t1 + 20, "1st Valid Evidence", size=10)

    # Panel 2: Persistent Data vs Rebuildable Cache (MiB)
    l2, r2, t2, b2 = 605, 1080, 75, 360
    c.rect(l2, t2, r2 - l2, b2 - t2, fill="#f9fafb", stroke="#d1d5db", sw=1)
    c.text((l2 + r2) / 2, 60, "Total Disk Footprint by Condition (MiB; CPU/Peak RSS logged in R2)", size=12, anchor="middle", bold=True)
    max_mb = max([(by_cond[k]["total_persistent_data_bytes"] + by_cond[k]["total_rebuildable_cache_bytes"]) / (1024 * 1024) for k in conds] + [100.0]) * 1.15
    for g in range(5):
        yv = max_mb * g / 4.0
        yy = b2 - (yv / max_mb) * (b2 - t2)
        c.line(l2, yy, r2, yy, stroke="#e5e7eb", sw=1)
        c.text(l2 - 6, yy + 4, f"{yv:.0f}M", size=10, anchor="end", fill="#4b5563")
    slot_w2 = (r2 - l2) / max(1, len(conds))
    for i, cond in enumerate(conds):
        d = by_cond[cond]
        cx = l2 + (i + 0.5) * slot_w2
        pm = d["total_persistent_data_bytes"] / (1024 * 1024)
        cm = d["total_rebuildable_cache_bytes"] / (1024 * 1024)
        hp = (pm / max_mb) * (b2 - t2)
        hc = (cm / max_mb) * (b2 - t2)
        c.rect(cx - 18, b2 - hp, 36, hp, fill="#3b82f6", stroke="#1e40af", sw=1)
        c.rect(cx - 18, b2 - hp - hc, 36, hc, fill="#f59e0b", stroke="#b45309", sw=1)
        c.text(cx, b2 - hp - hc - 6, f"{pm + cm:.1f} MiB", size=10, anchor="middle")
        c.text(cx, b2 + 16, cond, size=12, anchor="middle", bold=True)
        c.text(cx, b2 + 32, f"data={pm:.1f}M", size=10, anchor="middle", fill="#4b5563")
    c.rect(l2 + 12, t2 + 10, 12, 12, fill="#3b82f6", stroke="#1e40af")
    c.text(l2 + 29, t2 + 20, "Persistent data/", size=10)
    c.rect(l2 + 135, t2 + 10, 12, 12, fill="#f59e0b", stroke="#b45309")
    c.text(l2 + 152, t2 + 20, "Rebuildable cache/ & watch-data/", size=10)

    c.save(out_dir / "latency_and_resources")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, default=ROOT / "evaluations" / "round1_metrics" / "bm01_metrics_report.json")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "plots" / "round1")
    args = ap.parse_args()

    rep = json.loads(args.report.read_text(encoding="utf-8"))
    plot_benefit_curves(rep, args.out_dir, "cost")
    plot_benefit_curves(rep, args.out_dir, "time")
    plot_pareto(rep, args.out_dir)
    plot_latency_and_resources(rep, args.out_dir)
    print(f"Generated 8 SVG+PNG plots under {args.out_dir}")


if __name__ == "__main__":
    main()
