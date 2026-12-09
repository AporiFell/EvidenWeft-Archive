"""Regression checks for the two Phase-1 corrections of this round.

Covers (a) the cross-batch behaviour normalisation and (b) the arbitration
revision, including the requirement that no frontier moved.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

BM01 = Path(r"<LOCAL_WORKSPACE>")
BM02 = Path(r"<LOCAL_WORKSPACE>")
BM07 = Path(r"<LOCAL_WORKSPACE>")
sys.path.insert(0, str(BM02 / "tools"))

import bm02_behaviour_compat as compat  # noqa: E402

PASSED, FAILED = [], []


def check(name, cond, detail=""):
    (PASSED if cond else FAILED).append(name if cond else (name, detail))


def main() -> None:
    # --- behaviour schema normalisation ---------------------------------
    rec01 = json.loads((BM01 / "evaluation" / "BEHAVIOUR.json").read_text(encoding="utf-8"))["records"][0]
    rec02 = json.loads((BM02 / "evaluation" / "BEHAVIOUR.json").read_text(encoding="utf-8"))["records"][0]
    a01 = compat.autonomy_of(rec01)
    a02 = compat.autonomy_of(rec02)
    check("BM02-01 blindspot_* maps onto recheck_*",
          a01["recheck_attempts"] == rec01["autonomy"]["blindspot_recheck_attempts"],
          str(a01))
    check("BM02-02 recheck_* reads directly", a02["recheck_attempts"] is not None, str(a02))
    check("both batches yield a numeric recheck count",
          isinstance(a01["recheck_attempts"], int) and isinstance(a02["recheck_attempts"], int))

    r01 = compat.resources_of(rec01, None)
    check("BM02-01 resources absent stays None, not fabricated",
          r01["cpu_total_seconds"] is None, str(r01))
    r02 = compat.resources_of(rec02, None)
    check("BM02-02 resources present", r02["cpu_total_seconds"] is not None, str(r02))

    im01 = compat.images_of(rec01, None)
    check("BM02-01 image counts recovered from the evidence block",
          im01["image_attachments"] is not None and im01["unique_attachments"] is not None,
          str(im01))

    # --- benchmark outputs contain all seven dimensions ------------------
    agg = json.loads((BM02 / "benchmark" / "BENCHMARK_AGGREGATE_RESULTS.json").read_text(encoding="utf-8"))
    row = agg["per_task"]["T08_long_localization"]["by_product"]["C"]
    check("aggregate carries autonomy means", "autonomy_mean" in row)
    check("aggregate carries resource means", "resources_mean" in row)
    check("aggregate records resource coverage explicitly",
          row["resources_coverage"]["runs_total"] == 3, str(row["resources_coverage"]))
    check("aggregate reports 45 formal runs", agg["formal_runs_total"] == 45, str(agg["formal_runs_total"]))

    overview = (BM02 / "benchmark" / "BENCHMARK_OVERVIEW.md").read_text(encoding="utf-8")
    for token, label in (("### 5.1 自主性", "autonomy section"),
                         ("### 5.2 计算资源", "resources section"),
                         ("### BM02-01", "BM02-01 frontier"),
                         ("### BM02-02", "BM02-02 frontier"),
                         ("### BM02-07", "BM02-07 frontier")):
        check(f"overview contains the {label}", token in overview)
    check("overview still forbids cross-task pooled ranking",
          "不使用跨任务合并的单场前沿宣布产品排名" in overview)

    # --- per-round results (task §3.4 requires the three actual rounds) ---
    check("overview contains the per-round section", "### 2.1 三轮逐轮实际结果" in overview)
    import re as _re

    section = overview.split("### 2.1 三轮逐轮实际结果", 1)[1].split("## 3.", 1)[0]
    rows = _re.findall(r"^\| `[^`]+` \| \*\*[CP][^|]*\| R\d \|", section, _re.M)
    check("per-round table has 45 data rows (15 cells x 3 rounds)",
          len(rows) == 45, f"found {len(rows)}")

    # --- no stitched product points -------------------------------------
    check("overview states that fastest and cheapest must not be stitched",
          "不得" in overview and "拼成" in overview)

    # --- reliability covers all attempts, not just completions ----------
    check("overview reports invalidated attempts alongside completions",
          "无效尝试" in overview and "全部尝试" in overview)
    check("overview attributes each invalidated attempt",
          "runner_fault" in overview and "model_failure" in overview)

    # --- arbitration revision -------------------------------------------
    rev_path = BM01 / "evaluation" / "ADJUDICATION_REVISION.json"
    check("revision file exists", rev_path.exists())
    if rev_path.exists():
        rev = json.loads(rev_path.read_text(encoding="utf-8"))
        check("no flags remain pending", rev["revised_status"]["runs_pending_arbitration"] == [])
        check("genuine overclaim run unchanged",
              rev["revised_status"]["runs_with_genuine_overclaim"]
              == ["T12_m01_open_observation__P2__R1"])
        verdicts = {r["run_id"]: r["revised_verdict"] for r in rev["revisions"]}
        check("T02/C/R2 flag withdrawn as false positive",
              verdicts.get("T02_corner_indicator__C__R2") == "false_positive", str(verdicts))
        check("T12/P2/R1 flag de-duplicated, not cleared on merits",
              verdicts.get("T12_m01_open_observation__P2__R1")
              == "duplicate_of_already_counted_claim", str(verdicts))
        check("revision states it is single review",
              rev.get("not_independent_double_review") is True)

    impact_path = BM01 / "evaluation" / "ADJUDICATION_REVISION_IMPACT.json"
    check("impact file exists", impact_path.exists())
    if impact_path.exists():
        impact = json.loads(impact_path.read_text(encoding="utf-8"))
        check("no frontier changed", impact["any_frontier_changed"] is False,
              str([t for t, b in impact["per_task"].items() if b["changed"]]))

    # --- run data untouched ---------------------------------------------
    counts = {}
    for name, path in (("bm02-01", BM01), ("bm02-02", BM02), ("bm02-07", BM07)):
        idx = json.loads((path / "RUN_INDEX.json").read_text(encoding="utf-8"))
        counts[name] = idx["counts"].get("completed")
    check("45 formal runs still recorded across the three batches",
          sum(counts.values()) == 45, str(counts))
    on_disk = sum(len(list((p / "runs").glob("*/result.json")))
                  for p in (BM01, BM02, BM07))
    check("45 result.json files still on disk", on_disk == 45, f"found {on_disk}")

    print(f"{len(PASSED)}/{len(PASSED) + len(FAILED)} checks passed")
    for n in PASSED:
        print(f"  [PASS] {n}")
    for item in FAILED:
        print(f"  [FAIL] {item[0]}  {item[1]}")
    raise SystemExit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
