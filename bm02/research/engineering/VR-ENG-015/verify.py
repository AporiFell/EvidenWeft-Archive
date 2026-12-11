"""Verify full evidence, ordered commits and timings against the preregistered gates."""
from argparse import ArgumentParser
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path

EXPECTED_PRODUCTS = {
    "visureach": "6466eebe6b618598b6e1a8c33a34f2d33ed62dbe",
    "prediloom": "9e212088c930bce2e02d24ef74dbc337ab0a0726",
}
BASELINE = "45b1fd5c177997982a63ccd72e0440118960c5f9"
BUDGET = 1_334_217_984
SOURCE = "d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b"
D5_PTS = [8900, 9500, 10000, 18000, 18300, 18600, 38900, 39500, 40000, 48000, 48300, 48600]
DELIVERED_PTS = [8900, 18600, 38900, 48600]
PREFIX = ("open", "goal", "lookup_before", "query", "latest", "originals")


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def semantics(receipt):
    fields = ("source_sha256", "catalogue_digest", "catalogue_count_by_window",
              "catalogue_ordered_pts", "catalogue_roles", "cache_end", "verified_originals")
    result = {key: receipt[key] for key in fields}
    result["tools"] = {
        label: {key: value for key, value in step.items() if key != "timing"}
        for label, step in receipt["steps"].items() if label in (*PREFIX, "query_after_delivery")
    }
    return result


def session_summary(path, tag, candidate):
    receipt = json.loads((path / f"{tag}.json").read_text())
    bridge = rows(path / f"{tag}-bridge.jsonl")
    host = rows(path / f"{tag}-host.jsonl")

    def unique(kind):
        row, = [r for r in bridge if r["kind"] == kind]
        return row

    assert receipt["products"] == EXPECTED_PRODUCTS | {"evidenweft": candidate}
    assert receipt["source_sha256"] == SOURCE and receipt["catalogue_ordered_pts"] == D5_PTS
    assert receipt["catalogue_count_by_window"] == {"0": 6, "1": 6}
    assert [r["pts"] for r in receipt["verified_originals"]] == DELIVERED_PTS
    assert [r["window"] for r in bridge if r["kind"] == "work_start"] == [0, 1]
    assert unique("budget")["required_bytes"] == BUDGET
    decision = unique("decision")
    pool = [r for r in bridge if r["kind"] == "pool_create"]
    assert len(pool) == int(decision["parallel"])
    assert decision["at_ns"] < unique("prepare_begin")["at_ns"]
    assert all(r["workers"] == 2 for r in pool)
    order = [r["name"] for r in bridge if r["kind"] == "published"]
    assert [n.split("-")[0] for n in order if n.endswith("-foreground.zlib")] == ["0", "1"]
    assert [n for n in order if n.endswith("-D5.json")] == ["0-D5.json", "1-D5.json"]
    assert order[-1] == "complete.json"
    if candidate != BASELINE:
        coordination = unique("coordination")
        assert coordination["granted"] == decision["parallel"]
        assert coordination["at_ns"] < unique("decision")["at_ns"]
        assert unique("coordination_exit")["at_ns"] > max(r["at_ns"] for r in bridge if r["kind"] == "work_ready")
    else:
        coordination = {}
    start = next(r["at_ns"] for r in host if r["kind"] == "call_start" and r["tool"] == "video_open")
    end = next(r["at_ns"] for r in host if r["kind"] == "call_end" and r["tool"] == "delivery_request")
    calls = [(r["at_ns"], host[i + 1]["at_ns"]) for i, r in enumerate(host)
             if r["kind"] == "call_start" and r["tool"] == "observation_query" and not r["lookup"] and not r["order"]]
    stats = {
        "parallel": decision["parallel"], "headroom": unique("headroom"),
        "node_pid": host[0]["pid"], "cache_id": host[0]["cache_id"], "bridge_pid": unique("bridge_enter")["pid"],
        "admission_ns": decision["at_ns"], "coordination_ms": coordination.get("elapsed_ns", 0) / 1e6,
        "prefix_tool_wall_s": sum(receipt["steps"][key]["timing"]["wall_s"] for key in PREFIX),
        "prefix_cpu_s": sum(receipt["steps"][key]["timing"]["cpu_s"] for key in PREFIX),
        "D5": receipt["steps"]["query"]["timing"],
        "prefix_start_ns": start, "prefix_end_ns": end, "D5_bounds_ns": calls[0],
        "work_start_ns": min(r["at_ns"] for r in bridge if r["kind"] == "work_start"),
        "work_finish_ns": max(r["at_ns"] for r in bridge if r["kind"] == "work_ready"),
    }
    return stats, semantics(receipt)


