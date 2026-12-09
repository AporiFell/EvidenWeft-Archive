"""Reset specific run-index entries back to `not_started` (after an invalidated attempt).

The run directory itself is never touched here; only the index status is reset so
the batch driver will execute a fresh attempt for that run id.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_ids", nargs="+")
    args = parser.parse_args()

    index = runner.load_index()
    for entry in index["plan"]:
        if entry["run_id"] in args.run_ids:
            for key in (
                "state",
                "stop",
                "started_at",
                "finished_at",
                "wall_seconds",
                "peak_proxy_cny",
                "tool_calls",
                "image_attachment_count",
                "session_id",
                "result_path",
                "receipts_path",
                "failure_reason",
            ):
                entry.pop(key, None)
            entry["status"] = "not_started"
            print(f"reset {entry['run_id']} -> not_started")
    runner.save_index(index)


if __name__ == "__main__":
    main()
