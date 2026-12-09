"""BM02-02 batch configuration and runner entry point.

BM02-02 reuses the verified BM02-01 runner verbatim. Rather than forking it —
which would let the two batches drift apart — this module rebinds the batch
scoped constants on the imported runner, then calls the same functions.

What changes for BM02-02 and why:

* `BM02_ROOT` / `RUNS_ROOT` / `PREFLIGHT_ROOT` / `RUN_INDEX` — a separate batch
  directory, so BM02-01's 27 archived runs are never touched.
* `MEDIA` / SHA / duration / frame count — M02_micro_transient.
* `TASKS` — only T03_micro_transient.
* `TASK_MANIFEST_EXTRACT` — an extract containing the M02 source and T03 text.
* `TASK_ROUND_SHIFT` — a single task, so the rotation starts at C for round 1.

Everything else — the process-per-run isolation, the profile composer, the
receipt journal, the route verification, the watchdog, the index persistence —
is the exact code that produced BM02-01.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BM01_TOOLS = Path("<LOCAL_WORKSPACE>")
sys.path.insert(0, str(BM01_TOOLS))

import bm02_runner as runner  # noqa: E402

BATCH_ROOT = Path("<LOCAL_WORKSPACE>")

# --- rebind batch-scoped constants ---------------------------------------
runner.BM02_ROOT = BATCH_ROOT
runner.RUNS_ROOT = BATCH_ROOT / "runs"
runner.PREFLIGHT_ROOT = BATCH_ROOT / "preflight"
runner.RUN_INDEX = BATCH_ROOT / "RUN_INDEX.json"
runner.LOG_DIR = BATCH_ROOT / "logs"

runner.MEDIA = Path("<PUBLIC_ARCHIVE_REPO>")
runner.MEDIA_SHA256 = "715ea3af6764c31928ad7e93d9560023a9f81100ae8330389714b6a75e55f999"
runner.MEDIA_DURATION_S = 30.0
runner.MEDIA_FRAME_COUNT = 750

runner.TASKS = ["T03_micro_transient"]
runner.TASK_MANIFEST_EXTRACT = BATCH_ROOT / "tools" / "bm02_02_tasks.json"
runner.TASK_ROUND_SHIFT = {"T03_micro_transient": 0}
runner.PREFLIGHT_PROBE = BATCH_ROOT / "tools" / "bm02_02_preflight_probe.mjs"

# The profile composer caches nothing, but its product rows reference cache and
# watch-data directories under the run dir, so nothing else needs rebinding.
assert runner.ROUTE == {
    "provider": "deepseek-account",
    "model": "deepseek-flash",
    "reasoningEffort": "max",
    "maxTokens": 32768,
}, "observation route must match BM02-01 exactly"

if __name__ == "__main__":
    runner.main()
