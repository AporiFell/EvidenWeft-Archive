"""Measure unchanged VisuReach MCP wire and reversible payload references offline."""
import argparse
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

MEDIA_SHA = "ed70378370061851906b8f4040b25470489888ebecfb8a60a98ba0b4affa6988"
EVIDENCE_ID = re.compile(r"\bev-[a-f0-9]+\b")
FRAME_ID = re.compile(r"pts=(-?\d+)[^\n]*?source_frame=(\d+)[^\n]*?evidence_id=(ev-[a-f0-9]+)")
REFERENCE = "vr004_local_payload_ref"


def wire(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


class PayloadDictionary:
    """Byte-equal payload references. Each table lives within one replay session."""

    def __init__(self, kinds):
        self.kinds = set(kinds)
        self.seen = {}
        self.payloads = []

    def encode(self, raw):
        value = json.loads(raw)
        for block in value["result"]["content"]:
            kind = block["type"]
            if kind not in self.kinds:
                continue
            key = "text" if kind == "text" else "data"
            item = (kind, block.get("mimeType"), block[key])
            if item not in self.seen:
                self.seen[item] = len(self.seen)
                continue
            ref = {REFERENCE: self.seen[item]}
            if len(wire(ref)) < len(wire(block[key])):
                block[key] = ref
        return wire(value) + b"\n"

    def decode(self, packed):
        value = json.loads(packed)
        for block in value["result"]["content"]:
            kind = block["type"]
            if kind not in self.kinds:
                continue
            key = "text" if kind == "text" else "data"
            payload = block[key]
            if isinstance(payload, str):
                item = (kind, block.get("mimeType"), payload)
                if item not in self.seen:
                    self.seen[item] = len(self.payloads)
                    self.payloads.append(item)
            else:
                ref = payload[REFERENCE]
                if not isinstance(ref, int) or ref < 0 or ref >= len(self.payloads):
                    raise ValueError("Missing or foreign-session payload reference")
                stored_kind, stored_mime, block[key] = self.payloads[ref]
                if (stored_kind, stored_mime) != (kind, block.get("mimeType")):
                    raise ValueError("Reference type mismatch")
        return wire(value) + b"\n"


def ledger_stats(cache):
    found = sorted(cache.glob("**/sessions/*.jsonl"))
    if not found:
        return {"status": "unavailable_at_expected_path"}
    counts = Counter()
    for session in found:
        known = set()
        raw = session.read_bytes()
        counts["bytes"] += len(raw)
        replica, = cache.rglob(f"active-journal-v3/{session.name}")
        assert [json.loads(r) for r in raw.splitlines() if r.strip()] == [
            json.loads(r) for r in replica.read_bytes().splitlines() if r.strip()]
        counts["replica_bytes"] += replica.stat().st_size
        for row in raw.splitlines():
            if not row.strip():
                continue
            json.loads(row)
            ids = EVIDENCE_ID.findall(row.decode())
            counts["records"] += 1
            counts["original_evidence_id_mentions"] += len(ids)
            counts["previous_record_id_mentions"] += sum(ref in known for ref in ids)
            counts["previous_record_id_utf8_bytes"] += sum(len(ref) for ref in ids if ref in known)
            known.update(ids)
    return {"sessions": len(found), **counts}


class Sample:
    def __init__(self, client, telemetry, root, source):
        self.client, self.telemetry, self.root, self.source = client, telemetry, root, source
        self.rows = []
        self.originals = {}
        self.image_contexts = {}
        self.texts, self.lines = set(), set()
        self.schemes = {
            label: (PayloadDictionary(kinds), PayloadDictionary(kinds))
            for label, kinds in (("text_only", ("text",)), ("image_only", ("image",)),
                                 ("joint", ("text", "image")))
        }

    def call(self, name, arguments, *, group="ordinary", expected_error=False):
        before = dict(self.originals)
        error, text, hashes, timing = self.telemetry.run_call(self.client, name, arguments)
        assert error is expected_error, (name, text)
        blocks = self.client.response["result"]["content"]
        wire_raw = self.client.raw
        texts = [item["text"] for item in blocks if item["type"] == "text"]
        lines = [line for item in texts for line in item.splitlines(keepends=True) if len(line.encode()) >= 20]
        known_ids = {t[1] for t in before.values()}
        mentions = [ref for item in texts for ref in EVIDENCE_ID.findall(item)]
        output_mentions = Counter(ref for ref in mentions if ref in known_ids)
        request_mentions = Counter(ref for ref in EVIDENCE_ID.findall(wire(arguments).decode()) if ref in known_ids)
        addresses = [(int(pts), int(frame), ref) for pts, frame, ref in FRAME_ID.findall(text)]
        for pts, frame, ref in addresses:
            assert pts not in self.originals or self.originals[pts] == (frame, ref)
            self.originals[pts] = frame, ref
        text_n = sum(len(item.encode()) for item in texts)
        escaped_n = sum(len(wire(item)) - 2 for item in texts)
        row = {"step": len(self.rows) + 1, "group": group, "tool": name, "error": error, **timing,
               "request_wire_bytes": self.client.request_bytes, "response_wire_bytes": len(wire_raw),
               "text_utf8_bytes": text_n, "json_escaped_text_bytes": escaped_n,
               "exact_prior_text_block_utf8_bytes": sum(len(item.encode()) for item in texts if item in self.texts),
               "exact_prior_text_line_utf8_bytes_at_least_20": sum(len(line.encode()) for line in lines if line in self.lines),
               "known_original_id_mentions_in_request": sum(request_mentions.values()),
               "known_original_id_mentions_in_response": sum(output_mentions.values()),
               "known_original_id_utf8_bytes_in_response": sum(len(ref) * n for ref, n in output_mentions.items()),
               "response_pts": [pts for pts, _, _ in addresses],
               "reused_source_references": sum(line.startswith("[REUSED]") for line in text.splitlines()),
               "raw_response_sha256": sha(wire_raw)}
        self.texts.update(texts)
        self.lines.update(lines)
        image_blocks = [item for item in blocks if item["type"] == "image"]
        metadata = self.telemetry.prior.decoded(text)
        images = []
        for index, (block, digest) in enumerate(zip(image_blocks, hashes, strict=True)):
            png = base64.b64decode(block["data"], validate=True)
            assert digest == sha(png)
            if name in ("delivery_request", "source_resample"):
                fresh = [(int(pts), int(frame), ref) for line in text.splitlines()
                         if not line.startswith("[REUSED]") for pts, frame, ref in FRAME_ID.findall(line)]
                assert len(fresh) == len(image_blocks)
                pts, frame, _ = fresh[index]
                context = ("original", pts)
                native, = (self.root / "cache").rglob(f"native/frame_{frame}.png")
                native_hash = sha(native.read_bytes())
            else:
                by_ref = {ref: pts for pts, (_, ref) in self.originals.items()}
                ids = ([arguments["evidence_id"]] if name == "evidence_crop"
                       else [view["evidence_id"] for view in arguments["views"]])
                contexts = wire([arguments.get("native_xywh"), arguments.get("scale"),
                                 [view["native_xywh"] for view in arguments.get("views", [])]]).decode()
                context = (name, *(by_ref[ref] for ref in ids), contexts, index)
                native_hash = metadata.get("parent_png_sha256")
                if name == "evidence_crop":
                    assert metadata["attachment_sha256"] == digest and native_hash
                else:
                    assert metadata["panels"][index]["attachment_sha256"] == digest
                    assert metadata["pixel_parity_max_diff"] == 0
            purpose = arguments.get("reason")
            previous = self.image_contexts.setdefault((block["mimeType"], png), [])
            if not previous:
                repeat = "first"
            elif any(saved_context == context and saved_purpose == purpose for saved_context, saved_purpose in previous):
                repeat = "same_evidence_same_purpose"
            elif any(saved_context == context for saved_context, _ in previous):
                repeat = "same_evidence_different_purpose"
            else:
                repeat = "different_evidence_context"
            previous.append((context, purpose))
            images.append({"transport_sha256": digest, "png_bytes": len(png), "base64_bytes": len(block["data"]),
                           "native_or_parent_sha256": native_hash, "evidence_context": context, "repeat": repeat,
                           "width": int.from_bytes(png[16:20]), "height": int.from_bytes(png[20:24])})

        row["images"] = images
        row["framing_bytes"] = len(wire_raw) - escaped_n - sum(i["base64_bytes"] for i in images)
        if name == "visual_compare" and not error:
            assert metadata.get("status") == "completed"
            assert [item["pts"] for item in metadata["original"]] == [arguments["pts_a"], arguments["pts_b"]]
            row["pair_source_pts"] = [item["pts"] for item in metadata["original"]]
            row["pair_scope_sha256"] = sha(wire(metadata.get("channels")))
        row["offline_reference_bytes"] = {}
        for label, (encoder, decoder) in self.schemes.items():
            packed = encoder.encode(wire_raw)
            assert decoder.decode(packed) == wire_raw, (name, label)
            row["offline_reference_bytes"][label] = len(packed)
        self.rows.append(row)
        print(name, row["response_wire_bytes"], len(images), error, file=sys.stderr)
        return metadata

    def execute(self):
        self.call("video_open", {"path": str(self.source)})
        self.call("observation_goal", {"goal": "Inspect visible motion and source boundaries. Preserve unobserved intervals and physical causes as unknown."})
        sample = {"start": 0, "end": 2, "count": 3, "reason": "Establish the initial scene and motion."}
        self.call("source_resample", sample)
        first, middle, last = sorted(self.originals)
        self.call("observation_coverage", {"start": 0, "end": 3, "zoom": "windows", "window_seconds": 1})
        self.call("evidence_list", {"start": 0, "end": 3})
        self.call("source_resample", sample | {"reason": "Recover the same source anchors while checking time coverage."})
        self.call("visual_compare", {"pts_a": first, "pts_b": middle})
        crop = {"evidence_id": self.originals[middle][1], "native_xywh": [180, 120, 170, 150], "scale": 1,
                "reason": "Inspect texture at the initial boundary."}
        self.call("evidence_crop", crop)
        self.call("evidence_crop", crop | {"native_xywh": [220, 135, 145, 125],
                                          "reason": "Inspect a distinct neighboring region at the same time."})
        self.call("evidence_view_pack", {
            "scale": 1, "reason": "Compare different source times without merging their identities.",
            "views": [{"evidence_id": self.originals[pts][1], "native_xywh": [180, 120, 170, 150], "label": name}
                      for pts, name in ((first, "Earlier"), (last, "Later"))]})
        self.call("evidence_list", {"start": 0, "end": 3})
        self.ordinary_ledger = ledger_stats(self.root / "cache")

        self.call("evidence_crop", crop, group="positive_control")
        self.call("evidence_crop", crop | {"reason": "Same crop pixels, different evidence purpose."},
                  group="positive_control")
        self.call("delivery_request", {"pts": [first], "reason": "Explicit active recheck of original source."},
                  group="positive_control")
        self.call("evidence_list", {"start": 0, "end": 3}, group="positive_control")
        self.call("evidence_crop", crop | {"evidence_id": "ev-000000000000"}, group="positive_control",
                  expected_error=True)


def summarize(rows):
    image_counts = Counter(i["repeat"] for row in rows for i in row["images"])
    image_bytes = Counter()
    for row in rows:
        for item in row["images"]:
            image_bytes[item["repeat"]] += item["base64_bytes"]
    wire_bytes = sum(row["response_wire_bytes"] for row in rows)
    return {
        "calls": len(rows), "errors": sum(row["error"] for row in rows), "response_wire_bytes": wire_bytes,
        "request_wire_bytes": sum(row["request_wire_bytes"] for row in rows),
        **{key: sum(row[key] for row in rows) for key in (
            "framing_bytes", "json_escaped_text_bytes", "text_utf8_bytes", "exact_prior_text_block_utf8_bytes",
            "exact_prior_text_line_utf8_bytes_at_least_20", "known_original_id_mentions_in_request",
            "known_original_id_mentions_in_response", "known_original_id_utf8_bytes_in_response",
            "reused_source_references")},
        "image_count_by_repeat": dict(image_counts),
        "image_base64_bytes_by_repeat": dict(image_bytes),
        "image_png_bytes": sum(i["png_bytes"] for row in rows for i in row["images"]),
        "offline_reference_net_saved_bytes": {
            key: wire_bytes - sum(row["offline_reference_bytes"][key] for row in rows)
            for key in rows[0]["offline_reference_bytes"]
        },
        "tool_wall_s": round(sum(row["wall_s"] for row in rows), 5),
        "tool_cpu_s": round(sum(row["cpu_s"] for row in rows), 4),
        "sampled_peak_tree_rss_bytes": max(row["peak_tree_rss_bytes"] for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "source", "out"):
        parser.add_argument(f"--{key}", type=lambda p: Path(p).resolve(), required=True)
    args = parser.parse_args()
    assert sha(args.source.read_bytes()) == MEDIA_SHA
    sys.path.insert(0, str(args.work / "inputs/bm01/research/isi-02/tools"))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "VR-ENG-001"))
    import telemetry
    from source_check import check_native_pixels
    prior = telemetry.prior

    class CapturedMCP(prior.MCP):
        def rpc(self, method, params):
            self.id += 1
            request = json.dumps({"jsonrpc": "2.0", "id": self.id, "method": method, "params": params}) + "\n"
            self.request_bytes = len(request.encode())
            self.proc.stdin.write(request)
            self.proc.stdin.flush()
            line = self.lines.get(timeout=120)
            if line is None:
                raise RuntimeError("Product MCP exited before response")
            self.raw = line.encode()
            self.response = json.loads(self.raw)
            assert self.response["id"] == self.id
            return self.response["result"]

    prior.MCP = CapturedMCP  # Replace only the offline Python client, independently of the product.
    config = {"isi02FeatureStorage": "zlib", "isi02LazyTriggerRasters": True, "unobservedAxis": True,
              "evidenweftPath": str(args.work / "ew-baseline"), "prediloomPath": str(args.work / "pl")}
    with TemporaryDirectory(prefix="vr004-") as temp:
        root = Path(temp)
        entry = args.work / "visureach/video_observer_offline060/mcp_stdio.js"
        with prior.product(entry, Path(sys.executable), root, [args.source.parent], config) as (client, _):
            sample = Sample(client, telemetry, root, args.source)
            sample.execute()
        rows = sample.rows
        first_image = next(i for row in rows for i in row["images"])
        assert first_image["png_bytes"] > 0
        unknown_ref = {"result": {"content": [{"type": "image", "mimeType": "image/png", "data": {REFERENCE: 0}}]}}
        try:
            PayloadDictionary(["image"]).decode(wire(unknown_ref))
        except ValueError:
            pass
        else:
            raise AssertionError("Foreign-session reference was not rejected")
        native = check_native_pixels(root / "cache", args.source)
        assert len(native) == 3 and all(r["equal"] for r in native)
        result = {"sample": "VR-ENG-004 M05 engineering", "input_sha256": MEDIA_SHA,
                  "rows": rows, "ordinary": summarize([r for r in rows if r["group"] == "ordinary"]),
                  "positive_control": summarize([r for r in rows if r["group"] == "positive_control"]),
                  "whole": summarize(rows), "cache": telemetry.cache(root),
                  "ordinary_product_session_ledger": sample.ordinary_ledger,
                  "product_session_ledger": ledger_stats(root / "cache"),
                  "independent_native_rgb": native,
                  "exact_wire_roundtrip": True, "fresh_dictionary_rejects_unresolved_ref": True,
                  "actual_outbound_model_request_bytes": None, "model_tokens_measured": None}
        prior.dump(args.out, result)


if __name__ == "__main__":
    main()
