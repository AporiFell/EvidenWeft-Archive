"""Verify the segmented counts and summarize the two engineering repeats."""
import argparse
import json
from pathlib import Path

from wire_replay import summarize


def read(folder, name):
    return json.loads((folder / f"{name}.json").read_text())


def verify_engineering(rep):
    assert rep["sample"] == "VR-ENG-004 M05 engineering"
    assert rep["exact_wire_roundtrip"] and rep["fresh_dictionary_rejects_unresolved_ref"]
    assert rep["actual_outbound_model_request_bytes"] is None and rep["model_tokens_measured"] is None
    rows = rep["rows"]
    assert [r["step"] for r in rows] == list(range(1, 17))
    assert [r["step"] for r in rows if r["error"]] == [16]
    assert rep["whole"] == summarize(rows)
    for key in ("ordinary", "positive_control"):
        assert rep[key] == summarize([r for r in rows if r["group"] == key])
    assert rep["ordinary"]["image_count_by_repeat"] == {"first": 6}
    assert rep["ordinary"]["reused_source_references"] == 3
    assert rep["positive_control"]["image_count_by_repeat"] == {
        "same_evidence_same_purpose": 1, "same_evidence_different_purpose": 2}
    assert [x["ordinal"] for x in rep["independent_native_rgb"]] == [0, 25, 50]
    assert all(x["equal"] and x["native_rgb"] == x["source_rgb"] for x in rep["independent_native_rgb"])
    for key in ("ordinary_product_session_ledger", "product_session_ledger"):
        assert rep[key]["bytes"] == rep[key]["replica_bytes"]
    for row in rows:
        assert row["response_wire_bytes"] == row["framing_bytes"] + row["json_escaped_text_bytes"] + sum(
            image["base64_bytes"] for image in row["images"])
    assert rows[6]["pair_source_pts"] == [0, 1000]


def comparable(row):
    volatile = {"wall_s", "cpu_s", "peak_tree_rss_bytes", "rss_samples", "raw_response_sha256"}
    return {key: value for key, value in row.items() if key not in volatile}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args()
    before, after = (read(args.results, "engineering-" + tag) for tag in "ab")
    for rep in (before, after):
        verify_engineering(rep)
    assert before["independent_native_rgb"] == after["independent_native_rgb"]
    assert before["input_sha256"] == after["input_sha256"]
    for a, b in zip(before["rows"], after["rows"], strict=True):
        assert comparable(a) == comparable(b), a["step"]
    runs = read(args.results, "historical-t09")["runs"]
    assert len(runs) == 3
    historical = {key: sum(row[key] for row in runs) for key in (
        "tool_calls", "tool_errors_reported", "observed_attachment_rows", "reported_attachment_bytes",
        "duplicate_attachment_count_reported", "crop_and_view_pack_parent_mentions",
        "repeated_parent_mentions", "repeated_parent_with_new_view_or_purpose_signature")}
    historical["separate_source_frame_registrations"] = sum(
        row["separate_image_matching_summary"]["resolved_matches"] for row in runs)
    historical["separate_unresolved_registrations"] = sum(
        row["separate_image_matching_summary"]["unresolved"] for row in runs)
    groups = {}
    for key in ("ordinary", "positive_control", "whole"):
        stats = {}
        for field, value in before[key].items():
            if field in ("tool_wall_s", "tool_cpu_s", "sampled_peak_tree_rss_bytes"):
                stats[field + "_repeats"] = [value, after[key][field]]
            else:
                assert value == after[key][field], (key, field)
                stats[field] = value
        stats["joint_net_wire_savings_pct"] = round(
            100 * stats["offline_reference_net_saved_bytes"]["joint"] / stats["response_wire_bytes"], 4)
        groups[key] = stats
    print(json.dumps({"historical_t09": historical, "engineering_m05": groups,
                      "offline_wire_roundtrip_responses": len(before["rows"]) + len(after["rows"]),
                      "offline_dictionary_schemes": ["text_only", "image_only", "joint"],
                      "actual_assembled_host_context_bytes": None, "model_tokens": None}, indent=2))


if __name__ == "__main__":
    main()
