"""Replay published VisuReach calls through the frozen DSH SDK into loopback HTTP."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from email.parser import BytesParser
from email.policy import default
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
from queue import Queue
import resource
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

import references

TRACES = (
    "T01_static_readout__C__R1",
    "T02_corner_indicator__C__R3",
    "T12_m01_open_observation__C__R3",
)
M01 = "35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1"
TOKEN = "vr005-public-loopback-placeholder"
GUARD = Path(__file__).with_name("loopback-only.mjs")


def wire(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()


def sha(content):
    return hashlib.sha256(content).hexdigest()


def sse(content, index, stop):
    events = [
        {"type": "message_start", "message": {"id": f"local-{index}", "model": "deepseek-flash",
                                               "usage": {"input_tokens": 0, "output_tokens": 0}}},
        {"type": "content_block_start", "index": 0, "content_block": content},
        {"type": "content_block_stop", "index": 0},
        {"type": "message_delta", "delta": {"stop_reason": stop}, "usage": {"output_tokens": 0}},
        {"type": "message_stop"},
    ]
    return b"".join(f"event: {e['type']}\ndata: ".encode() + wire(e) + b"\n\n" for e in events)


def read_upload(raw, content_type):
    msg = BytesParser(policy=default).parsebytes(
        b"Content-Type: " + content_type.encode() + b"\r\nMIME-Version: 1.0\r\n\r\n" + raw
    )
    item, = [part for part in msg.iter_parts() if part.get_param("name", header="content-disposition") == "file"]
    return item.get_filename(), item.get_content_type(), item.get_payload(decode=True)


class Sink:
    def __init__(self, calls, media):
        self.calls, self.media = calls, media
        self.bodies, self.files, self.results, self.errors = [], [], [], []
        self.image_uploads = {}

    def respond(self, path, raw, headers):
        assert headers.get("x-api-key") == TOKEN
        assert "authorization" not in headers and "x-dsh-auth-token" not in headers
        if path == "/v1/files":
            name, mimetype, pixels = read_upload(raw, headers["Content-Type"])
            assert pixels and mimetype.startswith("image/")
            file_id = f"file-vr005-{len(self.files)+1:06d}"
            self.image_uploads[file_id] = sha(pixels)
            self.files.append({"file_id": file_id, "payload_sha256": sha(pixels),
                               "image_bytes": len(pixels), "multipart_bytes": len(raw)})
            data = {"type": "file", "id": file_id, "mime_type": mimetype, "size_bytes": len(pixels),
                    "created_at": datetime.now(timezone.utc).isoformat(), "filename": name}
            return "application/json", wire(data)
        assert path == "/v1/messages", path
        body = json.loads(raw)
        self.bodies.append(raw)
        index = len(self.bodies)-1
        if index:
            previous = self.calls[index-1]
            found, = [block for msg in body["messages"] for block in msg["content"]
                      if block.get("type") == "tool_result" and block["tool_use_id"] == f"replay-{index-1}"]
            self.results.append({"event": previous["event_index"], "name": previous["name"],
                                 "serialized_tool_result": found})
        if index == len(self.calls):
            return "text/event-stream", sse({"type": "text", "text": "Offline replay complete."}, index, "end_turn")
        assert index < len(self.calls)
        call = self.calls[index]
        assert call["name"] in {tool["name"] for tool in body.get("tools", [])}, (index, call["name"])
        args = call["arguments"] | ({"path": str(self.media)} if call["name"] == "video_open" else {})
        assert not any("ev-" in str(value) for value in args.values()), "No reference remapping in selected traces"
        return "text/event-stream", sse({"type": "tool_use", "id": f"replay-{index}",
                                        "name": call["name"], "input": args}, index, "tool_use")


def start_sink(sink):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            try:
                size = int(self.headers["Content-Length"])
                body = self.rfile.read(size)
                assert len(body) == size
                content_type, reply = sink.respond(self.path, body, self.headers)
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)
            except Exception as exc:
                sink.errors.append(repr(exc))
                self.send_error(400, "Research invariant failed")

        def log_message(self, *_):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    return server


def profile(work, root, mode):
    spec = importlib.util.spec_from_file_location("frozen_profile", work / "input/bm02_profile.py")
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    source.VISUREACH_ENTRY = work / "visureach/video_observer_offline060/index.js"
    source.VISUREACH_PYTHON = work / ".venv/bin/python"
    rows = source._base_rows(root)
    rows.extend({"id": tool, "disabled": True} for tool in (
        "llm-deepseek-account", "plugin-package-inventory-deepseek"))
    if mode != "smoke":
        vr = source._visureach_row(root)
        vr["config"].update(evidenweftPath=str(work/"ew-baseline"), prediloomPath=str(work/"pl"))
        rows.append({"insert":[vr]})
    path = root / "sdk.patch.yml"
    path.write_bytes(wire(rows))
    return path


def child_env(root, origin):
    return {"PATH": os.environ["PATH"], "LANG": "C.UTF-8", "DSH_HOME": str(root/"dsh"),
            "DSH_TELEMETRY_DISABLED": "1", "DEEPSEEK_API_KEY": TOKEN, "DEEPSEEK_BASE_URL": origin,
            "VR005_SINK": origin, "VR005_GUARD_RESULT": str(root/"guard.log"), "TMPDIR": str(root)}


def observe(proc, root):
    queue = Queue()

    def read():
        try:
            for line in proc.stdout:
                queue.put(json.loads(line))
        finally:
            queue.put(None)

    Thread(target=read, daemon=True).start()

    def send(id_, method, params=None):
        request = {"jsonrpc":"2.0", "id":id_, "method":method}
        if params is not None:
            request["params"] = params
        proc.stdin.write(wire(request)+b"\n")
        proc.stdin.flush()

    def wait_for(test):
        while True:
            event = queue.get(timeout=150)
            if event is None:
                raise RuntimeError("SDK stdout closed")
            if test(event):
                return event

    send(1, "initialize", {"cwd":str(root), "provider":"deepseek-official",
                           "model":"deepseek-flash", "reasoningEffort":"max", "maxTokens":32768})
    initial = wait_for(lambda item:item.get("id")==1)
    assert initial["result"]["serverInfo"]["name"] == "deepseek-harness-sdk-runtime", initial
    send(2, "session/prompt", {"sessionId":"main", "contentBlocks":[{"type":"text",
            "text":"Offline research replay of recorded visual-observation tool calls. Preserve unknown boundaries."}]})
    prompt = wait_for(lambda item:item.get("id")==2)
    assert "result" in prompt, prompt
    final = wait_for(lambda item:item.get("method")=="session.event"
                     and item.get("params",{}).get("event",{}).get("type")=="turn/end")
    send(3, "shutdown")
    wait_for(lambda item:item.get("id")==3)
    assert proc.wait(timeout=30)==0
    return final["params"]["event"]["data"]["reason"]["kind"]


def capture(work, calls, media, mode, diagnostics=None):
    with TemporaryDirectory(prefix="vr005-") as temp:
        root = Path(temp)
        patch = profile(work, root, mode)
        sink = Sink(calls, media)
        server = start_sink(sink)
        origin = f"http://127.0.0.1:{server.server_address[1]}"
        cli = work/"host/node_modules/@deepseek-ai/dsh/lib/bin.js"
        try:
            started = perf_counter()
            cpu_begin = resource.getrusage(resource.RUSAGE_CHILDREN)
            with (root/"stderr.log").open("wb") as error:
                proc = subprocess.Popen(["node","--import",str(GUARD),str(cli),"--profile","sdk","--patch",str(patch)],
                                        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=error,
                                        cwd=root,env=child_env(root,origin))
                try:
                    reason = observe(proc, root)
                except Exception:
                    if diagnostics:
                        diagnostics.write_bytes((root/"stderr.log").read_bytes())
                    raise
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
            wall_s = perf_counter() - started
            cpu_end = resource.getrusage(resource.RUSAGE_CHILDREN)
            guard = (root/"guard.log").read_text().splitlines()
            assert guard == ["VR005_OUTBOUND_FETCH_BLOCKED", "VR005_OUTBOUND_SOCKET_BLOCKED"]
            assert not sink.errors, sink.errors
            assert len(sink.bodies) == len(calls) + 1, (reason, len(sink.bodies), len(calls))
            assert len(sink.results) == len(calls)
            metrics = {"guard": guard, "route": "deepseek-official", "model": "deepseek-flash",
                       "turn_end": reason, "file_uploads": len(sink.files),
                       "host_wall_s": round(wall_s, 5),
                       "host_cpu_s": round(cpu_end.ru_utime + cpu_end.ru_stime - cpu_begin.ru_utime - cpu_begin.ru_stime, 5),
                       "host_wait_peak_rss_kib": cpu_end.ru_maxrss,
                       "host_data_files_bytes": sum(p.stat().st_size for p in (root/"data").rglob("*") if p.is_file()),
                       "file_upload_wire_body_bytes": sum(f["multipart_bytes"] for f in sink.files),
                       "sdk_home_files_bytes": sum(p.stat().st_size for p in (root/"dsh").rglob("*") if p.is_file()),
                       "product_cache_files_bytes": sum(p.stat().st_size for p in (root/"cache").rglob("*") if p.is_file())}
            return sink, metrics
        finally:
            server.shutdown()
            server.server_close()


def cross_process(frame, previous, original, session):
    with TemporaryDirectory(prefix="vr005-reference-check-") as temp:
        root = Path(temp)
        sources = {"frame": frame, "previous": previous, "fallback": original}
        base = {"session": session}
        for key, blob in sources.items():
            path = root/key
            path.write_bytes(blob)
            base[key] = str(path)
        bad_frame = json.loads(frame)
        msg_index = next(i for i,m in enumerate(bad_frame["body"]["messages"]) if isinstance(m, int))
        bad_frame["body"]["messages"][msg_index] = 9999999
        (root/"bad_frame").write_bytes(wire(bad_frame))
        (root/"wrong_previous").write_bytes(b'{"messages":[]}')
        result = {}
        for label, overrides in (
            ("restart_with_current_ack", {}),
            ("wrong_session", {"session": "wrong_session"}),
            ("expired", {"recent": False}),
            ("missing", {"previous": None}),
            ("corrupted_index", {"frame": str(root/"bad_frame")}),
            ("mismatched_previous", {"previous": str(root/"wrong_previous")}),
        ):
            reply = subprocess.check_output([sys.executable, "-B", str(Path(references.__file__))],
                                            input=wire(base | overrides))
            item = json.loads(reply)
            assert item["fallback"] == (label != "restart_with_current_ack")
            assert item["restored_sha256"] == sha(original)
            result[label] = item
        return result


def next_requests(sink, session):
    reports = []
    previous, example = None, None
    for index, body in enumerate(sink.bodies):
        started = perf_counter()
        if previous:
            packed, ack_bytes, prior_bytes, prior_count = references.pack(body, previous, session)
            assert references.recover(packed, previous, session) == body
            raw_savings = len(body) - len(packed) - ack_bytes
            if prior_count and (example is None or len(body)>len(example[2])):
                example = packed, previous, body
        else:
            packed, ack_bytes, prior_bytes, prior_count, raw_savings = body, 0, 0, 0, 0
        duration = perf_counter() - started
        data = json.loads(body)
        count = Counter()

        def visit(node):
            if isinstance(node, dict):
                if node.get("type") == "image":
                    source = node["source"]
                    count["images"] += 1
                    count[source["type"]+"_image"] += 1
                    if source["type"] == "file":
                        assert source["file_id"] in sink.image_uploads
                for value in node.values():
                    visit(value)
            elif isinstance(node, list):
                for value in node:
                    visit(value)

        visit(data["messages"])
        reports.append({"request":index+1, "body_sha256": sha(body), "bytes":len(body),
                        "matching_previous_message_bytes": prior_bytes, "matching_previous_messages": prior_count,
                        "offline_packed_bytes":len(packed), "offline_ack_bytes": ack_bytes,
                        "net_saved_bytes": raw_savings, "net_saved_pct":round(100*raw_savings/len(body),5),
                        "offline_codec_wall_s": round(duration,6), "message_image_blocks":dict(count)})
        previous = body
    return reports, cross_process(*example, session) if example else {}


def evidence_rows(sink):
    old = {}
    results = []
    for row, call in zip(sink.results, sink.calls, strict=True):
        result = row["serialized_tool_result"]
        text = "\n".join(block.get("text", "") for block in result["content"] if block["type"] == "text")
        pts = [int(p) for line in text.splitlines() if not line.startswith("[REUSED]")
               for p in re.findall(r"pts=(-?\d+)[^\n]*?evidence_id=ev-[a-f0-9]+", line)]
        images = [block["source"] for block in result["content"] if block["type"] == "image"]
        if images:
            assert len(images) == len(pts), (row["event"], len(images), pts)
        attachments = []
        for stamp, item in zip(pts if images else [], images, strict=True):
            assert item["type"] == "file"
            digest = sink.image_uploads[item["file_id"]]
            purpose = sha(wire(call["arguments"].get("reason")))
            prior = old.setdefault(digest, [])
            if not prior:
                classification = "first_delivery"
            elif any(x == stamp and y == purpose for x,y in prior):
                classification = "same_pts_same_purpose"
            elif any(x == stamp for x,_ in prior):
                classification = "same_pts_different_purpose"
            else:
                classification = "different_pts"
            attachments.append({"pts":stamp,"file_id":item["file_id"],"sha256":digest,
                                "byte_repeat_classification":classification})
            prior.append((stamp,purpose))
        results.append({"event":row["event"],"tool":row["name"],"error":bool(result.get("is_error")),
                        "delivery_checks":attachments,"response_digest":sha(wire(result)),
                        "reused_pts": [int(p) for line in text.splitlines() if line.startswith("[REUSED]")
                                       for p in re.findall(r"pts=(-?\d+)",line)],
                        "original_evidence_id_mentions":len(re.findall(r"\bev-[a-f0-9]+\b", text))})
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=lambda p: Path(p).resolve())
    p.add_argument("--trace", choices=("smoke",*TRACES), default="smoke")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--diagnostics", type=Path)
    args = p.parse_args()
    media = args.work/"inputs/bm01/corpus/media/bm01_static_board.mp4"
    assert sha(media.read_bytes()) == M01
    calls = []
    if args.trace != "smoke":
        history, = [r for r in json.loads((args.work/"input/receipts.json").read_text())["runs"]
                    if r["run_id"] == args.trace]
        calls = history["calls"]
    sink, measures = capture(args.work, calls, media, args.trace, args.diagnostics)
    bodies, controls = next_requests(sink, args.trace)
    errors = [row["event"] for row in sink.results if row["serialized_tool_result"].get("is_error")]
    result = {"case": args.trace, **measures, "next_requests": bodies, "reference_controls": controls,
              "tool_errors":errors,"file_uploads_by_hash":sink.files,"tools":evidence_rows(sink),
              "historical_reported_images": history["image_attachment_count"] if calls else None,
              "external_requests": 0, "model_tokens": None}
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    if args.trace != "smoke":
        print([(row["event"],row["name"],row["serialized_tool_result"].get("is_error")) for row in sink.results])


if __name__=="__main__":
    main()
