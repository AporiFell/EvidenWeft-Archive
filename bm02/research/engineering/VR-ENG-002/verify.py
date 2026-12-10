"""Recompute the continuation's parity checks and performance measurements."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "VR-ENG-001"
sys.path.insert(0, str(PRIOR))
from summarize import compare, describe, read as archived


def read(name):
    return json.loads((HERE / "results" / f"{name}.json").read_text())


def trial(rows, roi_event):
    result = describe(rows, roi_event)
    cache = rows[-1].get("cache_by_area")
    if cache:
        result["cache_total_bytes"] = sum(bucket["bytes"] for bucket in cache.values())
        result["cache_total_files"] = sum(bucket["files"] for bucket in cache.values())
        result["cache_by_area"] = cache
    result["selected_event_wall_s"] = {
        str(row["event"]): row["wall_s"] for row in rows
        if row["event"] in (37, "roi-only", "immediate-exact", "dimension-only")
    }
    return result


def trace_stats():
    traces = {}
    for round_id, roi_event in ((2, 36), (3, 42)):
        baseline, candidate = ((read("r2-baseline"), read("r2-candidate")) if round_id == 2
                               else (archived("u3b"), archived("u3c")))
        parity = compare(baseline, candidate)
        assert not parity["mismatches"], parity
        b, c = (trial(rows, roi_event) for rows in (baseline, candidate))
        assert b["first_roi_reg_computed"] == c["first_roi_reg_hits"] == 2392
        assert c["first_roi_reg_computed"] == b["first_roi_raster_emits"] == c["first_roi_raster_emits"] == 0

        repeats = []
        for rep in ("a", "b"):
            before, after = (archived(f"{arm}{round_id}{rep}") for arm in ("b", "c"))
            profile_parity = compare(before, after)
            assert not profile_parity["mismatches"], profile_parity
            repeats.append({"baseline": trial(before, roi_event), "candidate": trial(after, roi_event),
                            "parity": profile_parity})
        traces[f"R{round_id}"] = {"unprofiled": {"baseline": b, "candidate": c, "parity": parity},
                                  "profiled_repeats": repeats}
    return traces


def compare_fixture():
    baseline, candidate = (read(f"fixture-{arm}") for arm in ("baseline", "candidate"))
    assert baseline.keys() == candidate.keys()
    counts = {}
    for case, b in baseline.items():
        c = candidate[case]
        for key in ("fixture_sha256", "independent_source", "native_png"):
            assert b[key] == c[key], (case, key)
        assert b["calls"].keys() == c["calls"].keys()
        for label, left in b["calls"].items():
            right = c["calls"][label]
            fields = set(left) - {"timing", "demand"}
            assert fields == set(right) - {"timing", "demand"}
            for key in fields:
                assert left[key] == right[key], (case, label, key)

        reg = {}
        for label in ("roi-a", "roi-b"):
            counts_by_arm = [arm["calls"][label]["demand"][0]["stages"] for arm in (b, c)]
            reg[label] = [{key: stages.get(key, 0) for key in (
                "registration_pairs_computed", "registration_cache_hits", "raster_emitted_by_decoder")}
                          for stages in counts_by_arm]
            # A second ROI must never recompute global pairs, including after fallback.
            if label == "roi-b":
                assert all(stats["registration_pairs_computed"] == 0 for stats in reg[label])
        first_b, first_c = reg["roi-a"]
        assert first_b["registration_pairs_computed"] == 11, (case, reg)
        assert first_c["registration_pairs_computed"] == (0 if case == "global-first" else 11), (case, reg)
        if case == "global-first":
            assert first_c["registration_cache_hits"] == 11
        counts[case] = {"matching_calls": len(b["calls"]), "independent_source_ordinals": len(b["independent_source"]),
                        "baseline_candidate_stage_counts": reg}
    return counts


def compare_algorithm():
    baseline, candidate = (read(f"direct-{arm}") for arm in ("baseline", "candidate"))
    assert len(baseline) == len(candidate)
    for b, c in zip(baseline, candidate, strict=True):
        for field in ("storage", "order", "step", "roi", "digest"):
            assert b[field] == c[field], (b, c, field)
    return {"matching_cases": len(baseline)}


if __name__ == "__main__":
    print(json.dumps({"traces": trace_stats(), "mcp_fixture": compare_fixture(),
                      "algorithm_fixture": compare_algorithm()}, indent=2))
