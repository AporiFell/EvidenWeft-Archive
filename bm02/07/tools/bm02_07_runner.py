"""BM02-07 batch runner entry point.

Rebinds the batch-scoped constants on the shared, already-verified BM02-01 runner
instead of forking it, so BM02-07 uses exactly the isolation, receipts, route
verification, watchdog and index code that produced BM02-01 and BM02-02.

Batch identity: M08_long_monitor (240 s), T08_long_localization, 3 products x 3
rounds = 9 formal observations. Rotation R1 C/P1/P2, R2 P1/P2/C, R3 P2/C/P1.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BM01_TOOLS = Path("<LOCAL_WORKSPACE>")
sys.path.insert(0, str(BM01_TOOLS))

import bm02_runner as runner  # noqa: E402

BATCH_ROOT = Path("<LOCAL_WORKSPACE>")

runner.BM02_ROOT = BATCH_ROOT
runner.RUNS_ROOT = BATCH_ROOT / "runs"
runner.PREFLIGHT_ROOT = BATCH_ROOT / "preflight"
runner.RUN_INDEX = BATCH_ROOT / "RUN_INDEX.json"
runner.LOG_DIR = BATCH_ROOT / "logs"

runner.MEDIA = Path("<PUBLIC_ARCHIVE_REPO>")
runner.MEDIA_SHA256 = "02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799"
runner.MEDIA_DURATION_S = 240.0
runner.MEDIA_FRAME_COUNT = 2400

runner.TASKS = ["T08_long_localization"]
runner.TASK_MANIFEST_EXTRACT = BATCH_ROOT / "tools" / "bm02_07_tasks.json"
runner.TASK_ROUND_SHIFT = {"T08_long_localization": 0}

# Same stricter probe BM02-02 introduced: it snapshots the tool surface before
# and after dynamic activation and applies the leak assertions to both.
runner.PREFLIGHT_PROBE = BATCH_ROOT / "tools" / "bm02_07_preflight_probe.mjs"

assert runner.ROUTE == {
    "provider": "deepseek-account",
    "model": "deepseek-flash",
    "reasoningEffort": "max",
    "maxTokens": 32768,
}, "observation route must match BM02-01/02 exactly"

if __name__ == "__main__":
    runner.main()
