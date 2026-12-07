"""Measure the unchanged full-product MCP transport and archive reusable receipts."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "isi-01" / "tools"))
import replay as prior

TICKS = os.sysconf("SC_CLK_TCK")
REF = re.compile(r"vo-[0-9a-f]{64}|\b(?:derived-|task-)?[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b")
SENSITIVE_ECHOES = {"observation_goal", "observation_record", "observation_review", "observation_dispute"}
AREAS = {"analysis", "rasters", "nominations", "features", "native", "results", "windows"}


def cpu_rss(root):
    rows = {}
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            try:
                stat = (entry / "stat").read_text().rsplit(")", 1)[-1].split()
                # own + waited children. Live child rows are still separate.
                rows[int(entry.name)] = (int(stat[1]), sum(map(int, stat[11:15])), int(stat[21]))
            except (OSError, ValueError, IndexError):
                continue
    tree = {root}
    while True:
        extended = tree | {pid for pid, (parent, _, _) in rows.items() if parent in tree}
        if extended == tree:
            break
        tree = extended
    values = [rows[pid] for pid in tree if pid in rows]
    return sum(v[1] for v in values) / TICKS, sum(max(0, v[2]) for v in values) * os.sysconf("SC_PAGE_SIZE")


def cache(root):
    by_area = {}
    for p in (root / "cache").rglob("*"):
        if not p.is_file():
            continue
        area = next((part for part in reversed(p.relative_to(root).parts[:-1]) if part in AREAS), "other")
        size = p.stat().st_size
        bucket = by_area.setdefault(area, {"bytes": 0, "files": 0})
        bucket["files"] += 1
        bucket["bytes"] += size
    return by_area


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def normalized(value, root, media, handles, *, engineering=False):
    """Canonicalize transient handles and paths without changing array order."""
    if isinstance(value, list):
        return [normalized(v, root, media, handles, engineering=engineering) for v in value]
    if isinstance(value, dict):
        ignored = {"computation_cache_hit", "demand_cache_hit", "runtime_key", "data_version", "session_scope",
                   "computation", "stage_counts"} if engineering else set()
        return {k: normalized(v, root, media, handles, engineering=engineering)
                for k, v in value.items() if k not in ignored}
    if isinstance(value, str):
        for path, replacement in ((media, "<media>"), (root, "<run>")):
            value = value.replace(str(path), replacement)
        value = re.sub(r"(-(source|ic01)-)[0-9a-f]{64}(?=/)", r"\1<runtime>", value)
        value = re.sub(r"(/requests/)[0-9a-f]{64}(?=/)", r"\1<request>", value)
        return REF.sub(lambda m: handles.setdefault(m[0], f"<ref:{len(handles)}>"), value)
    return value


def run_call(mcp, name, args):
    pid = mcp.proc.pid
    begin, peak = cpu_rss(pid)
    stop = Event()
    samples = [peak]

    def monitor():
        while not stop.wait(0.05):
            samples.append(cpu_rss(pid)[1])

    thread = Thread(target=monitor, daemon=True)
    thread.start()
    try:
        error, text, images, wall = mcp.call(name, args)
    finally:
        stop.set()
        thread.join()
    end, last = cpu_rss(pid)
    return error, text, images, {"wall_s": round(wall, 5), "cpu_s": round(end - begin, 4),
                                 "peak_tree_rss_bytes": max(last, *samples), "rss_samples": len(samples) + 1}


def recorded_usage():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def save_payload(folder, name, data):
    with (folder / name).open("wb") as file:
        file.write(gzip.compress(json.dumps(data, ensure_ascii=False).encode(), compresslevel=5, mtime=0))


def run_trace(run, root, entry, python, external, dest, limit=None, config=None):
    rows, full, visited, handles, ids, created = [], [], set(), {}, {}, set()
    first = run["calls"][0]
    media, expected = prior.media_for(json.loads(first["arguments_sanitized"])["path"], external)
    if media is None:
        return {"status": "skipped_missing_external_m09", "archived_calls": len(run["calls"])}
    assert prior.sha(media.read_bytes()) == expected
    assert len(run["calls"]) == len(run["tool_results"])
    assert [c["idx"] for c in run["calls"]] == list(range(len(run["calls"])))
    assert all(a["event_index"] < b["event_index"] for a, b in zip(run["tool_results"], run["tool_results"][1:]))
    start_cpu = recorded_usage()
    feature_paths = set()
    with prior.product(entry, python, root, [media.parent], config) as (mcp, names):
        for call, historic in list(zip(run["calls"], run["tool_results"]))[:limit]:
            name = call["name"]
            missing = set()
            args = prior.remap(json.loads(call["arguments_sanitized"]), ids, created, missing)
            if name == "video_open":
                args["path"] = str(media)
            row = {"idx": call["idx"], "tool": name, "historical_error": historic["error"]}
            if missing or name not in names:
                row.update(status="skipped_unresolved_reference" if missing else "skipped_missing_tool",
                           unresolved_reference_count=len(missing))
            else:
                error, text, images, timing = run_call(mcp, name, args)
                if not error:
                    prior.map_receipt(historic["text"], text, ids, created)
                decoded = prior.decoded(text)
                visible = decoded or text
                scrubbed = normalized(visible, root, media, handles)
                engineering = normalized(visible, root, media, dict(handles), engineering=True)
                stored = {}
                for ref in (decoded.get("result_ref"), decoded.get("track_ref")):
                    if isinstance(ref, str):
                        matches = list((root / "cache").rglob(ref + ".json"))
                        if len(matches) == 1:
                            raw = matches[0].read_bytes()
                            assert ref == "vo-" + prior.sha(raw)
                            stored[handles.get(ref, "<stored>")] = normalized(json.loads(raw), root, media, handles)
                row.update(status="error" if error else "ok", **timing, png_sha256=images,
                           visible_sha256=digest(scrubbed), engineering_sha256=digest(engineering),
                           text_bytes=len(text.encode()), new_demand=prior.demand_delta(root, visited), cache=cache(root))
                for path in (root / "cache").rglob("window-features.json"):
                    if path not in feature_paths:
                        feature_paths.add(path)
                        row.setdefault("window_features", []).extend(prior.load(path))
                full.append({"idx": call["idx"], "tool": name,
                             "visible": scrubbed if name not in SENSITIVE_ECHOES else {"excluded_echo_sha256": digest(scrubbed)},
                             "stored": stored if name not in SENSITIVE_ECHOES else {"excluded_echo_sha256": digest(stored)}})
            rows.append(row)
            print(run["task_id"], row["idx"], name, row["status"], row.get("wall_s"), flush=True)
    save_payload(dest, run["task_id"] + ".responses.json.gz", full)
    return {"status": "replayed", "source_sha256": expected, "steps": rows,
            "wall_s_sum": round(sum(x.get("wall_s", 0) for x in rows), 5),
            "tree_cpu_total_s": round(recorded_usage() - start_cpu, 4),
            "sampled_peak_tree_rss_bytes": max((x.get("peak_tree_rss_bytes", 0) for x in rows), default=0),
            "final_cache": cache(root)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--entry", required=True, type=lambda p: Path(p).resolve())
    p.add_argument("--python", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--tasks", nargs="+", choices=sorted(prior.TRACE_TASKS), default=sorted(prior.TRACE_TASKS))
    p.add_argument("--external-m09", type=lambda p: Path(p).resolve())
    p.add_argument("--limit", type=int)
    p.add_argument("--feature-storage", choices=["off", "json", "zlib"], default="off")
    p.add_argument("--lazy-trigger-rasters", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    config = {}
    if a.feature_storage != "off":
        config["isi02FeatureStorage"] = a.feature_storage
    if a.lazy_trigger_rasters:
        config["isi02LazyTriggerRasters"] = True
    report = {"tool_host": "complete IC-01 C / static MCP", "paid_model_calls": 0,
              "cpu": "Linux /proc own + waited descendants, session wait4", "rss_period_ms": 50, "config": config, "traces": {}}
    for file in prior.TRACE_FILES:
        for run in prior.load(prior.BM01 / "observations" / file)["runs"]:
            task = run["task_id"].split("_", 1)[0]
            if run["condition"] != "C" or task not in a.tasks or (file == prior.TRACE_FILES[1] and task != "T08"):
                continue
            with TemporaryDirectory(prefix="isi02-") as tmp:
                report["traces"][run["task_id"]] = run_trace(
                    run, Path(tmp), a.entry, a.python.absolute(), a.external_m09, a.out, a.limit, config)
            prior.dump(a.out / "telemetry.json", report)


if __name__ == "__main__":
    main()
