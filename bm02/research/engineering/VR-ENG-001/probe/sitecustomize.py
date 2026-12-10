"""Opt-in cProfile on the demand bridge only. The frozen sources are untouched."""
import atexit
import cProfile
import os
import sys
from pathlib import Path

if os.environ.get("VR_PROFILE_DIR") and sys.argv[0].endswith("ic01_bridge.py") and "demand" in " ".join(sys.argv[1:]):
    profiler = cProfile.Profile()
    target = Path(os.environ["VR_PROFILE_DIR"]) / f"{os.getpid()}.prof"
    atexit.register(profiler.dump_stats, str(target))
    profiler.enable()
