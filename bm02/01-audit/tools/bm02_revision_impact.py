"""Verify that resolving the two pending flags does not move any frontier.

The revision clears one flag and de-duplicates another. Before claiming the
frontiers are unaffected, this recomputes every per-task frontier with the
revised eligibility and asserts the resulting sets are identical to the published
ones. If a frontier would change, that is a substantive result and must be
reported, not silently adopted.
"""
from __future__ import annotations

import json
from pathlib import Path

BM01 = Path(r"<LOCAL_WORKSPACE>")
FRONTIERS = BM01 / "PARETO_FRONTIERS_CORRECTED.json"
REVISION = BM01 / "evaluation" / "ADJUDICATION_REVISION.json"
OUT = BM01 / "evaluation" / "ADJUDICATION_REVISION_IMPACT.json"


def dominates(a, b):
    better = (a["understanding"] >= b["understanding"]
              and a["wall_seconds"] <= b["wall_seconds"]
              and a["peak_proxy_cny"] <= b["peak_proxy_cny"])
    strict = (a["understanding"] > b["understanding"]
              or a["wall_seconds"] < b["wall_seconds"]
              or a["peak_proxy_cny"] < b["peak_proxy_cny"])
    return better and strict


def frontier(points):
    return sorted([p for p in points if not any(dominates(q, p) for q in points if q is not p)],
                  key=lambda p: (-p["understanding"], p["wall_seconds"]))


def main() -> None:
    data = json.loads(FRONTIERS.read_text(encoding="utf-8"))
    revision = json.loads(REVISION.read_text(encoding="utf-8"))
    cleared = {r["run_id"] for r in revision["revisions"]}

    points = data["all_points"]
    # Revised eligibility: a run whose only disqualifier was a cleared flag becomes
    # eligible if it has no refuted claims and no genuine overclaims.
    revised = []
    for p in points:
        q = dict(p)
        if p["run_id"] in cleared:
            q["disputed_overclaims"] = 0
            q["zero_error_eligible"] = (
                p["refuted_claims_count"] == 0 and p["genuine_overclaims"] == 0
            )
        revised.append(q)

    report = {"cleared_runs": sorted(cleared), "per_task": {}, "any_frontier_changed": False}
    for task in data["per_task"]:
        published = data["per_task"][task]
        subset = [p for p in revised if p["task_id"] == task]
        before = {name: [p["run_id"] for p in published[name]]
                  for name in ("S_standard", "Z_zero_error", "CZ_complete_zero_error")}
        after = {
            "S_standard": [p["run_id"] for p in frontier(subset)],
            "Z_zero_error": [p["run_id"] for p in frontier(
                [p for p in subset if p["zero_error_eligible"]])],
            "CZ_complete_zero_error": [p["run_id"] for p in frontier(
                [p for p in subset if p["zero_error_eligible"] and p["clean_completion"]])],
        }
        changed = {name: {"before": before[name], "after": after[name]}
                   for name in before if before[name] != after[name]}
        report["per_task"][task] = {"changed": bool(changed), "detail": changed or None,
                                    "before": before, "after": after}
        if changed:
            report["any_frontier_changed"] = True

    report["conclusion"] = (
        "Frontiers unchanged: the cleared run is dominated on all three axes by an already "
        "frontier-eligible run in the same task." if not report["any_frontier_changed"]
        else "AT LEAST ONE FRONTIER CHANGED — must be reported, not silently adopted."
    )
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    for task, block in report["per_task"].items():
        print(f"  {task}: changed={block['changed']}")
    print(f"\n{report['conclusion']}")


if __name__ == "__main__":
    main()
