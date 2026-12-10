"""BM02-08 batch runner entry point.

Rebinds the batch-scoped constants on the shared, already-verified BM02-01 runner
rather than forking it, so BM02-08 uses exactly the isolation, receipts, route
verification, watchdog and index code that produced BM02-01/02/07.

Batch identity: M09_real_bottle_flip (6.91 s real footage), two frozen tasks on
the SAME video, 3 products x 3 rounds x 2 tasks = 18 formal observations.

Frozen rotation from the task text:
  T09  R1 C -> P1 -> P2, R2 P1 -> P2 -> C, R3 P2 -> C -> P1   (shift 0)
  T11  R1 P1 -> P2 -> C, R2 P2 -> C -> P1, R3 C -> P1 -> P2   (shift 1)

T09 completes all nine runs before T11 starts, so a T09 checkpoint exists before
any T11 observation. The runner's ordered_plan() iterates TASKS in order, which
gives exactly that grouping.

CRITICAL: T09 and T11 share one video. The runner already gives every run a fresh
process, a fresh session and its own cold cache directory, so no index, attachment
store or session state can cross between them. Nothing else is needed — but the
per-run cache isolation must not be relaxed for this batch.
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

# The real CC BY-SA 4.0 clip. Staged from the private local copy whose SHA-256
# matches the frozen manifest exactly; never re-encoded, cropped or substituted.
runner.MEDIA = BATCH_ROOT / "media" / "bm01_real_bottle_flip.webm"
runner.MEDIA_SHA256 = "9468eefac873f6c065b57c3f61f3d62ee89e35581881eedafb00c15092d72789"
runner.MEDIA_DURATION_S = 6.91
runner.MEDIA_FRAME_COUNT = 208
# This source's first frame is at pts=3, not 0 (frozen manifest first_pts=3).
runner.MEDIA_FIRST_PTS = 3

runner.TASKS = ["T09_real_bottle_flip", "T11_m09_competing_trajectory"]
runner.TASK_MANIFEST_EXTRACT = BATCH_ROOT / "tools" / "bm02_08_tasks.json"
runner.TASK_ROUND_SHIFT = {
    "T09_real_bottle_flip": 0,
    "T11_m09_competing_trajectory": 1,
}

runner.PREFLIGHT_PROBE = BATCH_ROOT / "tools" / "bm02_08_preflight_probe.mjs"

assert runner.ROUTE == {
    "provider": "deepseek-account",
    "model": "deepseek-flash",
    "reasoningEffort": "max",
    "maxTokens": 32768,
}, "observation route must match BM02-01/02/07 exactly"

assert runner.MEDIA.exists(), f"media missing: {runner.MEDIA}"

if __name__ == "__main__":
    runner.main()
