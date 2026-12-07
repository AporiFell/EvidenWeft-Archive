"""Generate deterministic controlled synthetic videos for VisuReach-BM01.

Every video is rendered deterministically with PIL + FFmpeg (no audio track,
fixed CFR, explicit time_base=1/1000 via -video_track_timescale 1000) and
verified via ffprobe + SHA-256.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CORPUS_DIR = Path(__file__).resolve().parent.parent / "corpus" / "media"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


FONT_S = _font(20)
FONT_M = _font(28)
FONT_L = _font(40)
FONT_XL = _font(52)


def _ffprobe_info(path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate,time_base,nb_frames,duration",
        "-show_entries", "packet=pts,dts,duration",
        "-of", "json",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    stream = data["streams"][0]
    packets = data.get("packets", [])
    pts_list = [int(p["pts"]) for p in packets if "pts" in p]
    return {
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "r_frame_rate": stream["r_frame_rate"],
        "time_base": stream["time_base"],
        "frame_count": len(pts_list),
        "first_pts": pts_list[0] if pts_list else None,
        "last_pts": pts_list[-1] if pts_list else None,
        "duration_s": round(float(stream.get("duration", 0.0)), 3),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
    }


def _render_video(path: Path, width: int, height: int, fps: int, n_frames: int, frame_fn) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "16", "-preset", "fast",
        "-video_track_timescale", "1000",
        "-movflags", "+faststart",
        str(path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(n_frames):
            img = frame_fn(i, i / fps)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}) for {path}")
    return _ffprobe_info(path)


def _watermark(draw: ImageDraw.ImageDraw, width: int, label: str, t: float) -> None:
    draw.rectangle([width - 330, 12, width - 12, 46], fill=(25, 28, 36), outline=(90, 100, 120))
    draw.text((width - 320, 18), f"SYNTHETIC | {label} | {t:06.2f}s", fill=(210, 220, 235), font=FONT_S)


def gen_static_board(out: Path) -> dict:
    w, h, fps, dur = 1280, 720, 25, 24

    def draw_frame(idx: int, t: float) -> Image.Image:
        img = Image.new("RGB", (w, h), (236, 240, 244))
        d = ImageDraw.Draw(img)
        _watermark(d, w, "BM01-01", t)
        # Left specification board (static across all 24s)
        d.rounded_rectangle([50, 70, 580, 650], radius=12, fill=(252, 253, 255), outline=(60, 75, 95), width=3)
        d.text((80, 95), "STATION SPECIFICATION", fill=(20, 35, 60), font=FONT_L)
        d.line([80, 150, 550, 150], fill=(160, 175, 195), width=2)
        rows = [
            ("ASSET ID:", "LAB-7429"),
            ("CALIBRATED:", "2026-11-18"),
            ("VALVE-B TARGET:", "3.40 bar"),
            ("OPERATING MODE:", "NORMAL"),
        ]
        for k, (key, val) in enumerate(rows):
            y = 185 + k * 95
            d.text((85, y), key, fill=(85, 95, 110), font=FONT_M)
            d.text((85, y + 34), val, fill=(15, 25, 40), font=FONT_L)

        # Center gauge table (static)
        d.rounded_rectangle([620, 230, 1210, 650], radius=12, fill=(252, 253, 255), outline=(60, 75, 95), width=3)
        d.text((650, 255), "CHANNEL LOG (REFERENCE)", fill=(20, 35, 60), font=FONT_M)
        channels = [
            ("CH-1", "12.4 mV"),
            ("CH-2", "08.1 mV"),
            ("CH-3", "44.0 mV"),
            ("CH-4", "00.0 mV"),
        ]
        for k, (ch, reading) in enumerate(channels):
            y = 320 + k * 75
            d.rectangle([650, y, 1180, y + 58], fill=(242, 246, 250), outline=(195, 205, 218))
            d.text((675, y + 13), ch, fill=(35, 45, 60), font=FONT_M)
            d.text((920, y + 13), reading, fill=(10, 80, 140), font=FONT_M)

        # Top-right indicator C: GREEN 0-8s, AMBER 8-12s, GREEN 12-24s
        amber = 8.0 <= t < 12.0
        col = (225, 150, 20) if amber else (34, 140, 68)
        status = "HOLD" if amber else "READY"
        d.rounded_rectangle([620, 70, 930, 200], radius=12, fill=(30, 34, 42), outline=(90, 100, 115), width=3)
        d.text((642, 82), "INDICATOR-C", fill=(210, 215, 225), font=FONT_S)
        d.ellipse([648, 118, 708, 178], fill=col, outline=(240, 240, 240), width=2)
        d.text((730, 128), status, fill=col, font=FONT_L)
        return img

    return _render_video(out, w, h, fps, fps * dur, draw_frame)


def gen_micro_transient(out: Path) -> dict:
    w, h, fps, dur = 1280, 720, 25, 30

    def draw_frame(idx: int, t: float) -> Image.Image:
        img = Image.new("RGB", (w, h), (22, 26, 34))
        d = ImageDraw.Draw(img)
        _watermark(d, w, "BM01-02", t)

        # Left quiet console with two small badges S-03 and S-04
        d.rounded_rectangle([60, 80, 560, 640], radius=12, fill=(34, 40, 52), outline=(80, 92, 112), width=3)
        d.text((90, 105), "CONTROL PANEL", fill=(220, 228, 240), font=FONT_M)

        # S-03 transient: 14.20s <= t < 14.68s (frames 355..366)
        fault = 355 <= idx <= 366
        d.rectangle([90, 180, 520, 320], fill=(44, 50, 64), outline=(95, 108, 130), width=2)
        d.text((110, 195), "BADGE S-03", fill=(200, 210, 225), font=FONT_S)
        if fault:
            d.polygon([(145, 232), (112, 296), (178, 296)], fill=(225, 45, 35), outline=(255, 220, 210))
            d.text((205, 245), "E09", fill=(255, 110, 95), font=FONT_XL)
        else:
            d.rectangle([118, 234, 174, 290], fill=(34, 150, 72), outline=(210, 245, 220), width=2)
            d.text((205, 245), "OK", fill=(120, 235, 150), font=FONT_XL)

        # S-04 normal negative control: always OK
        d.rectangle([90, 370, 520, 510], fill=(44, 50, 64), outline=(95, 108, 130), width=2)
        d.text((110, 385), "BADGE S-04", fill=(200, 210, 225), font=FONT_S)
        d.rectangle([118, 424, 174, 480], fill=(34, 150, 72), outline=(210, 245, 220), width=2)
        d.text((205, 435), "OK", fill=(120, 235, 150), font=FONT_XL)

        # Right half: continuous high-salience distractor pendulum + rotating wheel
        d.rounded_rectangle([620, 80, 1220, 640], radius=12, fill=(28, 32, 42), outline=(75, 85, 105), width=3)
        d.text((650, 105), "AUXILIARY ROTOR (DISTRACTOR)", fill=(160, 172, 190), font=FONT_S)
        cx, cy, r = 920, 370, 180
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(95, 115, 145), width=6)
        angle = t * 2.4
        for spoke in range(4):
            a = angle + spoke * math.pi / 2
            x2 = cx + int(math.cos(a) * (r - 12))
            y2 = cy + int(math.sin(a) * (r - 12))
            d.line([cx, cy, x2, y2], fill=(235, 175, 45), width=14)
        px = cx + int(math.sin(t * 3.1) * 210)
        d.rectangle([px - 45, 575, px + 45, 615], fill=(70, 165, 235), outline=(220, 235, 255), width=2)
        return img

    return _render_video(out, w, h, fps, fps * dur, draw_frame)


def gen_occluded_swap(out: Path) -> dict:
    w, h, fps, dur = 1280, 720, 25, 28

    def draw_frame(idx: int, t: float) -> Image.Image:
        img = Image.new("RGB", (w, h), (232, 236, 242))
        d = ImageDraw.Draw(img)
        _watermark(d, w, "BM01-03", t)

        # Top distractor progress strip
        d.rectangle([60, 58, 1220, 96], fill=(40, 46, 58))
        prog = int(1140 * (t / dur))
        d.rectangle([70, 66, 70 + prog, 88], fill=(95, 175, 235))

        # Three trays
        tray_boxes = [
            (100, 230, 400, 560, "TRAY-1"),
            (490, 230, 790, 560, "TRAY-2"),
            (880, 230, 1180, 560, "TRAY-3"),
        ]
        for x1, y1, x2, y2, name in tray_boxes:
            d.rounded_rectangle([x1, y1, x2, y2], radius=14, fill=(250, 251, 253), outline=(55, 65, 80), width=4)
            d.text((x1 + 92, y1 + 18), name, fill=(30, 40, 55), font=FONT_M)

        post_state = t >= 14.0
        if not post_state:
            # Blue circle in TRAY-1
            d.ellipse([205, 345, 295, 435], fill=(35, 110, 220), outline=(15, 55, 130), width=4)
            # Gold square (axis aligned) in TRAY-2
            d.rectangle([598, 348, 682, 432], fill=(225, 175, 30), outline=(140, 100, 10), width=4)
        else:
            # Red scratch mark on TRAY-1 bottom-right rim
            d.line([335, 515, 382, 542], fill=(210, 45, 45), width=5)
            # Gold square rotated 45 deg + shifted right in TRAY-2
            cx, cy, rad = 675, 395, 58
            pts = [(cx, cy - rad), (cx + rad, cy), (cx, cy + rad), (cx - rad, cy)]
            d.polygon(pts, fill=(225, 175, 30), outline=(140, 100, 10))
            # Blue circle in TRAY-3
            d.ellipse([985, 345, 1075, 435], fill=(35, 110, 220), outline=(15, 55, 130), width=4)

        # Occlusion screen: slides down 9..10s, closed 10..18s, slides up 18..19s
        if 9.0 <= t < 19.0:
            if t < 10.0:
                frac = t - 9.0
            elif t < 18.0:
                frac = 1.0
            else:
                frac = 19.0 - t
            curtain_bot = 160 + int(450 * frac)
            d.rectangle([65, 160, 1215, curtain_bot], fill=(28, 32, 40), outline=(120, 130, 150), width=4)
            if curtain_bot > 320:
                d.text((445, (160 + curtain_bot) // 2 - 20), "OPAQUE SCREEN", fill=(230, 235, 245), font=FONT_L)

        return img

    return _render_video(out, w, h, fps, fps * dur, draw_frame)


def gen_multi_relation(out: Path) -> dict:
    w, h, fps, dur = 1280, 720, 25, 32

    def lerp(a: float, b: float, u: float) -> float:
        u = max(0.0, min(1.0, u))
        return a + (b - a) * u

    def draw_frame(idx: int, t: float) -> Image.Image:
        img = Image.new("RGB", (w, h), (242, 244, 248))
        d = ImageDraw.Draw(img)
        _watermark(d, w, "BM01-04", t)

        # Zone Z1 & Z2
        d.rounded_rectangle([80, 150, 440, 600], radius=14, fill=(226, 238, 250), outline=(45, 95, 165), width=4)
        d.text((100, 166), "ZONE Z1", fill=(30, 70, 130), font=FONT_M)
        d.rounded_rectangle([840, 150, 1200, 600], radius=14, fill=(235, 245, 230), outline=(45, 130, 70), width=4)
        d.text((860, 166), "ZONE Z2", fill=(30, 100, 50), font=FONT_M)

        # Token positions
        # D (purple hex): stationary in Z2
        dx, dy = 1090, 470
        # A (red circle): starts (190, 290) in Z1; during 12-18s shifts to (180, 410) in Z1
        if t < 12.0:
            ax, ay = 190, 290
        elif t < 18.0:
            ax, ay = lerp(190, 180, (t - 12.0) / 6.0), lerp(290, 410, (t - 12.0) / 6.0)
        else:
            ax, ay = 180, 410

        # B (cyan square): starts (220, 470) in Z1; 8-12s moves to (640, 470); 12-18s enters Z2 (960, 470)
        if t < 8.0:
            bx, by = 220, 470
        elif t < 12.0:
            bx, by = lerp(220, 640, (t - 8.0) / 4.0), 470
        elif t < 18.0:
            bx, by = lerp(640, 960, (t - 12.0) / 6.0), 470
        else:
            bx, by = 960, 470

        # C (yellow diamond): starts (640, 290); 4-8s moves to Z1 near A (270, 290); holds 8-12s;
        # 12-18s exits Z1 to (180, 220); 18-21s exits left off-screen (-80, 220)
        if t < 4.0:
            cx, cy = 640, 290
        elif t < 8.0:
            cx, cy = lerp(640, 270, (t - 4.0) / 4.0), 290
        elif t < 12.0:
            cx, cy = 270, 290
        elif t < 18.0:
            cx, cy = lerp(270, 180, (t - 12.0) / 6.0), lerp(290, 220, (t - 12.0) / 6.0)
        elif t < 21.0:
            cx, cy = lerp(180, -80, (t - 18.0) / 3.0), 220
        else:
            cx, cy = -80, 220

        # Draw A (red circle)
        r = 32
        d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=(215, 55, 50), outline=(110, 20, 20), width=3)
        d.text((ax - 9, ay - 16), "A", fill=(255, 255, 255), font=FONT_M)

        # Draw B (cyan square)
        d.rectangle([bx - r, by - r, bx + r, by + r], fill=(35, 175, 205), outline=(15, 95, 115), width=3)
        d.text((bx - 9, by - 16), "B", fill=(255, 255, 255), font=FONT_M)

        # Draw C (yellow diamond) if on screen
        if cx > -50:
            pts = [(cx, cy - 36), (cx + 36, cy), (cx, cy + 36), (cx - 36, cy)]
            d.polygon(pts, fill=(235, 185, 25), outline=(120, 90, 10))
            d.text((cx - 9, cy - 16), "C", fill=(20, 20, 20), font=FONT_M)

        # Draw D (purple hex)
        hex_pts = [(dx + 34 * math.cos(k * math.pi / 3), dy + 34 * math.sin(k * math.pi / 3)) for k in range(6)]
        d.polygon(hex_pts, fill=(135, 70, 190), outline=(70, 30, 110))
        d.text((dx - 9, dy - 16), "D", fill=(255, 255, 255), font=FONT_M)
        return img

    return _render_video(out, w, h, fps, fps * dur, draw_frame)


def gen_camera_pan_local(out: Path) -> dict:
    w, h, fps, dur = 1280, 720, 25, 30
    world_w = 2560

    def draw_station(d: ImageDraw.ImageDraw, x: int, name: str, val: str, badge: str, col: tuple[int, int, int]) -> None:
        d.rounded_rectangle([x, 150, x + 420, 580], radius=16, fill=(250, 252, 255), outline=(55, 65, 85), width=4)
        d.text((x + 30, 178), name, fill=(25, 35, 55), font=FONT_L)
        d.rectangle([x + 30, 250, x + 390, 390], fill=(28, 34, 44), outline=(90, 105, 125), width=3)
        d.text((x + 150, 288), val, fill=(240, 248, 255), font=FONT_XL)
        d.ellipse([x + 40, 440, x + 110, 510], fill=col, outline=(40, 45, 55), width=3)
        d.text((x + 140, 454), badge, fill=col, font=FONT_L)

    def draw_frame(idx: int, t: float) -> Image.Image:
        world = Image.new("RGB", (world_w, h), (222, 228, 236))
        d = ImageDraw.Draw(world)
        # Background grid lines so global optical flow is clearly visible during pan
        for gx in range(0, world_w, 160):
            d.line([gx, 0, gx, h], fill=(202, 210, 222), width=2)
        for gy in range(0, h, 160):
            d.line([0, gy, world_w, gy], fill=(202, 210, 222), width=2)

        draw_station(d, 180, "STATION M1", "45", "OK", (34, 145, 72))
        m2_changed = t >= 13.0
        draw_station(
            d, 1070, "STATION M2",
            "88" if m2_changed else "12",
            "HIGH" if m2_changed else "OK",
            (195, 40, 150) if m2_changed else (34, 145, 72),
        )
        draw_station(d, 1960, "STATION M3", "30", "IDLE", (40, 110, 210))

        # Camera x offset
        if t < 8.0:
            cam_x = 0
        elif t < 12.0:
            cam_x = int(640 * (t - 8.0) / 4.0)
        elif t < 19.0:
            cam_x = int(640 + 60 * (t - 12.0) / 7.0)
        elif t < 23.0:
            cam_x = int(700 + 580 * (t - 19.0) / 4.0)
        else:
            cam_x = 1280

        view = world.crop((cam_x, 0, cam_x + w, h))
        vd = ImageDraw.Draw(view)
        _watermark(vd, w, "BM01-05", t)
        return view

    return _render_video(out, w, h, fps, fps * dur, draw_frame)


def gen_same_endpoints(out_a: Path, out_b: Path) -> tuple[dict, dict]:
    w, h, fps, dur = 1280, 720, 25, 20

    def render_scene(t: float, valve_open_frac: float, fill_frac: float, pressure: int, test_lamp: bool) -> Image.Image:
        img = Image.new("RGB", (w, h), (235, 239, 245))
        d = ImageDraw.Draw(img)
        _watermark(d, w, "BM01-06", t)

        # Tank
        d.rectangle([160, 160, 480, 580], fill=(248, 250, 252), outline=(45, 55, 70), width=5)
        if fill_frac > 0:
            fh = int(410 * fill_frac)
            d.rectangle([165, 575 - fh, 475, 575], fill=(55, 145, 230))
        d.text((195, 115), f"TANK: {int(round(fill_frac * 100)):3d}%", fill=(20, 30, 45), font=FONT_L)

        # Valve V-1
        vx, vy = 720, 340
        d.ellipse([vx - 60, vy - 60, vx + 60, vy + 60], fill=(220, 226, 235), outline=(50, 60, 75), width=4)
        ang = valve_open_frac * (math.pi / 2)
        hx = int(math.cos(ang) * 75)
        hy = int(math.sin(ang) * 75)
        vcol = (34, 150, 70) if valve_open_frac > 0.5 else (200, 50, 45)
        d.line([vx - hx, vy - hy, vx + hx, vy + hy], fill=vcol, width=16)
        d.text((625, 210), "VALVE V-1: " + ("OPEN" if valve_open_frac > 0.5 else "CLOSED"), fill=vcol, font=FONT_M)

        # Gauge
        d.rounded_rectangle([940, 210, 1200, 350], radius=12, fill=(30, 36, 46), outline=(90, 100, 120), width=3)
        d.text((965, 224), "PRESSURE", fill=(190, 200, 215), font=FONT_S)
        d.text((965, 268), f"{pressure:03d} kPa", fill=(130, 230, 255), font=FONT_L)

        # Test lamp
        d.rounded_rectangle([940, 410, 1200, 530], radius=12, fill=(45, 50, 60), outline=(90, 100, 120), width=3)
        d.ellipse([965, 442, 1020, 497], fill=(245, 205, 35) if test_lamp else (80, 85, 95), outline=(220, 220, 220), width=2)
        d.text((1040, 452), "TEST" if test_lamp else "OFF", fill=(245, 205, 35) if test_lamp else (160, 165, 175), font=FONT_L)
        return img

    def draw_a(idx: int, t: float) -> Image.Image:
        # 0..2s and 18..20s identical baseline!
        if t < 2.0 or t >= 18.0:
            return render_scene(t, 0.0, 0.0, 0, False)
        if t < 5.0:
            u = (t - 2.0) / 3.0
            return render_scene(t, u, 0.0, 0, False)
        if t < 11.0:
            u = (t - 5.0) / 6.0
            return render_scene(t, 1.0, 0.80 * u, int(round(145 * u)), False)
        if t < 14.0:
            return render_scene(t, 1.0, 0.80, 145, False)
        u = 1.0 - (t - 14.0) / 4.0
        u = max(0.0, u)
        return render_scene(t, u, 0.80 * u, int(round(145 * u)), False)

    def draw_b(idx: int, t: float) -> Image.Image:
        # 0..2s and 18..20s identical baseline! Intermediate only brief test lamp 9.5..11.0s
        lamp = 9.5 <= t < 11.0
        return render_scene(t, 0.0, 0.0, 0, lamp)

    return (
        _render_video(out_a, w, h, fps, fps * dur, draw_a),
        _render_video(out_b, w, h, fps, fps * dur, draw_b),
    )


def gen_long_monitor(out: Path) -> dict:
    w, h, fps, dur = 960, 540, 10, 240

    def draw_frame(idx: int, t: float) -> Image.Image:
        img = Image.new("RGB", (w, h), (26, 30, 38))
        d = ImageDraw.Draw(img)
        _watermark(d, w, "BM01-07", t)

        # Clock
        mm = int(t // 60)
        ss = t % 60
        d.text((36, 22), f"MONITOR CLOCK  {mm:02d}:{ss:04.1f}", fill=(215, 225, 240), font=FONT_M)

        # Continuous conveyor distractor across top
        d.rectangle([40, 90, 920, 165], fill=(42, 48, 60), outline=(85, 95, 115), width=2)
        for k in range(6):
            bx = int((t * 90 + k * 155) % 920)
            if 40 <= bx <= 880:
                d.rectangle([bx, 105, bx + 42, 150], fill=(105, 125, 155))

        # Three calm checkpoints
        for k, cp in enumerate(("CP-1", "CP-2", "CP-3")):
            x1 = 60 + k * 295
            d.rounded_rectangle([x1, 210, x1 + 255, 360], radius=10, fill=(36, 42, 54), outline=(80, 95, 118), width=2)
            d.text((x1 + 88, 225), cp, fill=(195, 208, 225), font=FONT_M)

        # Target event ONLY at 162.4s <= t <= 167.0s (frames 1624..1670)
        if 162.4 <= t <= 167.0:
            # Blue crate in CP-2
            d.rectangle([435, 275, 535, 340], fill=(45, 140, 235), outline=(210, 235, 255), width=3)
            # Red-bordered alert card in lower-left dock
            d.rounded_rectangle([60, 390, 520, 505], radius=10, fill=(65, 20, 24), outline=(235, 55, 55), width=5)
            d.text((85, 405), "ALERT-47", fill=(255, 130, 125), font=FONT_L)
            d.text((85, 455), "CODE: K9M2", fill=(255, 240, 240), font=FONT_M)
        else:
            d.rounded_rectangle([60, 390, 520, 505], radius=10, fill=(32, 37, 47), outline=(70, 80, 98), width=2)
            d.text((85, 435), "DOCK IDLE", fill=(135, 145, 165), font=FONT_M)

        return img

    return _render_video(out, w, h, fps, fps * dur, draw_frame)


def main() -> None:
    specs = {}
    specs["corpus/media/bm01_static_board.mp4"] = gen_static_board(CORPUS_DIR / "corpus/media/bm01_static_board.mp4")
    specs["corpus/media/bm01_micro_transient.mp4"] = gen_micro_transient(CORPUS_DIR / "corpus/media/bm01_micro_transient.mp4")
    specs["corpus/media/bm01_occluded_swap.mp4"] = gen_occluded_swap(CORPUS_DIR / "corpus/media/bm01_occluded_swap.mp4")
    specs["corpus/media/bm01_multi_relation.mp4"] = gen_multi_relation(CORPUS_DIR / "corpus/media/bm01_multi_relation.mp4")
    specs["corpus/media/bm01_camera_pan_local.mp4"] = gen_camera_pan_local(CORPUS_DIR / "corpus/media/bm01_camera_pan_local.mp4")
    specs["corpus/media/bm01_same_endpoints_a.mp4"], specs["corpus/media/bm01_same_endpoints_b.mp4"] = gen_same_endpoints(
        CORPUS_DIR / "corpus/media/bm01_same_endpoints_a.mp4",
        CORPUS_DIR / "corpus/media/bm01_same_endpoints_b.mp4",
    )
    specs["corpus/media/bm01_long_monitor.mp4"] = gen_long_monitor(CORPUS_DIR / "corpus/media/bm01_long_monitor.mp4")
    meta_path = CORPUS_DIR.parent / "generated_media_meta.json"
    meta_path.write_text(json.dumps(specs, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(specs, indent=2))


if __name__ == "__main__":
    main()
