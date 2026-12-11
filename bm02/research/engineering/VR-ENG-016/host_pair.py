"""Exercise real frozen native DSH SDK hosts and local serialized Messages/Files."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import gzip
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier, Event, Thread
from time import monotonic_ns, sleep

HERE = Path(__file__).resolve().parent
for prior in ("VR-ENG-005", "VR-ENG-001", "VR-ENG-015"):
    sys.path.insert(0, str(HERE.parent / prior))
import capture
from pair import live_tree_rss
from source_check import check_native_pixels

FIXTURE = "d31d5968bc6dbb08530962d7c7b200be42cab170196adc9a3abfa93cdaee0e8b"
CANDIDATE = "f6788dc7b18afb08fb068a86b5eb157c97d3c583"
BUDGET = 1_334_217_984
ONE = BUDGET + (96 << 20)
CGROUP = Path("/sys/fs/cgroup")
PTS = [8900, 18600, 38900, 48600]
QUERY = {"goal": "Locate measured conflicts and preserve unknowns.", "dimensions": ["D5"], "page_size": 24}
FLOW = (
    ("open", "video_open", {}),
    ("goal", "observation_goal", {"goal": "Inspect evidence for visible conflicts and comparable frames. Preserve unknowns."}),
    ("lookup_before", "observation_query", QUERY | {"lookup_only": True}),
    ("query", "observation_query", QUERY),
    ("latest", "observation_query", QUERY | {"order": "latest"}),
    ("originals", "delivery_request", {"pts": PTS, "reason": "Inspect earliest and latest nominated originals in each measured window."}),
    ("query_after_delivery", "observation_query", QUERY),
)


def load_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROUTE = load_module("vr014_route", HERE.parent / "VR-ENG-014/mcp.py")


def sha(data):
    return sha256(data).hexdigest()


def json_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


class Sink(capture.Sink):
    def __init__(self, media, barrier, dispatch, cancelled):
        calls = [{"name": name, "arguments": args, "event_index": i} for i, (_, name, args) in enumerate(FLOW)]
        super().__init__(calls, media)
        self.barrier = barrier
        self.dispatch = dispatch
        self.cancelled = cancelled
        self.messages = []
        self.call_clock = {}

    def respond(self, path, raw, headers):
        if path != "/v1/messages":
            return super().respond(path, raw, headers)
        now = monotonic_ns()
        index = len(self.bodies)
        self.messages.append({"at_ns": now, "bytes": len(raw), "sha256": sha(raw)})
        if self.cancelled.is_set():
            assert headers.get("x-api-key") == capture.TOKEN
            return "text/event-stream", capture.sse(
                {"type": "text", "text": "Offline cancellation control complete."}, index, "end_turn")
        if index:
            self.call_clock[FLOW[index - 1][0]]["next_request_at_ns"] = now
        if index == 3 and self.barrier:
            self.barrier.wait(timeout=35)
        if index == 3 and self.dispatch:
            assert self.dispatch.wait(timeout=35), "Cancelled predecessor did not release its host"
        reply = super().respond(path, raw, headers)
        if index < len(FLOW):
            self.call_clock[FLOW[index][0]] = {"dispatch_at_ns": monotonic_ns()}
        return reply


def reap_host(proc, timeout_s):
    """Read per-host Linux wait4 CPU and exit status, including waited descendants."""
    deadline = monotonic_ns() + timeout_s * 1_000_000_000
    while monotonic_ns() < deadline:
        pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
        if pid:
            proc.returncode = os.waitstatus_to_exitcode(status)
            return {"cpu_user_s": usage.ru_utime, "cpu_system_s": usage.ru_stime,
                    "cpu_total_s": usage.ru_utime + usage.ru_stime,
                    "wait_peak_rss_kib": usage.ru_maxrss}
        sleep(0.01)
    raise TimeoutError("SDK process did not exit after shutdown")


def run_sdk(proc, root, label, victim_marker, cancelled, on_rpc, snapshots, shared):
    queue = Queue()

    def collect():
        try:
            for line in proc.stdout:
                queue.put(json.loads(line))
        finally:
            queue.put(None)

    Thread(target=collect, daemon=True).start()

    def send(id_, method, params=None):
        wire = {"jsonrpc": "2.0", "id": id_, "method": method}
        if params is not None:
            wire["params"] = params
        proc.stdin.write(capture.wire(wire) + b"\n")
        proc.stdin.flush()
        on_rpc({"at_ns": monotonic_ns(), "direction": "client", "method": method, "id": id_})

    def next_record(test, timeout, cancel_active=False):
        end = monotonic_ns() + timeout * 1_000_000_000
        while monotonic_ns() < end:
            if cancel_active and victim_marker.exists():
                snapshots["while_active"] = proc_stat(root / "cache")
                snapshots["active_leases_before_shutdown"] = active_leases(shared)
                assert snapshots["active_leases_before_shutdown"] == 1
                cancelled.set()
                return None
            try:
                value = queue.get(timeout=0.04)
            except Empty:
                continue
            if value is None:
                raise RuntimeError("Frozen SDK closed its stdout")
            if "id" in value:
                on_rpc({"at_ns": monotonic_ns(), "direction": "host", "id": value["id"], "error": "error" in value})
            if value.get("method") == "session.event":
                params = value["params"]
                assert params["sessionId"] == label
                event = params["event"]
                on_rpc({"at_ns": monotonic_ns(), "direction": "host", "event": event["type"]})
            if test(value):
                return value
        raise TimeoutError("Frozen SDK did not complete expected protocol step")

    send(1, "initialize", {"cwd": str(root), "provider": "deepseek-official", "model": "deepseek-flash",
                            "reasoningEffort": "max", "maxTokens": 32768})
    initial = next_record(lambda item: item.get("id") == 1, 30)
    assert initial["result"]["serverInfo"]["name"] == "deepseek-harness-sdk-runtime"
    send(2, "session/prompt", {"sessionId": label, "contentBlocks": [{"type": "text",
          "text": "Offline DSH engineering replay of the published two-window visual tool sequence."}]})
    prompt = next_record(lambda item: item.get("id") == 2, 30)
    assert "result" in prompt, prompt
    final_predicate = lambda item: (item.get("method") == "session.event"
                                    and item["params"]["event"]["type"] == "turn/end")
    final = next_record(final_predicate, 115, cancel_active=bool(victim_marker))
    if victim_marker:
        assert final is None and cancelled.is_set()
    send(3, "shutdown")
    shutdown = next_record(lambda item: item.get("id") == 3, 30)
    assert "result" in shutdown, shutdown
    usage = reap_host(proc, 25)
    assert proc.returncode == 0
    reason = final["params"]["event"]["data"]["reason"]["kind"] if final else "SDK shutdown during D5"
    return reason, usage


def active_leases(shared):
    count = 0
    for lease in shared.rglob("lease-*"):
        try:
            with lease.open("rb") as stream:
                try:
                    flock(stream, LOCK_EX | LOCK_NB)
                except BlockingIOError:
                    count += 1
        except FileNotFoundError:
            continue
    return count


def proc_stat(cache):
    return ROUTE.receipt_cache(cache)


def evidence(sink, root, media, clock, clock_base, replay):
    ref_by_id = {}
    tools = []
    for (label, name, _), row in zip(FLOW, sink.results, strict=True):
        result = row["serialized_tool_result"]
        assert row["name"] == name and not result.get("is_error"), (label, result)
        texts = [block["text"] for block in result["content"] if block["type"] == "text"]
        spans = [(int(pts), ev) for text in texts for pts, ev in replay.FRAME_LINE.findall(text)]
        for pts, ref in spans:
            ref_by_id[ref] = pts
        images = [block["source"] for block in result["content"] if block["type"] == "image"]
        hashes = [sink.image_uploads[image["file_id"]] for image in images if image["type"] == "file"]
        assert len(hashes) == len(images)
        values = [replay.decoded(text) for text in texts]
        values = [value for value in values if value]
        entry = {"label": label, "name": name, "pts": [p for p, _ in spans],
                 "file_hashes": hashes, "error": False, **sink.call_clock[label]}
        if name == "observation_query":
            assert len(values) == 1, (name, [t[:100] for t in texts])
            entry["semantics"] = ROUTE.helper.normalize(values[0], root, media, ref_by_id)
        tools.append(entry)
    assert tools[5]["pts"] == PTS and len(tools[5]["file_hashes"]) == 4
    root_cache = root / "cache"
    source_pixels = {row["ordinal"]: row for row in check_native_pixels(root_cache, media)}
    assert all(row["equal"] for row in source_pixels.values())
    journals = list((root_cache / "sessions").glob("*.jsonl"))
    delivered, = [row for journal in journals for row in json_lines(journal)
                  if row.get("event") == "delivery_request" and row.get("frames")]
    originals = []
    for item, http_hash in zip(delivered["frames"], tools[5]["file_hashes"], strict=True):
        ordinal = item["source_frame"]
        native, = root_cache.glob(f"**/native/frame_{ordinal}.png")
        assert clock[ordinal] == item["pts"] and item["time_base"] == clock_base
        assert sha(native.read_bytes()) == item["png_sha256"]
        assert http_hash == item["attachment_sha256"]
        originals.append({key: item[key] for key in ("pts", "time_base", "source_frame", "png_sha256", "attachment_sha256")}
                         | {"independent_rgb_sha256": source_pixels[ordinal]["source_rgb"]})
    catalog_file, = root_cache.glob("**/requests/*/catalog.json")
    full = ROUTE.helper.normalize(replay.load(catalog_file), root, media, ref_by_id)
    digest = sha(json.dumps(full, ensure_ascii=False, sort_keys=True).encode())
    return {"tools": tools, "originals": originals, "catalogue_pts": [v["pts"] for v in full["frames"]],
            "catalogue_digest": digest, "cache": proc_stat(root_cache)}


def run_host(work, root, control, shared, media, clock, base, replay, label, mode,
             barrier, recovery, roots, all_logs):
    root.mkdir(mode=0o700)
    patch = capture.profile(work, root, "native")
    rows = json.loads(patch.read_text())
    plugin, = [entry for row in rows for entry in row.get("insert", []) if entry["id"] == "bm02-visureach"]
    plugin["config"]["evidenweftPath"] = str(work / "ew")
    patch.write_bytes(capture.wire(rows))
    cancelled = Event()
    victim = mode == "cancel" and label == "A"
    dispatch = recovery if mode == "cancel" and not victim else None
    sink = Sink(media, barrier, dispatch, cancelled)
    server = capture.start_sink(sink)
    origin = f"http://127.0.0.1:{server.server_address[1]}"
    env = capture.child_env(root, origin) | {
        "EVIDENWEFT_D5_WINDOW_WORKERS": "2", "EVIDENWEFT_D5_ADMISSION_DIR": str(shared),
        "PYTHONPATH": str(HERE / "probe"), "VR016_CONTROL": str(control), "VR016_SESSION": label,
    }
    if mode != "real":
        env["VR016_INJECT"] = str(ONE)
    if mode == "one":
        env["VR016_FIRST"] = "A"
    marker = None
    if victim:
        env["VR016_CANCEL_VICTIM"] = "1"
        marker = control / f"{label}.active"
    cli = work / "host/node_modules/@deepseek-ai/dsh/lib/bin.js"
    rpc = all_logs[label] = []
    snapshots = {}
    try:
        with (root / "stderr.log").open("wb") as stderr:
            host_start = monotonic_ns()
            proc = subprocess.Popen(["node", "--import", str(capture.GUARD), str(cli),
                                     "--profile", "sdk", "--patch", str(patch)],
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                                    cwd=root, env=env)
            roots[label] = proc.pid
            try:
                end_reason, usage = run_sdk(proc, root, f"vr016-{label}", marker, cancelled, rpc.append, snapshots, shared)
                host_end = monotonic_ns()
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
        assert not sink.errors, sink.errors
        guard = (root / "guard.log").read_text().splitlines()
        assert guard == ["VR005_OUTBOUND_FETCH_BLOCKED", "VR005_OUTBOUND_SOCKET_BLOCKED"]
        bridge = json_lines(control / f"{label}-bridge.jsonl")
        response = {
            "session": f"vr016-{label}", "host_pid": proc.pid, "exit": proc.returncode,
            "host_start_ns": host_start, "host_end_ns": host_end, "host_wall_s": (host_end - host_start) / 1e9,
            "end_reason": end_reason, "host_wait_usage": usage,
            "messages": sink.messages, "file_uploads": sink.files,
            "guard": guard, "bridge": bridge, "sdk_events": rpc,
            "cache_bytes": sum(p.stat().st_size for p in (root / "cache").rglob("*") if p.is_file()),
            "host_data_bytes": sum(p.stat().st_size for p in (root / "data").rglob("*") if p.is_file()),
        }
        if victim:
            pid, = {r["pid"] for r in bridge}
            response["cancelled_state"] = proc_stat(root / "cache")
            response["while_active"] = snapshots["while_active"]
            response["active_leases_before_shutdown"] = snapshots["active_leases_before_shutdown"]
            response["active_leases_after_shutdown"] = active_leases(shared)
            response["cancelled_child_alive"] = Path(f"/proc/{pid}").exists()
            recovery.set()
        else:
            assert len(sink.bodies) == len(FLOW) + 1 and end_reason == "completed"
            response.update(evidence(sink, root, media, clock, base, replay))
        return response
    except Exception:
        # Raw diagnostics are retained privately in the experiment work directory.
        (work / "results").mkdir(exist_ok=True)
        if (root / "stderr.log").exists():
            (work / "results" / f"{mode}-{label}-stderr.private").write_bytes((root / "stderr.log").read_bytes())
        raise
    finally:
        server.shutdown()
        server.server_close()


def run(args):
    work = args.work
    media = work / "input/two-window.mp4"
    assert sha(media.read_bytes()) == FIXTURE
    revision = subprocess.check_output(["git", "-C", str(work / "ew"), "rev-parse", "HEAD"], text=True).strip()
    assert revision == CANDIDATE
    sys.path.insert(0, str(work / "ew"))
    from evidenweft_runtime.window_budget import cgroup_memory_headroom
    actual = cgroup_memory_headroom()
    assert actual is not None and actual >= 2 * BUDGET + (1 << 30), "Actual headroom below experiment safety floor"
    clock_doc = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "frame=pts:stream=time_base", "-of", "json", str(media)]))
    clock = [int(row["pts"]) for row in clock_doc["frames"]]
    base = clock_doc["streams"][0]["time_base"]
    replay = load_module("frozen_replay", work / "inputs/bm01/research/isi-01/tools/replay.py")
    args.out.mkdir(parents=True, exist_ok=False)
    roots, logs = {}, {}
    samples = []
    barrier = None if args.mode == "cancel" else Barrier(2)
    recovery = Event()
    with TemporaryDirectory(prefix="vr016-") as directory, ThreadPoolExecutor(max_workers=2) as executor:
        control = Path(directory)
        shared = control / "admission"
        shared.mkdir(mode=0o700)
        jobs = {label: executor.submit(run_host, work, control / label, control, shared, media, clock, base,
                                      replay, label, args.mode, barrier, recovery, roots, logs) for label in "AB"}
        while any(not job.done() for job in jobs.values()):
            at = monotonic_ns()
            active = dict(roots)
            measured = live_tree_rss(active)
            cpu_usec = int((CGROUP / "cpu.stat").read_text().split("usage_usec ", 1)[1].split()[0])
            samples.append({"at_ns": at, "rss_bytes": measured, "combined_rss_bytes": sum(measured.values()),
                            "cgroup_current_bytes": int((CGROUP / "memory.current").read_text()),
                            "cgroup_cpu_usage_usec": cpu_usec})
            sleep(0.05)
        failure = None
        for label, job in jobs.items():
            try:
                receipt = job.result()
                (args.out / f"{label}.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
            except Exception as error:
                failure = error
                (args.out / f"{label}-timeline.json").write_text(json.dumps(logs.get(label, []), indent=2) + "\n")
        (args.out / "samples.json.gz").write_bytes(gzip.compress(json.dumps(samples, separators=(",", ":")).encode(), mtime=0))
        metadata = {"mode": args.mode, "actual_entry_headroom_bytes": actual, "evidenweft": revision,
                    "fixture_sha256": FIXTURE, "clock_frames": len(clock), "clock_time_base": base,
                    "domain_files": [{"type": "lease" if p.name.startswith("lease-") else "arbitration",
                                      "metadata_bytes": p.stat().st_size} for p in shared.rglob("*") if p.is_file()],
                    "limits": {n: (CGROUP / n).read_text().strip() for n in ("memory.max", "memory.high", "cpu.max")}}
        (args.out / "run.json").write_text(json.dumps(metadata, indent=2) + "\n")
        if failure:
            raise failure


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--out", type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--mode", choices=("real", "one", "cancel"), required=True)
    run(parser.parse_args())
