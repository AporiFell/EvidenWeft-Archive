"""Extract the exact source frames cited by condition-B claims, for offline review.

Uses source frame indices from the product's own delivery journal (not display-time
floats), and replicates the model's cited crop regions where a claim depends on a
magnified view.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path("<local-path>")
MEDIA = ROOT / "media" / "bm01_real_bottle_flip.webm"
OUT = ROOT / "evaluation" / "frames"
OUT.mkdir(parents=True, exist_ok=True)
FFMPEG = Path(
    "<local-path>"
    "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0.2-full_build/bin/ffmpeg.exe"
)

# source_frame -> (pts, label)
FRAMES = {
    207: (6910, "final"),
    102: (3406, "upright_label"),
    98: (3273, "torso_blur"),
    89: (2973, "descending_blur"),
    84: (2806, "reentry"),
    82: (2739, "gap_last"),
    62: (2072, "gap_mid"),
    51: (1705, "gap_first"),
    46: (1538, "release"),
    40: (1338, "raised"),
    23: (770, "held_below_hand"),
    17: (570, "first_appear"),
}

# (source_frame, native_xywh, scale, name) — mirrors cited derived crops
CROPS = [
    (102, (270, 260, 220, 190), 2, "crop_upright_label_3406"),
    (207, (290, 260, 210, 220), 3, "crop_final_label_6910"),
    (207, (240, 300, 100, 170), 3, "crop_final_left_hand_6910"),
    (207, (250, 250, 250, 220), 3, "crop_final_base_boundary_6910"),
    (17, (280, 340, 150, 140), 3, "crop_first_appear_570"),
]

for frame_index, (pts, label) in FRAMES.items():
    out = OUT / f"f{frame_index:03d}_pts{pts}_{label}.png"
    subprocess.run(
        [str(FFMPEG), "-y", "-v", "error", "-i", str(MEDIA),
         "-vf", f"select=eq(n\\,{frame_index})", "-frames:v", "1", str(out)],
        check=True,
    )
    print(f"{out.name} {out.stat().st_size}B")

for frame_index, box, scale, name in CROPS:
    source = OUT / next(p.name for p in OUT.glob(f"f{frame_index:03d}_*.png"))
    x, y, w, h = box
    out = OUT / f"{name}.png"
    subprocess.run(
        [str(FFMPEG), "-y", "-v", "error", "-i", str(source),
         "-vf", f"crop={w}:{h}:{x}:{y},scale={w * scale}:{h * scale}:flags=lanczos", str(out)],
        check=True,
    )
    print(f"{out.name} {out.stat().st_size}B ({w}x{h} x{scale} -> {w * scale}x{h * scale})")
