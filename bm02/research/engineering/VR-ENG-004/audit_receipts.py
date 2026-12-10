"""Derive only counts supported by the published BM02-08 T09 receipts."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def measure(run):
    refs = defaultdict(set)
    repeats, changed_view, label_missing = 0, 0, 0
    request_matches = Counter()
    runtime_images = defaultdict(list)
    for item in run["images"]:
        runtime_images[item["tool"]].append(item["bytes"])
    for call in run["calls"]:
        tool, args = call["name"], call["arguments"]
        if tool in ("source_resample", "delivery_request"):
            request_matches[json.dumps([tool, args], sort_keys=True)] += 1
        views = args.get("views", []) if tool == "evidence_view_pack" else [args] if tool == "evidence_crop" else []
        for view in views:
            ref = view["evidence_id"]
            signature = json.dumps([tool, view.get("native_xywh"), args.get("scale", 1),
                                    view.get("label"), args.get("reason")], sort_keys=True)
            if ref in refs:
                repeats += 1
                changed_view += signature not in refs[ref]
            refs[ref].add(signature)
            label_missing += tool == "evidence_crop" or not view.get("label")
    return {
        "run_id": run["run_id"],
        "tool_calls": len(run["calls"]),
        "tool_errors_reported": run["tool_errors"],
        "attachment_count_reported": run["image_attachment_count"],
        "unique_attachment_count_reported": run["unique_image_attachments"],
        "duplicate_attachment_count_reported": run["duplicate_image_attachments"],
        "observed_attachment_rows": len(run["images"]),
        "attachment_rows_by_tool": {tool: {"count": len(sizes), "bytes": sum(sizes)}
                                    for tool, sizes in sorted(runtime_images.items())},
        "reported_attachment_bytes": sum(item["bytes"] for item in run["images"]),
        "repeated_exact_delivery_or_resample_request_arguments": sum(n - 1 for n in request_matches.values()),
        "crop_and_view_pack_parent_mentions": len(refs) + repeats,
        "distinct_parent_ids_in_derivation_arguments": len(refs),
        "repeated_parent_mentions": repeats,
        "repeated_parent_with_new_view_or_purpose_signature": changed_view,
        "crop_or_pack_views_without_view_label": label_missing,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path)
    parser.add_argument("--frame-provenance", type=Path, required=True)
    args = parser.parse_args()
    raw = args.receipts.read_bytes()
    scans = [measure(r) for r in json.loads(raw)["runs"]
             if r["condition"] == "C" and r["task_id"] == "T09_real_bottle_flip"]
    assert len(scans) == 3
    provenance = args.frame_provenance.read_bytes()
    matches = json.loads(provenance)["runs"]
    for result in scans:
        image_matches = matches[result["run_id"]]
        result["separate_image_matching_summary"] = {key: image_matches[key] for key in (
            "resolved_matches", "unresolved", "matched_pts_ms_range", "max_gap_ms")}
        assert result["observed_attachment_rows"] == result["attachment_count_reported"]
    print(json.dumps({"receipt_sha256": hashlib.sha256(raw).hexdigest(),
                      "frame_provenance_sha256": hashlib.sha256(provenance).hexdigest(), "runs": scans,
                      "unobserved": ["raw MCP wire", "actual assembled host context", "outbound provider bodies",
                                     "payload equality independent of receipt's duplicate counter",
                                     "per-call text and negotiated image tokens"]}, indent=2))


if __name__ == "__main__":
    main()
