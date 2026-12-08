"""Run the archived ISI-02 MCP contract controls on Windows.

The original controls import Linux-only process telemetry. For this correctness
run, use the identical MCP calls and assertions but record wall time only; CPU
and RSS are measured separately by the Windows SDK replay runner.
"""
import argparse
import importlib
import os
from pathlib import Path
import sys
import tempfile
import types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--temp-root", type=Path, required=True)
    args = parser.parse_args()
    args.temp_root.mkdir(parents=True, exist_ok=True)
    tempfile.tempdir = str(args.temp_root.resolve())
    isi02 = Path(__file__).resolve().parents[2] / "isi-02" / "tools"
    sys.path.insert(0, str(isi02))
    # Only module initialization uses sysconf for Linux sampling constants.
    sys.modules["resource"] = types.ModuleType("resource")
    previous = getattr(os, "sysconf", None)
    os.sysconf = lambda _name: 100
    try:
        telemetry = importlib.import_module("telemetry")
    finally:
        if previous is None:
            del os.sysconf
        else:
            os.sysconf = previous

    def run_call(mcp, name, arguments):
        error, text, images, wall = mcp.call(name, arguments)
        return error, text, images, {"wall_s": round(wall, 5), "cpu_s": None,
                                    "peak_tree_rss_bytes": None, "rss_samples": 0}

    telemetry.run_call = run_call
    contracts = importlib.import_module("contracts")
    sys.argv = ["contracts.py", "--entry", str(args.entry), "--python", str(args.python),
                "--out", str(args.out)]
    contracts.main()


if __name__ == "__main__":
    main()
