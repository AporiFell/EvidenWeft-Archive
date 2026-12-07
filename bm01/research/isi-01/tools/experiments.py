#!/usr/bin/env python3
"""Deterministic complete-product controls and engineering comparisons for ISI-01."""
import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from replay import BM01, decoded, demand_delta, dump, load, product, sha


def control(path, static=False):
    width, height = 640, 360
    rng = np.random.default_rng(7012026)
    base = rng.integers(32, 155, (height, width, 3), dtype=np.uint8)
    args = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}", "-r", "5", "-i", "-", "-vf",
            "select='not(eq(n,87))'", "-fps_mode", "vfr", "-c:v", "libx264", "-threads", "1",
            "-crf", "14", "-pix_fmt", "yuv420p", "-video_track_timescale", "1000", str(path)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as ffmpeg:
        for i in range(180):
            frame = np.roll(base, (i - 37) * 3 if 38 <= i < 47 and not static else 0, axis=1).copy()
            if i == 88 and not static:
                frame[220:280, 44:106] = (220, 30, 65)
            if 80 <= i < 104 and not static:
                frame[30:125, 370:550] = (25, 230, 90)
            ffmpeg.stdin.write(frame.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Control encoding failed")
    return sha(path.read_bytes())


def checked(mcp, name, args=None, images=None):
    error, text, shas, wall = mcp.call(name, args or {})
    if error:
        raise RuntimeError(f"{name}: {text}")
    if images is not None:
        assert len(shas) == images, (name, len(shas))
    return decoded(text) or text, shas, round(wall, 5)


def open_source(mcp, path):
    text, _, _ = checked(mcp, "video_open", {"path": str(path)}, images=0)
    assert "uncomputed" in text
    checked(mcp, "observation_goal", {"goal": "Investigate two visual explanations with exact evidence"}, images=0)


def scope_contract(entry, python, media, work):
    with product(entry, python, work, [media.parent], {"disabledDimensions": ["D5"]}) as (mcp, names):
        open_source(mcp, media)
        assert not list((work / "cache").rglob("complete.json"))
        cases = {
            "cold_lookup": {"goal": "color change", "lookup_only": True},
            "empty_pts": {"goal": "color change", "bounds_pts": [17400, 17400]},
            "text_change_inference": {"goal": "text changes"},
            "empty_dimensions": {"goal": "color change", "dimensions": [], "relations": []},
            "empty_relations": {"goal": "spatial relation", "dimensions": ["D6"], "relations": []},
            "disabled_mixed": {"dimensions": ["D4", "D5"]},
            "global_roi_filter": {"dimensions": ["D1", "D2", "D3"], "ranking_scope": "global_filtered",
                                  "roi": [40, 210, 76, 80], "bounds_pts": [17200, 17800], "page_size": 24},
            "false_clock_acceptance": {"dimensions": ["D2"], "bounds_pts": [17300, 17300]},
        }
        rows = {}
        for name, args in cases.items():
            result, _, _ = checked(mcp, "observation_query", args, images=0)
            scope = result["computed_scope"]
            rows[name] = {"requested": args, "mapping": result["query_understanding"],
                          "request_coverage": scope.get("demand_coverage"),
                          "actual_computed_region": scope["actual_computed_region_native_xywh"],
                          "coverage_note": result["uncomputed_scope"]["outside_roi_note"],
                          "candidates": result["candidates"]}
        error, _, images, _ = mcp.call("observation_query", {"relations": ["R4", "E", "invalid"]})
        assert error and not images
        retrieve, _, _ = checked(mcp, "requirement_query", {"questions": [
            {"terms": ["D2", "R3"], "operator": "any", "answer": "yes"}], "mode": "progressive"}, images=0)
        overview, _, _ = checked(mcp, "catalog_search", {"mode": "latest", "start": 16, "end": 19}, images=0)
        anchors = [int(x) for x in re.findall(r"pts=(\d+)", overview)]
        assert len(anchors) > 2 and anchors == sorted(anchors, reverse=True)
        pts = [17200, 17600, 17800]
        _, originals, _ = checked(mcp, "delivery_request", {"pts": pts, "reason": "Resolve the bracket"}, images=3)
        scope, _, _ = checked(mcp, "amr_scope", {"bounds_pts": [17200, 17800], "level": "time"}, images=0)
        compared, _, _ = checked(mcp, "visual_compare", {"pts_a": pts[0], "pts_b": pts[-1]}, images=0)
        _, reread, _ = checked(mcp, "delivery_request", {"pts": pts, "reason": "Recheck the original", "reuse_existing": False}, images=3)
        assert originals == reread
        return {"queries": rows, "static_tools": len(names), "reverse_pts": anchors,
                "exact_original_sha256": originals, "amr": scope["amr"]["bounds_pts"],
                "capability_retrieval_compatible_count": len(retrieve["compatible"]),
                "comparison_state": compared.get("status"), "invalid_explicit_relation_rejected": error}


def saved(root, ref):
    paths = list((root / "cache").rglob(f"{ref}.json"))
    assert len(paths) == 1, (ref, len(paths))
    raw = paths[0].read_bytes()
    assert ref == "vo-" + sha(raw)
    return load(paths[0])["data"]


def trigger_receipt(mcp, root, params):
    value, _, wall = checked(mcp, "change_triggers", params, images=0)
    data = saved(root, value["result_ref"])
    return value, data, wall


def normalized(data, root):
    prefix = str(root)

    def scrub(value):
        if isinstance(value, str):
            if value.startswith(prefix):
                relative = value[len(prefix):].replace("\\", "/")
                relative = re.sub(r"(-source-)[0-9a-f]{64}(?=/)", r"\1<runtime>", relative)
                return "<run>" + relative
            return value
        if isinstance(value, list):
            return [scrub(item) for item in value]
        if isinstance(value, dict):
            return {k: Path(v).name if k == "source_path" else scrub(v) for k, v in value.items()}
        return value

    return scrub({k: v for k, v in data.items() if k != "computation_cache_hit"})


def digest(data):
    import json
    return sha(json.dumps(data, sort_keys=True, ensure_ascii=False).encode())


def run_triggers(entry, python, media, work, static, long):
    profiles = ({"point_gap": {"start": 17.5, "end": 17.5}, "cold_full": {},
                 "empty": {"start": 0, "end": 0}, "right_page": {"start": 16, "end": 19, "cursor": 4, "page_size": 2}}
                if not long else {"narrow": {"start": 162, "end": 168}})
    rows = {}
    with product(entry, python, work, [media.parent]) as (mcp, _):
        open_source(mcp, media)
        visited = set()
        for label, params in profiles.items():
            brief, data, wall = trigger_receipt(mcp, work, params)
            rows[label] = {"digest": digest(normalized(data, work)), "wall_s": wall,
                           "candidate_count": data["candidate_count"], "missing_endpoints": len(data["outside_catalogue"]),
                           "shown_items": len(brief.get("items", [])), "total_in_page": data["total"],
                           "new_demand": demand_delta(work, visited)}
            if label == "point_gap":
                rows[label]["crossing_anchor_pairs"] = sum(
                    row["observation_a"]["t"] < 17.5 < row["observation_c"]["t"] for row in data["candidates"])
                rows[label]["fallback_count"] = sum(row["dimension"] is None for row in data["candidates"])
            if label == "right_page" and data["candidates"] and not static:
                hit = data["candidates"][0]
                val, _, _ = checked(mcp, "change_recheck", {"trigger_result_ref": brief["result_ref"],
                                           "trigger_id": hit["id"], "start": 17.2, "end": 18.0, "fps": 5}, images=0)
                data = saved(work, val["result_ref"])
                rows[label]["recheck_digest"] = digest(normalized(data, work))
    return rows


def long_trigger_pair(baseline, prototype, python, media):
    import contextlib
    rows = {"baseline": [], "prototype": []}
    with contextlib.ExitStack() as stack:
        roots = {}
        transports = {}
        for name, entry in [("baseline", baseline), ("prototype", prototype)]:
            root = Path(stack.enter_context(TemporaryDirectory(prefix=f"isi01-{name}-")))
            mcp, _ = stack.enter_context(product(entry, python, root, [media.parent]))
            open_source(mcp, media)
            roots[name], transports[name] = root, mcp
        for iteration in range(4):
            for name in (("baseline", "prototype") if iteration % 2 == 0 else ("prototype", "baseline")):
                brief, data, wall = trigger_receipt(transports[name], roots[name], {"start": 162, "end": 168})
                rows[name].append({"digest": digest(normalized(data, roots[name])), "wall_s": wall,
                                   "candidate_count": data["candidate_count"],
                                   "missing_endpoints": len(data["outside_catalogue"]),
                                   "cache_hit": brief["computation_cache_hit"]})
                print("M08", iteration, name, wall, flush=True)
        for name in rows:
            assert len({x["digest"] for x in rows[name]}) == 1
        assert rows["baseline"][0]["digest"] == rows["prototype"][0]["digest"]
    return rows


def catalog_records(root, dims):
    path = next(p for p in (root / "cache").rglob("catalog.json")
                if p.parent.parent.name == "requests"
                and load(p.parent / "complete.json")["catalogue"]["coverage"]["capabilities"] == dims)
    frames = load(path)["frames"]
    return {dim: {"nominations": [(row["pts"], v) for row in frames for v in row["nominations"] if v["dimension_id"] == dim],
                  "observations": [(row["pts"], v) for row in frames for v in row["observations"] if v["dimension_id"] == dim]}
            for dim in dims}


def dimensions(entry, python, media, root, batch):
    dims = ["D4", "D5", "D1", "D3"]
    with product(entry, python, root, [media.parent]) as (mcp, _):
        open_source(mcp, media)
        checked(mcp, "observation_query", {"dimensions": ["D2"], "start": 0, "end": 24}, images=0)
        visited = set()
        demand_delta(root, visited)
        records, times, sizes = {}, [], []
        if batch:
            value, _, wall = checked(mcp, "observation_query", {"dimensions": dims, "relations": [], "start": 0, "end": 24, "page_size": 24}, images=0)
            times.append(wall)
            sizes.append(len(value["candidates"]["items"]))
            records = catalog_records(root, sorted(dims))
        else:
            for dim in dims:
                text, _, wall = checked(mcp, "catalog_search", {"dimension": dim, "page_size": 15}, images=0)
                times.append(wall)
                sizes.append(len(re.findall(r"pts=", text)))
                records.update(catalog_records(root, [dim]))
        return {"wall_s": times, "shown_frame_counts": sizes, "demand": demand_delta(root, visited),
                "per_dimension": {dim: {"count": len(value["nominations"]), "digest": digest(value)}
                                  for dim, value in records.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--prototype", required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--python", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--suite", required=True, choices=["controls", "t12", "t08"])
    args = parser.parse_args()
    args.python = args.python.absolute()
    report = {"suite": args.suite, "transport": "static MCP", "paid_model_calls": 0}
    with TemporaryDirectory(prefix="isi01-experiments-") as temp:
        root = Path(temp)
        if args.suite == "controls":
            report.update(controls={})
            for static in [False, True]:
                path = root / ("static.mp4" if static else "confounded.mp4")
                control_sha = control(path, static)
                if not static:
                    work = root / "scope_contract"
                    work.mkdir()
                    report["scope_contract"] = scope_contract(args.entry, args.python, path, work)
                rows = {}
                for arm, entry in [("baseline", args.entry), ("prototype", args.prototype)]:
                    work = root / f"{path.stem}-{arm}"
                    work.mkdir()
                    rows[arm] = run_triggers(entry, args.python, path, work, static, long=False)
                for label, row in rows["baseline"].items():
                    assert row["digest"] == rows["prototype"][label]["digest"], (path.name, label)
                    assert row.get("recheck_digest") == rows["prototype"][label].get("recheck_digest"), (path.name, label)
                report["controls"][path.stem] = {"media_sha256": control_sha, "arms": rows}
        elif args.suite == "t08":
            media = BM01 / "corpus/media/bm01_long_monitor.mp4"
            report["samples"] = long_trigger_pair(args.entry, args.prototype, args.python, media)
        else:
            media = BM01 / "corpus/media/bm01_static_board.mp4"
            report["pairs"] = []
            for i in range(3):
                rows = {}
                for arm in (("split", "batch") if i % 2 == 0 else ("batch", "split")):
                    work = root / f"{i}-{arm}"
                    work.mkdir()
                    rows[arm] = dimensions(args.entry, args.python, media, work, arm == "batch")
                    print("T12", i, arm, rows[arm]["wall_s"], flush=True)
                report["pairs"].append(rows)
                dump(args.out, report)
    dump(args.out, report)


if __name__ == "__main__":
    main()
