"""Regression suite for the BM02-02 analysis tools.

Asserts the invariants on which the batch's conclusions rest. A later edit that
silently reintroduces a defect must fail here.

Run after any tool change.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_02_refuted_v3 as refuted  # noqa: E402
import bm02_02_runner as R  # noqa: E402
import bm02_02_score as scorer  # noqa: E402
import bm02_runner as runner  # noqa: E402

PASSED: list[str] = []
FAILED: list[tuple[str, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    (PASSED if condition else FAILED).append(name if condition else (name, detail))


def main() -> None:
    # Batch isolation: BM02-02 must never point at BM02-01's run directory.
    check(
        "batch root is bm02-02",
        "bm02-02" in str(runner.BM02_ROOT),
        str(runner.BM02_ROOT),
    )
    check(
        "runs root is bm02-02/runs",
        "bm02-02" in str(runner.RUNS_ROOT),
        str(runner.RUNS_ROOT),
    )
    check(
        "media is M02_micro_transient",
        runner.MEDIA.name == "bm01_micro_transient.mp4",
        runner.MEDIA.name,
    )
    check(
        "media sha matches the frozen lock",
        runner.MEDIA_SHA256
        == "715ea3af6764c31928ad7e93d9560023a9f81100ae8330389714b6a75e55f999",
    )
    check(
        "duration and frame count match the manifest",
        runner.MEDIA_DURATION_S == 30.0 and runner.MEDIA_FRAME_COUNT == 750,
        f"{runner.MEDIA_DURATION_S}s / {runner.MEDIA_FRAME_COUNT}f",
    )
    check(
        "only T03 is in scope",
        runner.TASKS == ["T03_micro_transient"],
        str(runner.TASKS),
    )
    check(
        "observation route unchanged from BM02-01",
        runner.ROUTE
        == {
            "provider": "deepseek-account",
            "model": "deepseek-flash",
            "reasoningEffort": "max",
            "maxTokens": 32768,
        },
        str(runner.ROUTE),
    )

    # Execution order is the frozen rotation.
    plan = runner.ordered_plan()
    order = [(p["round"], p["condition"]) for p in plan]
    expected = [
        (1, "C"), (1, "P1"), (1, "P2"),
        (2, "P1"), (2, "P2"), (2, "C"),
        (3, "P2"), (3, "C"), (3, "P1"),
    ]
    check("execution order matches the frozen rotation", order == expected, str(order))

    # Scorer validates on constructed cases.
    sv = scorer.run_validation()
    check(
        "T03 scorer passes all constructed cases",
        all(x["passes"] for x in sv),
        str([x["label"] for x in sv if not x["passes"]]),
    )

    # Refuted-claim rule validates and its defect classes stay fixed.
    rv = refuted.run_validation()
    check(
        "refuted-claim v3 passes all constructed cases",
        all(x["passes"] for x in rv),
        str([x["label"] for x in rv if not x["passes"]]),
    )
    check(
        "contrastive S-04 mention is not a refutable claim",
        refuted.refuted_claims_v3("在 S-03 异常的那一帧 S-04 仍是绿色 OK。") == [],
    )
    check(
        "exception clause is not a 'never changed' claim",
        refuted.refuted_claims_v3("除上述两次翻转外无其它方块级变化。") == [],
    )
    check(
        "causal disassociation is not rotor confusion",
        refuted.refuted_claims_v3("右侧转子与 S-03 的瞬态变化无因果、无空间重叠。") == [],
    )
    check(
        "a genuine S-04 fault claim still fires",
        refuted.refuted_claims_v3("S-04 也出现了 E09 异常。")
        == ["claims S-04 also faulted"],
    )

    # Run data integrity: 9 completed, 1 invalidated, all files present.
    index = runner.load_index()
    check(
        "run index reports 9 completed",
        index["counts"].get("completed") == 9,
        json.dumps(index["counts"]),
    )
    check(
        "exactly one invalidated attempt is recorded",
        len(index.get("invalidated_attempts", [])) == 1,
        str(len(index.get("invalidated_attempts", []))),
    )
    intact = 0
    for run_dir in runner.RUNS_ROOT.glob("*"):
        if (run_dir / "result.json").exists() and (run_dir / "sdk-receipts.jsonl").exists():
            intact += 1
    check("all 9 run directories hold result + receipts", intact == 9, f"intact={intact}")

    # Timing must close for every run.
    import bm02_timing as timing

    unclosed = []
    for run_dir in runner.RUNS_ROOT.glob("*"):
        if not (run_dir / "result.json").exists():
            continue
        m = timing.measure_run_dir(run_dir)
        if m.get("available") and not m["disjointness"]["passes"]:
            unclosed.append(run_dir.name)
    check("every BM02-02 run closes against wall clock", not unclosed, str(unclosed))

    # Scores carry an explicit arbitration status where coverage is disputed.
    scores = json.loads(
        (runner.BM02_ROOT / "evaluation" / "SCORES.json").read_text(encoding="utf-8")
    )["scores"]
    disputed = [s for s in scores if s["understanding_status"] == "pending_arbitration"]
    check(
        "no runs remain in arbitration after image-backed resolution",
        not disputed,
        str([s["run_id"] for s in disputed]),
    )
    arbitration_path = runner.BM02_ROOT / "evaluation" / "ARBITRATION.json"
    arbitration = json.loads(arbitration_path.read_text(encoding="utf-8")) if arbitration_path.exists() else {"verdicts": []}
    check(
        "all three P2 runs have an image-backed arbitration verdict",
        sorted(v["run_id"] for v in arbitration.get("verdicts", []))
        == [
            "T03_micro_transient__P2__R1",
            "T03_micro_transient__P2__R2",
            "T03_micro_transient__P2__R3",
        ],
    )
    check(
        "all arbitrated verdicts are covered with an in-window timecode",
        all(
            v["verdict"] == "covered"
            and 14200 <= v["evidence"]["burned_in_timecode_s"] * 1000 <= 14640
            for v in arbitration.get("verdicts", [])
        ),
    )
    check(
        "all nine runs have evidence-strict understanding 1.00",
        all(s["understanding_evidence_strict"] == 1.0 for s in scores),
        str([(s["run_id"], s["understanding_evidence_strict"]) for s in scores if s["understanding_evidence_strict"] != 1.0]),
    )
    check(
        "every score records a scoring status",
        all(s.get("understanding_status") for s in scores),
    )

    # --- restored four-fact review -------------------------------------
    review_path = runner.BM02_ROOT / "evaluation" / "FOUR_FACT_REVIEW.json"
    merged_path = runner.BM02_ROOT / "evaluation" / "SCORES_WITH_FOUR_FACT.json"
    if review_path.exists():
        review = json.loads(review_path.read_text(encoding="utf-8"))
        check(
            "four-fact review restores the sealed denominator of 4",
            review["denominator"] == 4,
            str(review["denominator"]),
        )
        check(
            "four-fact review is not a regex matcher",
            all(r.get("not_a_regex") is True for r in review["runs"].values()),
        )
        check(
            "four-fact review states it is a single reviewer, not a double review",
            review.get("not_independent_double_review") is True,
        )
        check(
            "four-fact review records the coverage scope limit",
            "does not prove whole-clip coverage" in review.get("scope_limit", ""),
        )
        check(
            "every run has all four sealed facts evaluated",
            all(
                sorted(r["facts"]) == ["F03.1", "F03.2", "F03.3", "F03.4"]
                for r in review["runs"].values()
            ),
        )
        check(
            "P1/R3 F03.2 is unsupported because of the wrong end boundary",
            review["runs"]["T03_micro_transient__P1__R3"]["facts"]["F03.2"]["supported"] is False
            and review["runs"]["T03_micro_transient__P1__R3"]["facts"]["F03.2"]["stated"] is False,
        )
        check(
            "P2 F03.3 is unsupported on evidence, not on statement",
            all(
                review["runs"][f"T03_micro_transient__P2__R{n}"]["facts"]["F03.3"]["stated"] is True
                and review["runs"][f"T03_micro_transient__P2__R{n}"]["facts"]["F03.3"]["evidence_sufficient"] is False
                for n in (1, 2, 3)
            ),
        )
    if merged_path.exists():
        merged = json.loads(merged_path.read_text(encoding="utf-8"))
        check(
            "merged scores preserve the initial three-fact result",
            all(r["initial_three_fact"]["denominator"] == 3 for r in merged["runs"]),
        )
        check(
            "merged scores keep the initial score as the frontier basis",
            merged["frontier_basis"] == "initial_three_fact",
        )
        check(
            "merged scores cover all nine runs",
            len(merged["runs"]) == 9,
            str(len(merged["runs"])),
        )

    print(f"{len(PASSED)}/{len(PASSED) + len(FAILED)} checks passed")
    for name in PASSED:
        print(f"  [PASS] {name}" if isinstance(name, str) else f"  [PASS] {name}")
    for item in FAILED:
        if isinstance(item, tuple):
            print(f"  [FAIL] {item[0]}  {item[1]}")
    raise SystemExit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
