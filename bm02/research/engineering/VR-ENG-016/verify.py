"""Verify real SDK topology, safe controls and byte-exact evidence against frozen receipts."""
from argparse import ArgumentParser
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURE = "d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b"
CANDIDATE = "f6788dc7b18afb08fb068a86b5eb157c97d3c583"
BUDGET = 1_334_217_984
ONE = 1_434_881_280
EXPECTED_STEPS = [
    ("open", "video_open"), ("goal", "observation_goal"), ("lookup_before", "observation_query"),
    ("query", "observation_query"), ("latest", "observation_query"), ("originals", "delivery_request"),
    ("query_after_delivery", "observation_query"),
]
DYNAMIC = {
    "evidence_view_pack": "original_access.localized_crop",
    "evidence_crop": "original_access.localized_crop",
    "visual_compare": "spatial_relation_evidence.pair_measurement",
    "compare_object_views": "spatial_relation_evidence.local_roi_comparison",
    "relation_figure2": "spatial_relation_evidence.figure_graph",
    "amr_scope": "scope_refinement.amr_tree_query",
}


def one(records, kind):
    result, = [row for row in records if row["kind"] == kind]
    return result


def compare_evidence(host, reference):
    assert host["end_reason"] == "completed"
    assert [tuple(row[k] for k in ("label", "name")) for row in host["tools"]] == EXPECTED_STEPS
    assert host["catalogue_pts"] == reference["catalogue_ordered_pts"]
    assert host["catalogue_digest"] == reference["catalogue_digest"]
    assert host["originals"] == reference["verified_originals"]
    assert host["cache"] == reference["cache_end"]
    assert len(host["messages"]) == len(EXPECTED_STEPS) + 1
    # Two distinct Files payloads are referenced by four independently addressed originals.
    assert {p["payload_sha256"] for p in host["file_uploads"]} == {
        p["attachment_sha256"] for p in host["originals"]
    }
    assert len(host["file_uploads"]) == 2
    for row in host["tools"]:
        prior = reference["steps"][row["label"]]
        assert row["error"] == prior["error"] is False
        assert row["pts"] == prior["pts"] and row["file_hashes"] == prior["images_sha256"]
        if "semantics" not in row:
            continue
        native = row["semantics"].copy()
        previous = prior["semantics"].copy()
        native_dynamic = native.pop("further_investigation")
        static_menu = previous.pop("further_investigation")
        for native_tool, static_tool in zip(native_dynamic, static_menu, strict=True):
            tool = static_tool["tool"]
            assert static_tool["status"] == "active_in_session"
            expected = static_tool if tool not in DYNAMIC else {
                "tool": tool, "status": "on_demand",
                "activate_via": {"tool": "observer_guide", "arguments": {"capability": DYNAMIC[tool]}},
            }
            assert native_tool == expected
        assert [r["tool"] for r in native_dynamic if r["status"] == "on_demand"] == list(DYNAMIC)
        assert native == previous, (host["session"], row["label"], "D5 or evidence semantic mismatch")


def topology(host, label, expected, injected):
    assert host["exit"] == 0 and host["session"] == f"vr016-{label}"
    assert host["guard"] == ["VR005_OUTBOUND_FETCH_BLOCKED", "VR005_OUTBOUND_SOCKET_BLOCKED"]
    bridge = host["bridge"]
    entry = one(bridge, "bridge_enter")
    snapshot = one(bridge, "headroom")
    decision = one(bridge, "decision")
    arbitration = one(bridge, "coordination")
    assert entry["parent_pid"] == host["host_pid"] and entry["workers_env"] == "2"
    assert entry["uid"] == entry["coordination_uid"] and entry["coordination_mode"] == "0o700"
    for key in ("cgroup_device", "cgroup_inode", "cgroup_namespace", "membership"):
        assert snapshot[key] == entry[key]
    assert snapshot["actual_bytes"] >= 2 * BUDGET
    assert snapshot["injected"] is injected
    assert snapshot["input_bytes"] == (ONE if injected else snapshot["actual_bytes"])
    assert one(bridge, "budget")["required_bytes"] == BUDGET
    assert decision["parallel"] is arbitration["granted"] is expected
    assert arbitration["at_ns"] < decision["at_ns"] < one(bridge, "prepare_begin")["at_ns"]
    assert [r["workers"] for r in bridge if r["kind"] == "pool_create"] == ([2] if expected else [])
    return entry, snapshot, decision, arbitration


