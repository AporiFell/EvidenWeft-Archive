"""Compare complete-replay observations while retaining all evidence order and numbers."""
import argparse
import gzip
import json
from pathlib import Path
import re

from telemetry import digest, prior

EV = re.compile(r"ev-[a-f0-9]{12}")
INSTANT = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+Z")
REQUEST = re.compile(r"(/requests/)[0-9a-f]{64}(?=/)")


def canonical(value, ids, key=None):
    if isinstance(value, str):
        value = REQUEST.sub(r"\1<request>", value)
        if key in {"at", "created_at", "updated_at"}:
            value = INSTANT.sub("<execution-timestamp>", value)
        if key == "data_version" and re.fullmatch(r"[a-f0-9]{64}-[a-f0-9]{64}", value):
            value = value[:64] + "-<runtime>"
        return EV.sub(lambda m: ids.setdefault(m[0], f"<ev:{len(ids)}>"), value)
    if isinstance(value, list):
        return [canonical(item, ids) for item in value]
    if isinstance(value, dict):
        return {k: canonical(item, ids, k) for k, item in value.items() if k != "excluded_echo_sha256"}
    return value


def load_responses(folder, task):
    file = folder / f"{task}.responses.json.gz"
    return json.loads(gzip.decompress(file.read_bytes()))


def compare(baseline, engineering, prefix=None):
    a, b = [prior.load(folder / "telemetry.json")["traces"] for folder in (baseline, engineering)]
    results = {}
    for task, left in a.items():
        if task not in b:
            continue
        right = b[task]
        if left["status"] != "replayed" or right["status"] != "replayed":
            results[task] = {"status": left["status"], "other_status": right["status"]}
            continue
        step_key = lambda step: (step["idx"], step["tool"], step["status"], step.get("png_sha256"))
        left_steps, right_steps = left["steps"][:prefix], right["steps"][:prefix]
        assert [step_key(x) for x in left_steps] == [step_key(y) for y in right_steps], task
        first, second = [load_responses(folder, task)[:prefix] for folder in (baseline, engineering)]
        assert len(first) == len(second)
        ids_a, ids_b, rows = {}, {}, []
        for u, v in zip(first, second):
            assert (u["idx"], u["tool"]) == (v["idx"], v["tool"])
            excluded_echo = "excluded_echo_sha256" in u["visible"]
            norm_a, norm_b = canonical(u, ids_a), canonical(v, ids_b)
            rows.append({"idx": u["idx"], "tool": u["tool"], "echo_content_excluded": excluded_echo,
                         "visible_equal": norm_a["visible"] == norm_b["visible"] if not excluded_echo else None,
                         "stored_equal": norm_a["stored"] == norm_b["stored"] if not excluded_echo else None,
                         "baseline_normalized_sha256": digest(norm_a) if not excluded_echo else None,
                         "engineering_normalized_sha256": digest(norm_b) if not excluded_echo else None})
        results[task] = {"tool_status_and_order_equal": True, "attachment_sha256_and_order_equal": True,
                         "rows": rows, "compared_tool_wall_s": [round(sum(x.get("wall_s", 0) for x in data), 5)
                                                                 for data in (left_steps, right_steps)]}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--engineering", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prefix", type=int, help="Compare this many consecutive starting steps")
    args = parser.parse_args()
    prior.dump(args.out, compare(args.baseline, args.engineering, args.prefix))


if __name__ == "__main__":
    main()
