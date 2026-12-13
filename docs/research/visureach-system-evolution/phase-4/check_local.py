"""Independent consistency check for local phase-4 trials.py --detail output. No release writes."""
import argparse
from collections import Counter
from itertools import product
import json
from math import isfinite
from pathlib import Path
import re
from statistics import median

SCENES = ("aligned", "late", "miss", "outside", "earlier", "obscured", "blank_off", "at_start")
ARMS = ("grid", "complete", "local", "no_index", "adaptive")
COUNTS = ("calls", "images", "text_bytes", "base64_bytes")
TIMES = ("setup_ms", "steps_ms", "tool_ms")


def require(value):
    if not value:
        raise ValueError("inconsistent or incomplete phase-4 trial")


def validate(scene, arm, data):
    all_pts = set(range(5250, 6750, 125) if scene == "outside" else range(5000, 7000, 125))
    seen, proof, unreadable = map(set, (data["read_pts"], data["proof"], data["unreadable"]))
    missing = set()
    for start, end in data["unseen_runs"]:
        require(start in all_pts and end in all_pts and start <= end)
        run = set(range(start, end+1, 125))
        require(not run & missing)
        missing.update(run)
    require(seen <= all_pts and proof <= seen and unreadable <= seen and missing == all_pts - seen)
    require(len(seen) == len(data["read_pts"]) == data["cost"]["images"])
    require(bool(proof) == data["reviewed"] and len(proof) == len(data["proof"]))
    require(arm == data["policy"] and (arm != "complete" or seen == all_pts))
    status = data["status"]
    witness = data["witness"]
    require(status in {"absent_on_frame_set", "first", "present", "unknown"})
    if status == "absent_on_frame_set":
        require(not unreadable and proof == all_pts and witness is None)
    if status == "first":
        require(witness in proof and not proof & unreadable and proof == {t for t in all_pts if t <= witness})
    if status == "present":
        require(witness in proof and witness not in unreadable)
    if status == "unknown":
        require(unreadable or missing)
    if witness is not None:
        require(witness in proof)
    rows = data["trace"]
    reads = [step["args"]["pts"] for step in rows if step.get("tool") == "delivery_request"]
    require(Counter(t for batch in reads for t in batch) == Counter(seen))
    require(data["tools"].get("claim_verify", 0) == len(reads))
    require(sum(data["tools"].values()) == data["cost"]["calls"])
    for name in COUNTS + TIMES:
        n = data["cost"][name]
        require(isfinite(n) and n >= 0 and (name in TIMES or type(n) is int))
    require(data["cost"]["steps_ms"] + 0.02 >= data["cost"]["tool_ms"])
    for key in ("proof_signature", "visual_signature", "registry"):
        require(re.fullmatch("[0-9a-f]{64}", data[key]))


def check(rows):
    header = next(rows)
    require(header["audit"] == "88d7bfed8f00f789d9249eb2f57b89075ee62c41")
    require(header["plugin"] == "e96d93da65894ae874970df38c42c74f0abcd8a1")
    require(set(header["sources"]) == set(SCENES))
    require(all(re.fullmatch("[0-9a-f]{64}", x) for x in header["sources"].values()))
    trials, summaries = {}, {}
    for row in rows:
        if "summary" in row:
            key = row["summary"]
            require(key not in summaries)
            summaries[key] = row
            continue
        key = (row["arm"], row["scene"], row["repeat"])
        require(key not in trials and type(row["repeat"]) is int)
        validate(row["scene"], row["arm"], row["result"])
        trials[key] = row["result"]
    require(set(summaries) == set(ARMS))
    n = summaries["complete"]["repeats"]
    require(type(n) is int and n > 0 and set(trials) == set(product(ARMS, SCENES, range(n))))
    require(len({t["registry"] for t in trials.values()}) == 1)
    report = {}
    for arm, summary in summaries.items():
        require(summary["repeats"] == n)
        equal = citations = visibility = unresolved = 0
        for scene in SCENES:
            ref, actual = trials["complete", scene, 0], trials[arm, scene, 0]
            for r in range(1, n):
                row = trials[arm, scene, r]
                require(all(row[k] == v for k, v in actual.items() if k != "cost"))
            same = actual["status"] == ref["status"] and actual["reason"] == ref["reason"]
            same = same and (ref["status"] != "first" or actual["witness"] == ref["witness"])
            equal += same
            unresolved += actual["status"] == "unknown"
            if actual["proof"] == ref["proof"]:
                require(actual["proof_signature"] == ref["proof_signature"])
                citations += same
            if actual["read_pts"] == ref["read_pts"]:
                require(actual["visual_signature"] == ref["visual_signature"])
                visibility += 1
        require((equal, citations, visibility) == (summary["same_conclusion"],
                summary["same_answer_and_proof"], summary["same_visual_set"]))
        medians = {}
        for name in COUNTS + TIMES:
            totals = [round(sum(trials[arm, scene, r]["cost"][name] for scene in SCENES), 2) for r in range(n)]
            medians[name] = median(totals)
            require(totals == summary["totals"][name] and medians[name] == summary["medians"][name])
        report[arm] = dict(conclusions=equal, citations=citations, visual_sets=visibility,
                           unknown=unresolved, medians=medians)
    return dict(verified_trials=len(trials), repeats=n, tasks=len(SCENES), policies=report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("local_jsonl", type=Path)
    with parser.parse_args().local_jsonl.open(encoding="utf8") as file:
        print(json.dumps(check(map(json.loads, file)), indent=2))
