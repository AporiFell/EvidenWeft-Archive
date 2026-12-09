"""Move a run directory into `invalidated_runs/` with a documented reason.

Never deletes anything: the receipts, dispatch record and progress file stay
byte-identical and become audit evidence for *why* the primary run id needed a
fresh attempt. The run index keeps an `invalidated_attempts` trail so the
analysis can state the exact provenance of every counted result.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402

INVALIDATED_ROOT = runner.BM02_ROOT / "invalidated_runs"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id")
    parser.add_argument("--reason", required=True)
    parser.add_argument(
        "--attribution",
        default="runner_fault",
        choices=[
            "runner_fault",
            "external_service_interruption",
            "model_failure",
            "product_failure",
            "experiment_safety_watchdog",
            "incomplete_by_other",
        ],
    )
    parser.add_argument("--attempt", type=int, default=1)
    args = parser.parse_args()

    source = runner.RUNS_ROOT / args.run_id
    if not source.exists():
        raise SystemExit(f"{args.run_id}: no run directory")
    if not (source / "sdk-receipts.jsonl").exists() and not (source / "dispatch.json").exists():
        raise SystemExit(f"{args.run_id}: no dispatch or receipts; refusing to archive")

    INVALIDATED_ROOT.mkdir(parents=True, exist_ok=True)
    target = INVALIDATED_ROOT / f"{args.run_id}__attempt{args.attempt}"
    if target.exists():
        raise SystemExit(f"target already exists: {target}")
    shutil.move(str(source), str(target))

    meta = {
        "run_id": args.run_id,
        "attempt": args.attempt,
        "attribution": args.attribution,
        "reason": args.reason,
        "archived_at": runner.now_iso(),
        "contents": sorted(p.name for p in target.iterdir()),
        "note": "Preserved in full. This attempt produced no valid observation and is NOT counted as a result.",
    }
    runner.write_atomic(target / "INVALIDATION.json", meta)

    index = runner.load_index()
    index.setdefault("invalidated_attempts", []).append(meta)
    runner.save_index(index)
    print(f"archived -> {target}")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
