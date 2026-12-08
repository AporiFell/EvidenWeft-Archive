"""Verify persisted evidence and add candidate digests after timed runs finish."""
import argparse
import json
from pathlib import Path
from windows_host_runner import record_candidate_digests


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-root", type=Path, required=True)
    args = p.parse_args()
    summary = args.run_root / "summary.json"
    data = json.loads(summary.read_text(encoding="utf-8"))
    if data.get("mode") != "replay":
        raise SystemExit("Expected a replay summary")
    for task, case in data["cases"].items():
        for label, arm in (("CP03", "CP03"), ("candidate", "ISI2")):
            if label in case:
                cache = args.run_root / "runs" / f"{task}__{arm}" / "cache"
                record_candidate_digests(cache, case[label]["result"]["steps"])
                evidence_refs = []
                for ledger in sorted((cache / "sessions").glob("*.jsonl")):
                    for line in ledger.read_text(encoding="utf-8").splitlines():
                        if line.strip():
                            for frame in json.loads(line).get("frames", []):
                                if frame.get("evidence_id"):
                                    evidence_refs.append({"evidence_id": frame["evidence_id"], "pts": frame.get("pts")})
                case[label]["result"]["evidence_references"] = evidence_refs
                feature_events = []
                for receipt in cache.rglob("window-features.json"):
                    feature_events.extend(json.loads(receipt.read_text(encoding="utf-8")))
                case[label]["result"]["window_feature_events"] = feature_events
                case[label]["result"]["analysis_png_count"] = sum(
                    1 for file in cache.rglob("*.png") if "analysis" in file.parts)
    summary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
