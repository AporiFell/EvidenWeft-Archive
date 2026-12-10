"""Recompute all comparisons using only archived MCP measurements."""
from pathlib import Path
from statistics import median
import json

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def read(tag):
    return json.loads((RESULTS / f"{tag}.json").read_text())


def same(left, right, field):
    return left[field] == right[field]


def describe(rows, event):
    historical = [row for row in rows if isinstance(row["event"], int)]
    target = next(row for row in historical if row["event"] == event)
    stages = target.get("stages", {})
    pairs = stages.get("pair_metrics", {})
    wall = sum(row["wall_s"] for row in historical)
    demand = target["demand"][0]["stages"]
    return {
        "historical_calls": len(historical),
        "historical_errors": [row["event"] for row in historical if row["error"]],
        "tool_wall_s": round(wall, 5),
        "tool_cpu_s": round(sum(row["cpu_s"] for row in historical), 4),
        "sampled_tree_peak_mib": round(max(row["peak_tree_rss_bytes"] for row in historical) / 2**20, 2),
        "historical_images": sum(len(row["images"]) for row in historical),
        "first_roi_wall_s": target["wall_s"],
        "first_roi_cpu_s": target["cpu_s"],
        "first_roi_raster_emits": demand.get("raster_emitted_by_decoder", 0),
        "first_roi_reg_computed": demand.get("registration_pairs_computed", 0),
        "first_roi_reg_hits": demand.get("registration_cache_hits", 0),
        "first_roi_pair_profile_calls": pairs.get("calls"),
        "first_roi_pair_s": pairs.get("inclusive_s"),
        "first_roi_pair_pct_of_tool_path": round(100*pairs["inclusive_s"]/wall, 3) if pairs else None,
        "first_roi_pair_pct_of_query": round(100*pairs["inclusive_s"]/target["wall_s"], 3) if pairs else None,
        "exact_warm_s": next(r["wall_s"] for r in rows if r["event"] == "exact"),
    }


def compare(baseline, candidate):
    assert [r["event"] for r in baseline] == [r["event"] for r in candidate]
    errors = []
    count = {"calls": 0, "native_frames": 0, "transport_images": 0, "query_digests": 0,
             "full_catalogue_checks": 0}
    for left, right in zip(baseline, candidate, strict=True):
        event = left["event"]
        count["calls"] += 1
        count["native_frames"] += len(left["native"])
        count["transport_images"] += len(left["images"])
        keys = ["name", "error", "images", "native"]
        if [pts for pts, _ in left["evidence"]] != [pts for pts, _ in right["evidence"]]:
            errors.append([event, "PTS sequence"])
        if left["error"]:
            keys.append("error_text")
        if left["name"] == "observation_query":
            keys.extend(["dims", "candidate_count", "bounds", "roi", "unknown_hash", "hit"])
            if "canonical_candidates" in left:
                keys.extend(["canonical_candidates", "semantic", "catalogues"])
                count["query_digests"] += 1
                count["full_catalogue_checks"] += len(left["catalogues"])
        errors.extend([event, key] for key in keys if not same(left, right, key))
    if "independent_source" in baseline[-1]:
        verified = baseline[-1]["independent_source"]
        if not all(item["equal"] for item in verified) or verified != candidate[-1]["independent_source"]:
            errors.append(["independent_decode", "source/native RGB"])
        count["independent_source_ordinals"] = len(verified)
        for arm, rows in (("baseline", baseline), ("candidate", candidate)):
            by_event = {row["event"]: row for row in rows}
            if (by_event["roi-only"]["semantic"] != by_event["immediate-exact"]["semantic"]
                    or by_event["immediate-exact"]["hit"] is not True):
                errors.append([arm, "immediate exact semantics / hit"])
    return {"mismatches": errors, **count}


def main():
    report = {}
    for round_id, roi in ((2, 36), (3, 42)):
        traces = {}
        parity = {}
        for rep in ("a", "b", "unprofiled"):
            tags = ([f"b{round_id}{rep}", f"c{round_id}{rep}"] if rep != "unprofiled"
                    else [f"u{round_id}b", f"u{round_id}c"])
            b, c = (read(tag) for tag in tags)
            parity[rep] = compare(b, c)
            traces.update({tag: describe(rows, roi) for tag, rows in zip(tags, (b,c), strict=True)})
        paired = {}
        for key in ("tool_wall_s", "first_roi_wall_s", "tool_cpu_s", "sampled_tree_peak_mib"):
            b = [traces[f"b{round_id}{s}"][key] for s in "ab"]
            c = [traces[f"c{round_id}{s}"][key] for s in "ab"]
            paired[key] = {"baseline_range": [min(b), max(b)], "candidate_range": [min(c), max(c)],
                           "baseline_median": median(b), "candidate_median": median(c),
                           "median_delta_pct": round(100*(median(c)/median(b)-1), 3)}
        report[f"R{round_id}"] = {"runs": traces, "parity": parity, "profiled_summary": paired}
    b, c = read("fallback-baseline"), read("fallback-candidate")
    assert len(b) == len(c)
    fields = ("storage", "order", "step", "roi", "digest")
    report["fallback"] = {"cases": len(b),
                          "mismatches": [i for i, (left, right) in enumerate(zip(b, c, strict=True))
                                         if any(left[k] != right[k] for k in fields)]}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
