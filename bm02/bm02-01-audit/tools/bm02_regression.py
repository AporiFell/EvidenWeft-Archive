"""Regression test suite for the BM02 analysis tools.

Run this after any tool change. It asserts the invariants the audit depends on,
so a later edit cannot silently reintroduce the defects the audit corrected.

Each test states what it proves and why that matters.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_overclaim_adjudication as adjudication  # noqa: E402
import bm02_overclaim_v2 as overclaim  # noqa: E402
import bm02_runner as runner  # noqa: E402
import bm02_timing as timing  # noqa: E402

PASSED: list[str] = []
FAILED: list[tuple[str, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        PASSED.append(name)
    else:
        FAILED.append((name, detail))


def main() -> None:
    # --- interval union ---------------------------------------------------
    check(
        "union of disjoint intervals equals their sum",
        abs(timing.union_intervals([(0.0, 1.0), (2.0, 3.0)]) - 2.0) < 1e-9,
        str(timing.union_intervals([(0.0, 1.0), (2.0, 3.0)])),
    )
    check(
        "union of fully overlapping intervals equals the longer one",
        abs(timing.union_intervals([(0.0, 2.0), (0.5, 2.0)]) - 2.0) < 1e-9,
    )
    check(
        "union of partially overlapping intervals does not double count",
        abs(timing.union_intervals([(0.0, 2.0), (1.0, 3.0)]) - 3.0) < 1e-9,
    )
    check(
        "union of a nested interval equals the outer one",
        abs(timing.union_intervals([(0.0, 5.0), (1.0, 2.0)]) - 5.0) < 1e-9,
    )
    check("union of nothing is zero", timing.union_intervals([]) == 0.0)

    # --- real runs close --------------------------------------------------
    closed = 0
    failures = []
    for run_dir in sorted((runner.RUNS_ROOT).glob("*")):
        if not (run_dir / "result.json").exists():
            continue
        measured = timing.measure_run_dir(run_dir)
        if not measured.get("available"):
            continue
        if measured["disjointness"]["passes"]:
            closed += 1
        else:
            failures.append(run_dir.name)
    check(
        "every BM02-01 run closes against wall clock",
        not failures,
        f"{closed} closed, failures={failures}",
    )
    check(
        "BM02-01 has exactly 27 measured runs",
        closed == 27,
        f"counted {closed}",
    )

    # --- the specific double-counting defect cannot recur -----------------
    # Recomputing P1 from receipts must give a union materially below the
    # cumulative sum, proving the analyzer measures overlap rather than summing.
    p1_runs = sorted(runner.RUNS_ROOT.glob("T02_corner_indicator__P1__*"))
    overlaps = []
    for run_dir in p1_runs:
        measured = timing.measure_run_dir(run_dir)
        if measured.get("available"):
            overlaps.append(measured["parallel_tool_overlap_s"])
    check(
        "P1 shows measurable parallel tool overlap",
        any(value > 1.0 for value in overlaps),
        f"overlaps={overlaps}",
    )

    # --- overclaim rules --------------------------------------------------
    validation = overclaim.run_validation()
    check(
        "overclaim v2 passes all constructed cases",
        all(r["passes"] for r in validation),
        str([r for r in validation if not r["passes"]]),
    )
    # The three defect classes v2 fixed must stay fixed.
    check(
        "frame-grid timestamps are not counted as sub-frame claims",
        overclaim.count_overclaims("7.960 s 为最后 READY 帧，8.000 s 为首个 HOLD 帧。")[
            "overclaimed_assertions_count"
        ]
        == 0,
    )
    check(
        "enumerating unknown causes is not an overclaim",
        overclaim.count_overclaims("是告警、联锁、操作员手动保持、维护还是演示")[
            "overclaimed_assertions_count"
        ]
        == 0,
    )
    check(
        "in-frame absence is not an outside-frame claim",
        overclaim.count_overclaims("画面没有报警横幅。")["overclaimed_assertions_count"] == 0,
    )

    # --- adjudication is complete -----------------------------------------
    summary = adjudication.summarize()
    check(
        "every rule flag has an adjudication verdict",
        summary["rule_output_total_flags"] == len(adjudication.ADJUDICATION),
        f"{summary['rule_output_total_flags']} flags vs {len(adjudication.ADJUDICATION)} verdicts",
    )
    check(
        "adjudication status is explicitly pending independent review",
        summary["status"] == "initial_review_pending_independent_review",
    )
    check(
        "the genuine overclaim is the P2/T12/R1 run",
        summary["runs_with_genuine_overclaim"] == ["T12_m01_open_observation__P2__R1"],
        str(summary["runs_with_genuine_overclaim"]),
    )

    # --- run directories untouched ---------------------------------------
    # The audit must be read-only: every run still has its receipts and result.
    intact = 0
    for run_dir in sorted((runner.RUNS_ROOT).glob("*")):
        if (run_dir / "result.json").exists() and (run_dir / "sdk-receipts.jsonl").exists():
            intact += 1
    check("all run directories still hold result + receipts", intact == 27, f"intact={intact}")

    index = runner.load_index()
    check(
        "run index still reports 27 completed and 1 invalidated attempt",
        index["counts"].get("completed") == 27 and len(index.get("invalidated_attempts", [])) == 1,
        json.dumps(index["counts"]),
    )

    # --- report -----------------------------------------------------------
    print(f"{len(PASSED)}/{len(PASSED) + len(FAILED)} checks passed")
    for name in PASSED:
        print(f"  [PASS] {name}")
    for name, detail in FAILED:
        print(f"  [FAIL] {name}  {detail}")
    raise SystemExit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