def result_boundaries(host, cancelled):
    events = host["sdk_events"]
    calls = [r["at_ns"] for r in events if r.get("event") == "tool/call"]
    results = [r["at_ns"] for r in events if r.get("event") == "tool/result"]
    bounds = {"d5_call_at_ns": calls[3]}
    if cancelled:
        assert len(calls) == 4 and len(results) <= 4
        bounds["shutdown_at_ns"], = [r["at_ns"] for r in events if r.get("method") == "shutdown"]
        bounds["shutdown_ack_at_ns"], = [r["at_ns"] for r in events if r.get("id") == 3 and r["direction"] == "host" and not r["error"]]
        return bounds
    assert len(calls) == len(results) == len(EXPECTED_STEPS)
    assert all(calls[index] < results[index] for index in range(len(calls)))
    bounds["d5_result_at_ns"] = results[3]
    bounds["first_tool_at_ns"] = calls[0]
    bounds["original_delivered_at_ns"] = results[5]
    return bounds


def compare_topology(results, mode, reference):
    path = results / mode
    run = json.loads((path / "run.json").read_text())
    assert run["mode"] == mode and run["evidenweft"] == CANDIDATE
    assert run["fixture_sha256"] == FIXTURE and run["clock_frames"] == 599 and run["clock_time_base"] == "1/1000"
    assert run["actual_entry_headroom_bytes"] >= 2 * BUDGET + (1 << 30)
    hosts, entries, metrics = {}, {}, {}
    for label in "AB":
        host = hosts[label] = json.loads((path / f"{label}.json").read_text())
        expect = mode != "one" or label == "A"
        entry, snapshot, decision, arbitration = topology(host, label, expect, mode != "real")
        entries[label] = entry
        cancelled = mode == "cancel" and label == "A"
        bounds = result_boundaries(host, cancelled)
        bridge = host["bridge"]
        stat = metrics[label] = {
            "host_pid": host["host_pid"], "bridge_pid": entry["pid"], "parallel": expect,
            "host_wall_s": host["host_wall_s"], **host["host_wait_usage"],
            "eligibility_observed_bytes": snapshot["input_bytes"],
            "actual_observed_bytes": snapshot["actual_bytes"],
            "coordination_ms": arbitration["elapsed_ns"] / 1e6,
            "admission_at_ns": decision["at_ns"], **bounds,
            "cache_bytes": host["cache_bytes"], "host_data_bytes": host["host_data_bytes"],
            "messages": len(host["messages"]), "files_uploads": len(host["file_uploads"]),
            "messages_body_bytes": sum(r["bytes"] for r in host["messages"]),
            "files_payload_bytes": sum(r["image_bytes"] for r in host["file_uploads"]),
        }
        if cancelled:
            assert host["end_reason"] == "SDK shutdown during D5"
            assert host["active_leases_before_shutdown"] == 1 and host["active_leases_after_shutdown"] == 0
            assert not host["cancelled_child_alive"] and len(host["while_active"]["pending"]) == 1
            assert all(not rows for rows in host["cancelled_state"].values())
            assert not [r for r in bridge if r["kind"] in ("work_ready", "published", "coordination_exit")]
            stat["shutdown_release_s"] = (bounds["shutdown_ack_at_ns"] - bounds["shutdown_at_ns"]) / 1e9
            # The work hook would time out at 15 s. The host reaped it long before then.
            assert one(bridge, "work_start")["at_ns"] < bounds["shutdown_at_ns"] < host["host_end_ns"]
            assert (host["host_end_ns"] - bounds["shutdown_at_ns"]) / 1e9 < 5
        else:
            compare_evidence(host, reference)
            publish = [r["name"] for r in bridge if r["kind"] == "published"]
            assert [n.split("-")[0] for n in publish if n.endswith("-foreground.zlib")] == ["0", "1"]
            assert [n for n in publish if n.endswith("-D5.json")] == ["0-D5.json", "1-D5.json"]
            assert publish[-1] == "complete.json"
            assert len([r for r in bridge if r["kind"] == "work_start"]) == 2
            assert one(bridge, "coordination_exit")["at_ns"] < bounds["d5_result_at_ns"]
            stat["d5_sdk_event_wall_s"] = (bounds["d5_result_at_ns"] - bounds["d5_call_at_ns"]) / 1e9
            stat["d5_provider_roundtrip_wall_s"] = next(
                (tool["next_request_at_ns"] - tool["dispatch_at_ns"]) / 1e9 for tool in host["tools"]
                if tool["label"] == "query"
            )
            stat["window_work_start_ns"] = min(r["at_ns"] for r in bridge if r["kind"] == "work_start")
            stat["window_work_finish_ns"] = max(r["at_ns"] for r in bridge if r["kind"] == "work_ready")
    for key in ("parent_pid", "pid"):
        assert entries["A"][key] != entries["B"][key]
    scope_keys = ("coordination_device", "coordination_inode", "coordination_uid", "coordination_mode",
                  "cgroup_device", "cgroup_inode", "cgroup_namespace", "membership")
    assert all(entries["A"][key] == entries["B"][key] for key in scope_keys)
    if mode == "cancel":
        assert hosts["A"]["host_end_ns"] < metrics["B"]["d5_call_at_ns"] < metrics["B"]["admission_at_ns"]
        first = metrics["B"]["first_tool_at_ns"]
        last = metrics["B"]["original_delivered_at_ns"]
        overlap = None
    else:
        first = min(r["first_tool_at_ns"] for r in metrics.values())
        last = max(r["original_delivered_at_ns"] for r in metrics.values())
        overlap = (min(r["window_work_finish_ns"] for r in metrics.values())
                   - max(r["window_work_start_ns"] for r in metrics.values())) / 1e9
        assert overlap > 0
        if mode == "one":
            assert metrics["A"]["admission_at_ns"] < metrics["B"]["admission_at_ns"] < metrics["A"]["window_work_finish_ns"]
    sample_lo = min(m["d5_call_at_ns"] for m in metrics.values())
    sample_hi = max(m.get("d5_result_at_ns", h["host_end_ns"]) for m, h in zip(metrics.values(), hosts.values(), strict=True))
    timeline = json.loads(gzip.decompress((path / "samples.json.gz").read_bytes()))
    in_d5 = [sample for sample in timeline if sample_lo <= sample["at_ns"] <= sample_hi]
    return {
        "hosts": metrics, "scope": {key: entries["A"][key] for key in scope_keys},
        "host_pair_wall_s": (max(h["host_end_ns"] for h in hosts.values()) - min(h["host_start_ns"] for h in hosts.values())) / 1e9,
        "tools_to_originals_pair_wall_s": (last - first) / 1e9,
        "host_pair_cpu_s": sum(m["cpu_total_s"] for m in metrics.values()),
        "paired_current_peak_process_tree_rss_mib": max(r["combined_rss_bytes"] for r in timeline) / (1 << 20),
        "d5_current_peak_process_tree_rss_mib": max(r["combined_rss_bytes"] for r in in_d5) / (1 << 20),
        "d5_current_peak_cgroup_mib": max(r["cgroup_current_bytes"] for r in in_d5) / (1 << 20),
        "d5_work_overlap_s": overlap, "d5_rss_samples": len(in_d5),
        "lease_metadata": run["domain_files"],
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    reference = json.loads((HERE.parent / "VR-ENG-015/results/real-base-ab/A.json").read_text())
    previous_host = json.loads((HERE.parent / "VR-ENG-005/results/installation.json").read_text())
    installed = json.loads((args.results / "installation.json").read_text())
    for field in ("cli_sha256", "host_package_manifests", "dependency_lock_sha256", "product"):
        assert installed[field] == previous_host[field]
    assert installed["host_package_manifests"]["dsh"]["version"] == "0.2.0-rc.2"
    data = {mode: compare_topology(args.results, mode, reference) for mode in ("real", "one", "cancel")}
    print(json.dumps({
        "modes": data, "D5_catalogue_pts": reference["catalogue_ordered_pts"],
        "native_dynamic_controls": DYNAMIC, "originals": reference["verified_originals"],
        "cache_matches_frozen_static_reference": True, "original_evidence_semantics_equal": True,
        "native_sdk_shutdown_released_lease": True,
        "external_provider_requests": 0, "model_tokens": None, "real_lower_limit_applied": False,
    }, indent=2))


if __name__ == "__main__":
    main()
