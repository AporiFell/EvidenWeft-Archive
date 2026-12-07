#!/usr/bin/env python3
"""Replay archived tool arguments through the frozen product's offline MCP transport."""
import argparse
import base64
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import signal
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

BM01 = Path(__file__).resolve().parents[3]
TRACE_FILES = ("so01_5_receipts_sanitized.json", "round1_20_receipts_sanitized.json")
TRACE_TASKS = {"T02", "T07a", "T08", "T09", "T11", "T12"}
M09_SHA = "9468eefac873f6c065b57c3f61f3d62ee89e35581881eedafb00c15092d72789"
FRAME_LINE = re.compile(r"pts=(-?\d+)[^\n]*?evidence_id=(ev-[a-f0-9]+)")
REFERENCE = re.compile(r"^(?:ev-[a-f0-9]+|(?:derived|vo)-[a-f0-9-]+|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})$")
REF_KEYS = {"evidence_id", "evidence_ids", "parent_evidence_id", "result_ref", "trigger_result_ref",
            "revision_id", "observation_id", "derived_id", "supersedes_revision", "track_ref"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def decoded(text):
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {}
    return value if isinstance(value, dict) else {}


class MCP:
    def __init__(self, proc):
        self.proc = proc
        self.id = 0
        self.lines = Queue()
        Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def rpc(self, method, params):
        self.id += 1
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.id, "method": method, "params": params}) + "\n")
        self.proc.stdin.flush()
        try:
            line = self.lines.get(timeout=900)
        except Empty as error:
            raise RuntimeError(f"MCP timeout for {method}") from error
        if line is None:
            raise RuntimeError(f"MCP transport exited during {method}")
        result = json.loads(line)
        if result["id"] != self.id or "error" in result:
            raise RuntimeError("Unexpected JSON-RPC response")
        return result["result"]

    def call(self, name, args):
        t0 = perf_counter()
        result = self.rpc("tools/call", {"name": name, "arguments": args})
        wall = perf_counter() - t0
        text = "\n".join(r["text"] for r in result["content"] if r["type"] == "text")
        images = [sha(base64.b64decode(r["data"], validate=True)) for r in result["content"] if r["type"] == "image"]
        return bool(result.get("isError")), text, images, wall


