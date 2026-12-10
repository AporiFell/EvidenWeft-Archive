"""Check M01 semantic parity and report historical and order-control measurements."""
import argparse
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
EW = {"baseline": "323df669bb806984e18c25b3a75756504d646491",
      "candidate": "87f41cc242458f422821e18de9f971d0205e07cc"}


def check_parity(baseline, candidate):
    for key in ("case", "native_png", "independent_source"):
        assert baseline[key] == candidate[key], key
    for original in baseline["independent_source"]:
        assert original["equal"], original
    assert baseline["native_png"]
    for key in baseline["provenance"].keys() - {"evidenweft"}:
        assert baseline["provenance"][key] == candidate["provenance"][key], key
    assert [item["provenance"]["evidenweft"] for item in (baseline, candidate)] == list(EW.values())
    for left, right in zip(baseline["calls"], candidate["calls"], strict=True):
        omitted = {"timing", "motion_features", "demand"}
        assert {k: v for k, v in left.items() if k not in omitted} == {
            k: v for k, v in right.items() if k not in omitted}, left["event"]
        for b, c in zip(left["demand"], right["demand"], strict=True):
            assert {k: v for k, v in b.items() if k != "stages"} == {
                k: v for k, v in c.items() if k != "stages"}, left["event"]
    return {
        "matching_calls": len(baseline["calls"]),
        "query_semantics_matches": sum("semantic_sha256" in row for row in baseline["calls"]),
        "native_png_and_source_rgb_matches": len(baseline["native_png"]),
        "transport_matches": sum(len(row["transport_sha256"]) for row in baseline["calls"]),
        "errors": [row["event"] for row in baseline["calls"] if row["error"]],
    }


def count_event(row):
    stages, = [item["stages"] for item in row["demand"]]
    return {
        "wall_s": row["timing"]["wall_s"],
        "cpu_s": row["timing"]["cpu_s"],
        "peak_rss_mib": round(row["timing"]["peak_tree_rss_bytes"] / 2**20, 2),
        "support_and_output": [row["demand"][0][key] for key in ("support", "output")],
        "registration_pairs_computed": stages.get("registration_pairs_computed", 0),
        "registration_pairs_reused": stages.get("registration_cache_hits", 0),
        "analysis_raster_emits": stages.get("raster_emitted_by_decoder", 0),
        "motion_features": row["motion_features"],
    }


def describe(data):
    rows = data["calls"]
    return {
        "wall_s": round(sum(row["timing"]["wall_s"] for row in rows), 5),
        "cpu_s": round(sum(row["timing"]["cpu_s"] for row in rows), 4),
        "peak_rss_mib": round(max(row["timing"]["peak_tree_rss_bytes"] for row in rows) / 2**20, 2),
        "final_cache_bytes": sum(item["bytes"] for item in data["cache"].values()),
        "final_cache_files": sum(item["files"] for item in data["cache"].values()),
        "motion_cache_storage": data["registration_storage"],
        "queries": {str(row["event"]): count_event(row) for row in rows if row["tool"] == "observation_query"},
    }


def check_mechanism(case, baseline, candidate):
    b, c = baseline["queries"], candidate["queries"]
    stage_keys = ("registration_pairs_computed", "registration_pairs_reused", "analysis_raster_emits")
    if case == "history":
        for event, work in (("31", (599, 0, 600)), ("70", (0, 599, 0)), ("72", (0, 599, 0))):
            for arm in (b, c):
                assert tuple(arm[event][key] for key in stage_keys) == work, (case, event, arm)
        assert not c["31"]["motion_features"]
        for event in ("70", "72"):
            assert not b[event]["motion_features"]
            assert c[event]["motion_features"][0]["status"] == "hit"
        assert baseline["motion_cache_storage"] == candidate["motion_cache_storage"]
    else:
        assert tuple(b["31"][key] for key in stage_keys) == (599, 0, 0)
        assert tuple(c["31"][key] for key in stage_keys) == (0, 599, 0)
        assert c["31"]["motion_features"][0]["status"] == "hit"
        assert candidate["motion_cache_storage"]["roi_registration"]["files"] == 0

    for queries in (b, c):
        # Global charts use the WindowFeatures counter rather than ROI registration_pairs_computed.
        motion, = queries["38"]["motion_features"]
        assert motion["feature"] == "motion" and motion["status"] == "miss" and motion["compute_ns"] > 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path, default=RESULTS)
    args = parser.parse_args()
    result = {}
    for case in ("history", "control"):
        result[case] = {}
        for order in ("ab", "ba"):
            baseline, candidate = (json.loads((args.results / f"{case}-{arm}-{order}.json").read_text())
                                   for arm in EW)
            parity = check_parity(baseline, candidate)
            assert not parity["errors"], parity
            b, c = describe(baseline), describe(candidate)
            check_mechanism(case, b, c)
            result[case][order] = {"parity": parity, "baseline": b, "candidate": c,
                                   "run_order": list(EW) if order == "ab" else list(reversed(EW))}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
