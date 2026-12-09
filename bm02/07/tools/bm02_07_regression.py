"""Regression suite for the BM02-07 analysis tools.

Asserts the invariants on which the batch's conclusions rest.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "<LOCAL_WORKSPACE>")

import bm02_07_runner as R  # noqa: E402
import bm02_runner as runner  # noqa: E402
import bm02_timing as timing  # noqa: E402

PASSED, FAILED = [], []


def check(name, condition, detail=""):
    (PASSED if condition else FAILED).append(name if condition else (name, detail))


def main() -> None:
    check("batch root is bm02-07", "bm02-07" in str(runner.BM02_ROOT), str(runner.BM02_ROOT))
    check("runs root is bm02-07/runs", "bm02-07" in str(runner.RUNS_ROOT))
    check("media is M08_long_monitor", runner.MEDIA.name == "bm01_long_monitor.mp4", runner.MEDIA.name)
    check("media sha matches the frozen lock",
          runner.MEDIA_SHA256 == "02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799")
    check("duration and frame count match the manifest",
          runner.MEDIA_DURATION_S == 240.0 and runner.MEDIA_FRAME_COUNT == 2400,
          f"{runner.MEDIA_DURATION_S}s / {runner.MEDIA_FRAME_COUNT}f")
    check("only T08 is in scope", runner.TASKS == ["T08_long_localization"], str(runner.TASKS))
    check("observation route unchanged from BM02-01/02",
          runner.ROUTE == {"provider": "deepseek-account", "model": "deepseek-flash",
                           "reasoningEffort": "max", "maxTokens": 32768}, str(runner.ROUTE))

    order = [(p["round"], p["condition"]) for p in runner.ordered_plan()]
    check("execution order matches the frozen rotation",
          order == [(1, "C"), (1, "P1"), (1, "P2"), (2, "P1"), (2, "P2"), (2, "C"),
                    (3, "P2"), (3, "C"), (3, "P1")], str(order))

    index = runner.load_index()
    check("run index reports 9 completed", index["counts"].get("completed") == 9, json.dumps(index["counts"]))
    check("no invalidated attempts in this batch", len(index.get("invalidated_attempts", [])) == 0)
    intact = sum(1 for d in runner.RUNS_ROOT.glob("*")
                 if (d / "result.json").exists() and (d / "sdk-receipts.jsonl").exists())
    check("all 9 run directories hold result + receipts", intact == 9, f"intact={intact}")

    unclosed = []
    for d in runner.RUNS_ROOT.glob("*"):
        if not (d / "result.json").exists():
            continue
        m = timing.measure_run_dir(d)
        if m.get("available") and not m["disjointness"]["passes"]:
            unclosed.append(d.name)
    check("every BM02-07 run closes against wall clock", not unclosed, str(unclosed))

    ev = runner.BM02_ROOT / "evaluation"
    review = json.loads((ev / "THREE_FACT_REVIEW.json").read_text(encoding="utf-8"))
    check("three-fact review uses the sealed denominator of 3", review["denominator"] == 3)
    check("three-fact review is not a regex matcher",
          all(r.get("not_a_regex") is True for r in review["runs"].values()))
    check("three-fact review states it is single-reviewer",
          review.get("not_independent_double_review") is True)
    check("every run has all three sealed facts evaluated",
          all(sorted(r["facts"]) == ["F08.1", "F08.2", "F08.3"] for r in review["runs"].values()))
    check("all nine runs state all three facts correctly",
          all(all(f["stated"] for f in r["facts"].values()) for r in review["runs"].values()))
    check("P2 F08.3 is unsupported on evidence, not on statement",
          all(review["runs"][f"T08_long_localization__P2__R{n}"]["facts"]["F08.3"]["stated"] is True
              and review["runs"][f"T08_long_localization__P2__R{n}"]["facts"]["F08.3"]["evidence_sufficient"] is False
              for n in (1, 2, 3)))
    check("C and P1 support F08.3",
          all(review["runs"][f"T08_long_localization__{p}__R{n}"]["facts"]["F08.3"]["supported"] is True
              for p in ("C", "P1") for n in (1, 2, 3)))

    adjud = json.loads((ev / "ADJUDICATION.json").read_text(encoding="utf-8"))
    check("no refuted claims counted", adjud["refuted_claims_total"] == 0)
    check("every candidate flag carries a reading",
          all(flag.get("reading") for flag in adjud["flags"]))
    check("candidate flags are explicitly not counted",
          all(flag.get("counted_as_refuted") is False for flag in adjud["flags"]))

    scores = json.loads((ev / "SCORES.json").read_text(encoding="utf-8"))["scores"]
    check("all nine runs have evidence-strict understanding",
          all(s["understanding_evidence_strict"] in (0.666667, 1.0) for s in scores),
          str([(s["run_id"], s["understanding_evidence_strict"]) for s in scores]))
    check("all nine runs received a frame inside the sealed event window",
          all(s["event_window_coverage"]["covered"] for s in scores))
    check("all nine runs verified the locked route", all(s["route_verified"] for s in scores))

    preflight = json.loads((runner.PREFLIGHT_ROOT / "bm02_preflight_summary.json").read_text(encoding="utf-8"))
    check("preflight made zero paid requests", preflight["paid_model_requests"] == 0)
    check("preflight passed all three products",
          all(c["finish"] == "passed" for c in preflight["cases"].values()))

    print(f"{len(PASSED)}/{len(PASSED) + len(FAILED)} checks passed")
    for n in PASSED:
        print(f"  [PASS] {n}")
    for item in FAILED:
        print(f"  [FAIL] {item[0]}  {item[1]}")
    raise SystemExit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
