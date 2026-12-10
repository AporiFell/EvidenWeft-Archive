"""Independently select delivered source ordinals and compare full RGB pixels."""
from hashlib import sha256
from pathlib import Path
import subprocess

from PIL import Image


def check_native_pixels(cache, media):
    paths = sorted((p for p in Path(cache).rglob("frame_*.png") if p.parent.name == "native"),
                   key=lambda p: int(p.stem.split("_")[-1]))
    ordinals = [int(p.stem.split("_")[-1]) for p in paths]
    assert ordinals and len(ordinals) == len(set(ordinals))
    select = "+".join(f"eq(n,{i})" for i in ordinals)
    cmd = ["ffmpeg", "-v", "error", "-i", str(media), "-map", "0:v:0", "-vf", f"select='{select}'",
           "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    reports = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as decoder:
        for ordinal, path in zip(ordinals, paths, strict=True):
            with Image.open(path) as image:
                native = image.convert("RGB").tobytes()
                source = decoder.stdout.read(image.width * image.height * 3)
                assert len(source) == len(native)
                reports.append({"ordinal": ordinal, "native_rgb": sha256(native).hexdigest(),
                                "source_rgb": sha256(source).hexdigest(), "equal": source == native})
        assert not decoder.stdout.read(1)
        assert decoder.wait() == 0
    return reports
