"""Static overlap check for the generated SVGs.

No SVG rasteriser is installed, so "does it render" cannot be answered by looking
at a picture. What can be checked mechanically is the thing that actually breaks
these figures: text boxes colliding or running outside their panel.

This parses the SVG, estimates each text element's bounding box from its x, y,
font-size, anchor and character count, then reports:
  * texts whose box overlaps another text box in the same panel;
  * texts that extend beyond the figure bounds;
  * circles drawn outside their panel.

It is an estimate, not a render. It is reported as such.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(r"<LOCAL_WORKSPACE>")
NS = "{htt<LOCAL_PATH>"
CHAR_W = 0.55  # average glyph width as a fraction of font size


def boxes(path: Path):
    tree = ET.parse(path)
    root = tree.getroot()
    W, H = float(root.get("width")), float(root.get("height"))
    texts, circles, panels = [], [], []
    for el in root.iter():
        tag = el.tag.replace(NS, "")
        if tag == "text":
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            size = float(el.get("font-size", 11))
            anchor = el.get("text-anchor", "start")
            s = "".join(el.itertext())
            w = len(s) * size * CHAR_W
            if anchor == "middle":
                x0 = x - w / 2
            elif anchor == "end":
                x0 = x - w
            else:
                x0 = x
            rotated = "rotate" in (el.get("transform") or "")
            if rotated:
                # vertical label: swap extents
                texts.append({"s": s, "x0": x - size * 0.5, "y0": y - w,
                              "x1": x + size * 0.5, "y1": y, "size": size})
            else:
                texts.append({"s": s, "x0": x0, "y0": y - size * 0.9,
                              "x1": x0 + w, "y1": y + size * 0.25, "size": size})
        elif tag == "circle":
            circles.append((float(el.get("cx", 0)), float(el.get("cy", 0))))
        elif tag == "rect" and el.get("rx") is not None:
            panels.append((float(el.get("x", 0)), float(el.get("y", 0)),
                           float(el.get("width", 0)), float(el.get("height", 0))))
    return W, H, texts, circles, panels


def overlap(a, b):
    return not (a["x1"] <= b["x0"] or b["x1"] <= a["x0"]
                or a["y1"] <= b["y0"] or b["y1"] <= a["y0"])


def check(name: str) -> bool:
    path = OUT / name
    W, H, texts, circles, panels = boxes(path)
    problems = []

    outside = [t for t in texts
               if t["x0"] < -2 or t["y0"] < -2 or t["x1"] > W + 2 or t["y1"] > H + 2]
    for t in outside:
        problems.append(f"text outside figure: {t['s'][:40]!r} "
                        f"box=({t['x0']:.0f},{t['y0']:.0f})-({t['x1']:.0f},{t['y1']:.0f})")

    # Only compare texts inside the same panel to avoid false positives across panels.
    def panel_of(t):
        mx, my = (t["x0"] + t["x1"]) / 2, (t["y0"] + t["y1"]) / 2
        for i, (px, py, pw, ph) in enumerate(panels):
            if px <= mx <= px + pw and py <= my <= py + ph:
                return i
        return -1

    grouped: dict[int, list] = {}
    for t in texts:
        grouped.setdefault(panel_of(t), []).append(t)
    for idx, group in grouped.items():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                if overlap(group[i], group[j]):
                    problems.append(
                        f"overlap in panel {idx}: {group[i]['s'][:28]!r} <-> {group[j]['s'][:28]!r}")

    stray = []
    for cx, cy in circles:
        inside = any(px <= cx <= px + pw and py <= cy <= py + ph for px, py, pw, ph in panels)
        if not inside:
            stray.append((cx, cy))

    print(f"\n{name}: {W:.0f}x{H:.0f}, {len(texts)} texts, {len(circles)} circles, "
          f"{len(panels)} panels")
    print(f"  texts outside figure : {len(outside)}")
    print(f"  text overlaps        : {sum(1 for p in problems if p.startswith('overlap'))}")
    print(f"  circles outside panel: {len(stray)}")
    for p in problems[:12]:
        print("    -", p)
    ok = not problems and not stray
    print(f"  verdict: {'PASS' if ok else 'FAIL'}")
    return ok


def main() -> None:
    ok = all([check("pareto_product.svg"), check("pareto_diagnostics.svg")])
    print("\nnote: this is a static geometry estimate, not a rendered screenshot.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
