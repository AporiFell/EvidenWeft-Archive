"""Extract publishable numeric telemetry from a local Windows SDK replay.

Original model prose, raw SDK events, source paths and media stay local. The
output contains tool ordering, status, measurements, candidate digests, PTS,
attachment and original-image hashes, and evidence references only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re


def clean(value):
    if isinstance(value, list):
        return [clean(x) for x in value]
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()
                if key not in {"path", "source_path", "video_path", "manifest_path"}}
    if isinstance(value, str):
        return re.sub(r"[A-Za-z]:[\\/][^\s\"']+", "<local-path>", value)
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    public = {"paid_model_calls": data["paid_model_calls"], "mode": data["mode"], "cases": {}}
    allowed_step = {"idx", "name", "wall_s", "isError", "original_isError", "images_delivered",
                    "attachment_ids", "evidence_pts", "result_ref", "observation_query", "persisted_candidates",
                    "persisted_result_status"}
    for task, case in data["cases"].items():
        dest = public["cases"].setdefault(task, {})
        for arm in ("CP03", "candidate"):
            if arm not in case:
                continue
            result = case[arm]["result"]
            steps = []
            for step in result["steps"]:
                row = {key: clean(value) for key, value in step.items() if key in allowed_step}
                if "error" in step:
                    err = step["error"]
                    row["error_sha256"] = hashlib.sha256(err.encode("utf-8")).hexdigest()
                    row["error_category"] = "ENAMETOOLONG" if "ENAMETOOLONG" in err else "tool_error"
                steps.append(row)
            dest[arm] = {key: clean(result[key]) for key in
                ("summary", "host_metrics", "cache_stats", "original_frame_receipts",
                 "paid_model_requests", "provider_start_intercepted", "finish")}
            dest[arm]["evidence_references"] = clean(result.get("evidence_references", []))
            dest[arm]["window_feature_events"] = clean(result.get("window_feature_events", []))
            dest[arm]["analysis_png_count"] = result.get("analysis_png_count")
            dest[arm]["steps"] = steps
        if "error" in case:
            dest["runner_failure_sha256"] = hashlib.sha256(case["error"].encode()).hexdigest()
    args.out.write_text(json.dumps(public, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