def pair_summary(path, candidate, reference):
    meta = json.loads((path / "pair.json").read_text())
    sessions = {}
    for tag in "AB":
        stat, evidence = session_summary(path, tag, candidate)
        assert evidence == reference, (path.name, tag, "Semantic or original evidence mismatch")
        sessions[tag] = stat
    for field in ("node_pid", "bridge_pid", "cache_id"):
        assert sessions["A"][field] != sessions["B"][field]
    hA, hB = (s["headroom"] for s in sessions.values())
    for field in ("cgroup_device", "cgroup_inode", "cgroup_namespace", "membership"):
        assert hA[field] == hB[field]
    assert all(h["actual_bytes"] > 2 * BUDGET for h in (hA, hB))
    for h in (hA, hB):
        assert h["injected"] == meta["low_injected"]
        if meta["low_injected"]:
            assert BUDGET <= h["input_bytes"] < 2 * BUDGET
    if meta["low_injected"] and candidate != BASELINE:
        preferred = meta["first"]
        assert "".join(tag for tag, s in sessions.items() if s["parallel"]) == preferred
        second = {"A": "B", "B": "A"}[preferred]
        assert sessions[preferred]["admission_ns"] < sessions[second]["admission_ns"] < sessions[preferred]["work_finish_ns"]
    else:
        assert all(s["parallel"] for s in sessions.values())
    probe = json.loads(gzip.decompress((path / "rss.json.gz").read_bytes()))
    prefix_lo = min(s["prefix_start_ns"] for s in sessions.values())
    prefix_hi = max(s["prefix_end_ns"] for s in sessions.values())
    d5_lo = min(s["D5_bounds_ns"][0] for s in sessions.values())
    d5_hi = max(s["D5_bounds_ns"][1] for s in sessions.values())
    prefix_samples = [r for r in probe if prefix_lo <= r["at_ns"] <= prefix_hi]
    d5_samples = [r for r in probe if d5_lo <= r["at_ns"] <= d5_hi]
    overlap = (min(s["work_finish_ns"] for s in sessions.values())
               - max(s["work_start_ns"] for s in sessions.values()))
    assert overlap > 0
    return {
        "versions": {"evidenweft": candidate, **EXPECTED_PRODUCTS},
        "sessions": sessions,
        "prefix_pair_wall_s": (prefix_hi - prefix_lo) / 1e9,
        "D5_pair_wall_s": (d5_hi - d5_lo) / 1e9,
        "prefix_pair_cpu_s": sum(s["prefix_cpu_s"] for s in sessions.values()),
        "D5_pair_cpu_s": sum(s["D5"]["cpu_s"] for s in sessions.values()),
        "overlap_window_work_s": overlap / 1e9,
        "D5_pair_peak_total_rss_mib": max(r["combined_rss_bytes"] for r in d5_samples) / (1 << 20),
        "prefix_pair_peak_total_rss_mib": max(r["combined_rss_bytes"] for r in prefix_samples) / (1 << 20),
        "D5_cgroup_peak_current_mib": max(r["cgroup_current_bytes"] for r in d5_samples) / (1 << 20),
        "prefix_cgroup_peak_current_mib": max(r["cgroup_current_bytes"] for r in prefix_samples) / (1 << 20),
        "samples_in_D5": len(d5_samples),
        "max_sample_gap_ms_during_D5": max(b["at_ns"] - a["at_ns"] for a, b in zip(d5_samples, d5_samples[1:])) / 1e6,
        "coordination_metadata": meta["coordination_metadata"],
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("candidate")
    args = parser.parse_args()
    reference = semantics(json.loads((args.results / "real-base-ab/A.json").read_text()))
    stats = {}
    controls = {}
    for order in ("ab", "ba"):
        for budget in ("real", "one"):
            base, coord = f"{budget}-base-{order}", f"{budget}-coord-{order}"
            stats[base] = pair_summary(args.results / base, BASELINE, reference)
            stats[coord] = pair_summary(args.results / coord, args.candidate, reference)
            previous = stats[base]["prefix_pair_wall_s"]
            current = stats[coord]["prefix_pair_wall_s"]
            maximum = max(previous * 0.10, 1) if budget == "real" else previous * 0.15
            controls[f"{budget}-{order}"] = {
                "wall_change_s": current - previous,
                "wall_change_pct": (current - previous) / previous * 100,
                "wall_growth_threshold_s": maximum, "wall_gate_passed": current - previous <= maximum,
                "peak_D5_tree_rss_change_mib": stats[coord]["D5_pair_peak_total_rss_mib"] - stats[base]["D5_pair_peak_total_rss_mib"],
            }
    fault = json.loads((args.results / "failure-retry.json").read_text())
    default = json.loads((args.results / "default-serial.json").read_text())
    assert fault["products"]["evidenweft"] == default["products"]["evidenweft"] == args.candidate
    fault_semantics = semantics(fault)
    assert semantics(default) == reference
    cold_decoding, retry_decoding = [], []
    fresh_copy = deepcopy(reference)
    for step in ("query", "latest", "query_after_delivery"):
        for complete, values in ((fresh_copy, cold_decoding), (fault_semantics, retry_decoding)):
            catalogue = complete["tools"][step]["semantics"]["computed_scope"]["demand_coverage"]["catalogue"]
            values.append(catalogue["computation"].pop("raster_emitted_by_decoder"))
    assert cold_decoding == [599, 599, 599] and retry_decoding == [0, 0, 0]
    assert fault_semantics == fresh_copy
    assert fault["steps"]["injected"]["error"] and not fault["fault_processes_alive"]
    for field in ("D5_nominations", "foreground", "motion", "D5_complete", "pending"):
        assert not fault["after_fault"][field]
    assert len([r for r in fault["trace"] if r["kind"] == "pool_create"]) == 2
    assert not [r for r in default["trace"] if r["kind"] in ("observe_headroom", "pool_create")]
    print(json.dumps({
        "measurements": stats, "paired_controls": controls, "all_wall_gates_passed": all(
            r["wall_gate_passed"] for r in controls.values()),
        "semantic_hash": sha256(json.dumps(reference, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "common_catalogue_pts": D5_PTS, "verified_originals": reference["verified_originals"],
        "common_cache": reference["cache_end"],
        "fault_and_retry": {
            "D5_failure_s": fault["steps"]["injected"]["timing"]["wall_s"],
            "D5_retry_s": fault["steps"]["query"]["timing"]["wall_s"],
            "uncomputed_after_failure": fault["steps"]["lookup_after_fault"]["semantics"]["computed_scope"]["measurements"]["dimensions"]["D5"]["status"],
            "original_evidence_and_cache_equal": True, "two_pool_starts": True, "no_partial_commits": True,
            "raster_emitted_by_decoder_cold": cold_decoding[0],
            "raster_emitted_by_decoder_retry": retry_decoding[0],
        },
        "default_serial_unchanged": True,
        "lease_checks": json.loads((args.results / "lease-checks.json").read_text()),
    }, indent=2))


if __name__ == "__main__":
    main()
