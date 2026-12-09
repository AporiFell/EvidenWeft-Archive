"""BM02-02 adapters for invalidating a failed attempt and resetting its index row.

Reuses the BM02-01 utilities by importing the batch runner first, which rebinds
the batch-scoped paths on the shared runner module. Nothing is deleted: a failed
attempt is moved into `invalidated_runs/` with an INVALIDATION.json recording the
attribution and why no valid observation exists.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_02_runner  # noqa: F401  (rebinds the shared runner constants)
import bm02_runner as runner  # noqa: E402
import bm02_invalidate as invalidate  # noqa: E402

assert str(runner.BM02_ROOT).endswith("bm02-02"), runner.BM02_ROOT
assert "bm02-02" in str(invalidate.INVALIDATED_ROOT), invalidate.INVALIDATED_ROOT


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: bm02_02_admin.py <invalidate|reset> <run_id> [args]")
    action = sys.argv[1]
    if action == "invalidate":
        run_id = sys.argv[2]
        reason = sys.argv[3]
        attribution = sys.argv[4] if len(sys.argv) > 4 else "runner_fault"
        sys.argv = [
            "bm02_invalidate.py",
            run_id,
            "--reason",
            reason,
            "--attribution",
            attribution,
        ]
        invalidate.main()
    elif action == "reset":
        import bm02_reset

        sys.argv = ["bm02_reset.py", *sys.argv[2:]]
        bm02_reset.main()
    else:
        raise SystemExit(f"unknown action {action}")


if __name__ == "__main__":
    main()
