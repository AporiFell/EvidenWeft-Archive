"""Profile only the D5 demand child. Keep imports and algorithm unchanged."""
import atexit
import cProfile
import json
import os
from pathlib import Path
import sys
from time import perf_counter

directory = os.environ.get("VR006_PROFILE_DIR")
if directory and sys.argv[0].endswith("ic01_bridge.py") and sys.argv[1:2] == ["demand_compute"]:
    request = json.loads(Path(sys.argv[2]).read_bytes())
    if request.get("dimensions") == ["D5"]:
        profiler = cProfile.Profile()
        start = perf_counter()
        path = Path(directory) / str(os.getpid())

        @atexit.register
        def save():
            profiler.disable()
            elapsed = perf_counter() - start
            before_dump = perf_counter()
            profiler.dump_stats(str(path.with_suffix(".prof")))
            path.with_suffix(".meta").write_text(json.dumps({
                "profile_interval_s": elapsed,
                "dump_wall_s": perf_counter() - before_dump,
            }))

        profiler.enable()