@contextmanager
def product(entry, python, root, media, config=None):
    config_path = root / "config.json"
    dump(config_path, {"cacheDir": str(root / "cache"), "pythonPath": str(python),
                       "ic01": True, "fullSourceIndex": True, "demandScope": "scope",
                       "sampleFps": 5, "frameLimit": 0, "purposeGate": True,
                       "experimentCondition": "C", **(config or {})})
    with (root / "stderr.log").open("w", encoding="utf-8") as err:
        with subprocess.Popen(["node", str(entry), str(config_path), *map(str, media)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=err, text=True, encoding="utf-8",
                              start_new_session=os.name == "posix") as proc:
            try:
                client = MCP(proc)
                initial = client.rpc("initialize", {"protocolVersion": "2025-11-25"})
                names = {t["name"] for t in client.rpc("tools/list", {})["tools"]}
                if initial["capabilities"]["tools"]["listChanged"] or "observation_query" not in names:
                    raise RuntimeError("Expected full static IC-01 tools")
                yield client, names
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name == "posix":
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    else:
                        proc.kill()
                    proc.wait()


def remap(value, ids, created, missing, key=None):
    if isinstance(value, list):
        return [remap(v, ids, created, missing, key) for v in value]
    if isinstance(value, dict):
        return {k: remap(v, ids, created, missing, k) for k, v in value.items()}
    if isinstance(value, str):
        if key in REF_KEYS and REFERENCE.fullmatch(value) and value not in ids and value not in created:
            missing.add(value)
        # Receipts also carry token references inside preserved historical claim strings.
        for old, new in ids.items():
            if old != new and old in value:
                value = value.replace(old, new)
    return value


def map_receipt(old_text, new_text, ids, created):
    def remember(old, new):
        if isinstance(new, str) and REFERENCE.fullmatch(new):
            created.add(new)
            if isinstance(old, str) and REFERENCE.fullmatch(old):
                ids.setdefault(old, new)

    def same_fields(old, new):
        for key in REF_KEYS - {"evidence_ids"}:
            remember(old.get(key), new.get(key))

    old_frames, new_frames = dict(FRAME_LINE.findall(old_text)), dict(FRAME_LINE.findall(new_text))
    for pts, new in new_frames.items():
        remember(old_frames.get(pts), new)
    old, new = decoded(old_text), decoded(new_text)
    same_fields(old, new)
    for a, b in zip(old.get("tiles", []), new.get("tiles", [])):
        if (ids.get(a.get("parent_evidence_id"), a.get("parent_evidence_id")) == b.get("parent_evidence_id")
                and a.get("native_xywh") == b.get("native_xywh")):
            same_fields(a, b)


def cache_stats(root):
    paths = [p for p in (root / "cache").rglob("*") if p.is_file()]
    analysis_pngs = [p for p in paths if p.suffix == ".png" and p.parent.name == "analysis"]
    return {"files": len(paths), "bytes": sum(p.stat().st_size for p in paths),
            "request_analysis_pngs": len(analysis_pngs),
            "request_analysis_png_bytes": sum(p.stat().st_size for p in analysis_pngs)}


def media_for(argument, external):
    if argument == "<EXTERNAL_CC_BY_SA_4:M09_real_bottle_flip/v04.webm>":
        return external, M09_SHA
    name = argument.rsplit("/", 1)[-1]
    matches = [item for item in load(BM01 / "MANIFEST.json")["files"] if item["path"] == f"corpus/media/{name}"]
    if len(matches) != 1:
        raise ValueError("Receipt media absent from pinned archive manifest")
    return BM01 / matches[0]["path"], matches[0]["sha256"]


def demand_delta(root, visited):
    coverage = []
    for path in sorted((root / "cache").rglob("complete.json")):
        if path.parent.parent.name == "requests" and path not in visited:
            visited.add(path)
            for key, item in load(path).items():
                cov = item["coverage"]
                coverage.append({"type": key, "capabilities": cov.get("capabilities"),
                                 "requested_pts": cov.get("requested_pts"), "support": len(cov["support_pts"]),
                                 "output": len(cov["output_pts"]), "scope": cov.get("ranking_scope"),
                                 "stages": item.get("stage_counts")})
    return coverage


def replay(run, root, entry, python, external):
    calls, results = run["calls"], run["tool_results"]
    if len(calls) != len(results) or [c["idx"] for c in calls] != list(range(len(calls))):
        raise ValueError("Unaligned public call/result lists")
    if any(a["event_index"] >= b["event_index"] for a, b in zip(results, results[1:])):
        raise ValueError("Unexpected public result ordering")
    if calls[0]["name"] != "video_open":
        raise ValueError("Trace must begin with video_open")
    media, expected = media_for(json.loads(calls[0]["arguments_sanitized"])["path"], external)
    if media is None:
        return {"status": "skipped_missing_external_m09", "calls_in_archive": len(calls)}
    if sha(media.read_bytes()) != expected:
        raise ValueError("Source SHA-256 does not match manifest")
    image_groups = {}
    for image in run["images_meta"]:
        image_groups.setdefault(image["event_index"], []).append(image["attachment_id"].removeprefix("sha256:"))
    ids, created, steps, visited = {}, set(), [], set()
    with product(entry, python, root, [media.parent]) as (mcp, names):
        for call, recorded in zip(calls, results):
            name = call["name"]
            missing = set()
            args = remap(json.loads(call["arguments_sanitized"]), ids, created, missing)
            if name == "video_open":
                args["path"] = str(media)
            row = {"idx": call["idx"], "tool": name, "historical_error": recorded["error"],
                   "historical_images": recorded["images"]}
            if missing or name not in names:
                row.update(status="skipped_unresolved_reference" if missing else "skipped_missing_tool",
                           unresolved_reference_count=len(missing))
            else:
                error, text, images, wall = mcp.call(name, args)
                if not error:
                    map_receipt(recorded["text"], text, ids, created)
                historic_shas = image_groups.get(recorded["event_index"], [])
                row.update(status="error" if error else "ok", wall_s=round(wall, 5),
                           images=len(images), png_sha256=images,
                           historical_sha256_matches_by_position=sum(a == b for a, b in zip(images, historic_shas)),
                           text_bytes=len(text.encode()), new_demand=demand_delta(root, visited))
                if name == "observation_query" and not error:
                    result = decoded(text)
                    row.update(mapped=result.get("query_understanding", {}).get("mapped_dimensions"),
                               mapped_relations=result.get("query_understanding", {}).get("mapped_relations"),
                               candidates=result.get("candidates", {}).get("total_matching"))
            steps.append(row)
            print(run["task_id"], row["idx"], name, row["status"], row.get("wall_s", ""), flush=True)
    return {"status": "replayed", "source_sha256": expected, "tools_available": len(names), "steps": steps,
            "summary": dict(Counter(r["status"] for r in steps)), "cache": cache_stats(root),
            "total_tool_wall_s": round(sum(r.get("wall_s", 0) for r in steps), 5)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--python", type=Path, required=True, help="Absolute path to the frozen virtualenv interpreter")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tasks", nargs="+", choices=sorted(TRACE_TASKS), default=sorted(TRACE_TASKS))
    parser.add_argument("--external-m09", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    report = {"transport": "MCP stdio / static", "paid_model_calls": 0, "traces": {}}
    for filename in TRACE_FILES:
        for run in load(BM01 / "observations" / filename)["runs"]:
            prefix = run["task_id"].split("_", 1)[0]
            if run["condition"] != "C" or prefix not in args.tasks or (filename == TRACE_FILES[1] and prefix != "T08"):
                continue
            with TemporaryDirectory(prefix=f"isi01-{prefix}-") as temp:
                report["traces"][run["task_id"]] = replay(run, Path(temp), args.entry, args.python.absolute(), args.external_m09)
            dump(args.out, report)


if __name__ == "__main__":
    main()
