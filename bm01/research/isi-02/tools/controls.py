"""Independent timing, raster and observation-contract controls for the full product."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from telemetry import cache, normalized, prior, run_call


def make_media(path, *, static=False, offset=2, codec="libx264"):
    width, height = 640, 360
    rng = np.random.default_rng(381902)
    base = rng.integers(32, 159, (height, width, 3), dtype=np.uint8)
    filters = f"select='not(eq(n,17)+eq(n,27)+eq(n,29))',setpts=PTS+{offset}/TB"
    options = ["-crf", "13", "-bf", "0", "-pix_fmt", "yuv420p", "-video_track_timescale", "1000"] if codec == "libx264" else ["-pix_fmt", "bgr0"]
    with subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                           "-video_size", "640x360", "-framerate", "5", "-i", "-", "-vf", filters,
                           "-fps_mode", "vfr", "-c:v", codec, "-threads", "1", *options, str(path)],
                          stdin=subprocess.PIPE) as ffmpeg:
        for i in range(50):
            frame = np.roll(base, 5 * (i - 35) if 36 <= i < 40 and not static else 0, axis=1).copy()
            if not static and 18 <= i < 21:
                frame[82:154, 46:115] = (250, 20, 30)
                frame[220:282, 425:493] = (15, 250, 75)
            if not static and 31 <= i < 33:
                frame[92:174, 252:333] = (250, 240, 20)
            ffmpeg.stdin.write(frame.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Could not encode control")
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                     "-show_entries", "stream=time_base,codec_name:frame=best_effort_timestamp_time",
                                     "-of", "json", str(path)])
    from json import loads
    value = loads(probe)
    clock = [float(row["best_effort_timestamp_time"]) for row in value["frames"]]
    assert len(clock) in (46, 47) and clock[0] == offset, clock
    assert len({round(b-a, 5) for a, b in zip(clock, clock[1:])}) > 1
    return {"sha256": prior.sha(path.read_bytes()), "stream": value["streams"][0],
            "first_s": clock[0], "last_s": clock[-1], "count": len(clock), "clock_s": clock}


def opened(mcp, media):
    raw = checked(mcp, "video_open", {"path": str(media)})[0]
    assert "uncomputed" in raw
    checked(mcp, "observation_goal", {"goal": "Check independent changes against fixed source observations"})


def checked(mcp, tool, args=None):
    error, text, images, timing = run_call(mcp, tool, args or {})
    if error:
        raise RuntimeError(f"{tool}: {text}")
    return prior.decoded(text) or text, images, timing


def stored(root, value):
    ref = value["result_ref"]
    matches = list((root / "cache").rglob(ref + ".json"))
    assert len(matches) == 1
    assert "vo-" + prior.sha(matches[0].read_bytes()) == ref
    return prior.load(matches[0])["data"]


def trigger(mcp, root, args=None):
    value, images, timing = checked(mcp, "change_triggers", args)
    assert not images
    return value, stored(root, value), timing


def same_payload(value, root, media):
    return normalized(value, root, media, {})


def payload(mcp, root, media, key, args=None):
    value, data, timing = trigger(mcp, root, args)
    return {"case": key, "visible": same_payload(value, root, media), "stored": same_payload(data, root, media),
            "measurements": timing}, data


def analysis_addresses(data):
    return {o["pts"]: o["image_ref"]["path"] for row in data["candidates"]
            for o in [row["observation_a"], row["observation_c"]]}


def error_family(text):
    for marker in ("UnidentifiedImageError", "FileNotFoundError", "KeyError: 'a_id'"):
        if marker in text:
            return marker
    raise RuntimeError("An unexpected worker error occurred: " + text)


def run_projections(entry, python, root, media, source, lazy, fault):
    config = {"isi02LazyTriggerRasters": True} if lazy else {}
    result = {"cases": {}, "parameters": config}
    with prior.product(entry, python, root, [media.parent], config) as (mcp, _):
        opened(mcp, media)
        first = source["first_s"]
        point = first + 3.4
        narrow = {"start": point, "end": point, "page_size": 2}
        row, _ = payload(mcp, root, media, "cold_missing_pts", narrow)
        row["cache_after"] = cache(root)
        result["cases"]["cold_missing_pts"] = row
        for key, args in (("full", {}), ("page", {"cursor": 1, "page_size": 2}),
                          ("empty_start", {"start": first, "end": first})):
            row, data = payload(mcp, root, media, key, args)
            result["cases"][key] = row
            if key == "full":
                full = data
                result["full_cache"] = cache(root)
        addresses = analysis_addresses(full)
        result["analysis_png_sha256_by_pts"] = {str(k): prior.sha(Path(v).read_bytes()) for k, v in addresses.items()}
        matching = [c for c in full["candidates"] if c["observation_a"]["t"] <= point <= c["observation_c"]["t"]]
        result["boundary"] = {"request_s": point, "real_frame_at_point": point in source["clock_s"],
                              "candidate_count": len(matching),
                              "strictly_crossing": sum(c["observation_a"]["t"] < point < c["observation_c"]["t"] for c in matching),
                              "fallback_count": sum(c["dimension"] is None for c in full["candidates"])}
        if full["candidates"]:
            visible, _, _ = trigger(mcp, root, {})
            full_hit = full["candidates"][0]
            detail, _, _ = checked(mcp, "evidence_detail", {"result_ref": visible["result_ref"],
                                                           "path": ["candidates", "0", "observation_a", "pts"]})
            assert detail["value"] == full_hit["observation_a"]["pts"]
            error, text, images, _ = run_call(mcp, "change_recheck", {"trigger_result_ref": visible["result_ref"],
                          "trigger_id": full_hit["id"], "start": first+2, "end": first+8, "fps": 5})
            assert not images
            if error:
                result["recheck"] = {"error": error_family(text)}
            else:
                result["recheck"] = same_payload(stored(root, prior.decoded(text)), root, media)
        if fault and matching:
            required = {o["pts"] for c in matching for o in [c["observation_a"], c["observation_c"]]}
            outside = sorted(addresses.keys() - required)
            assert outside
            result["faults"] = {}
            for label, pts in (("outside_projection", outside[-1]), ("required_by_projection", min(required))):
                path = Path(addresses[pts])
                original = path.read_bytes()
                for damage in ["corrupt", "missing"]:
                    case = {"pts": pts}
                    for side, params in (("point", narrow), ("full", {})):
                        if damage == "corrupt":
                            path.write_bytes(b"invalid PNG")
                        else:
                            path.unlink()
                        try:
                            error, text, _, timing = run_call(mcp, "change_triggers", params)
                            value = prior.decoded(text)
                            case[side] = {"mcp_error": error, "structured_status": value.get("status"),
                                          "wall_s": timing["wall_s"], "candidate_count": value.get("candidate_count"),
                                          "error_family": error_family(text) if error else None,
                                          "analysis_png_restored": path.is_file() and path.read_bytes() == original}
                        finally:
                            path.write_bytes(original)
                    result["faults"][f"{label}_{damage}"] = case
    return result


def roi_control(entry, python, root, media):
    with prior.product(entry, python, root, [media.parent]) as (mcp, _):
        opened(mcp, media)
        args = {"dimensions": ["D1"], "relations": [], "ranking_scope": "global_filtered", "page_size": 24}
        full, _, _ = checked(mcp, "observation_query", args)
        multi = next((row for row in full["candidates"]["items"] if len(row["regions_analysis_xywh"]) >= 2), None)
        if multi is None:
            return {"control": "no_multi_region_opportunity", "global": same_payload(full, root, media)}
        a, b = multi["regions_analysis_xywh"][:2]
        native = [2*x for x in a]
        localized, _, _ = checked(mcp, "observation_query", {**args, "roi": native, "bounds_pts": [multi["pts"], multi["pts"]]})
        leaked = any(b in row["regions_analysis_xywh"] for row in localized["candidates"]["items"])
        return {"control": "two_regions", "anchor_pts": multi["pts"], "roi_native": native,
                "inside_analysis": a, "other_analysis": b, "out_of_roi_leak": leaked,
                "global": same_payload(full, root, media), "localized": same_payload(localized, root, media)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=lambda x: Path(x).resolve(), required=True)
    p.add_argument("--prototype", type=lambda x: Path(x).resolve())
    p.add_argument("--engineering", type=lambda x: Path(x).resolve())
    p.add_argument("--python", type=lambda x: Path(x).absolute(), required=True)
    p.add_argument("--engine-python", type=lambda x: Path(x).absolute())
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--roi-only", action="store_true")
    args = p.parse_args()
    with TemporaryDirectory(prefix="isi02-controls-") as tmp:
        root = Path(tmp)
        report = {}
        for name, codec, static, suffix in [("vfr_h264", "libx264", False, "mp4"),
                                          ("vfr_ffv1", "ffv1", False, "mkv"),
                                          ("vfr_static", "libx264", True, "mp4")]:
            video = root / f"{name}.{suffix}"
            source = make_media(video, codec=codec, static=static)
            result = {"source": source, "arms": {}}
            if name == "vfr_h264":
                work = root / "roi"
                work.mkdir()
                result["roi"] = roi_control(args.base, args.python, work, video)
            if not args.roi_only:
                arms = [("cp03", args.base, args.python, False),
                        ("isi01", args.prototype, args.python, False),
                        ("lazy", args.engineering, args.engine_python, True)]
                for label, entry, python, lazy in arms:
                    work = root / f"{name}-{label}"
                    work.mkdir()
                    result["arms"][label] = run_projections(entry, python, work, video, source, lazy, name == "vfr_h264")
                    print(name, label, result["arms"][label]["boundary"], flush=True)
                base = result["arms"]["cp03"]
                for label in ("isi01", "lazy"):
                    current = result["arms"][label]
                    for key, case in base["cases"].items():
                        assert all(case[field] == current["cases"][key][field] for field in ("visible", "stored")), (name, label, key)
                    assert current["recheck"] == base["recheck"], (name, label)
                    assert current["analysis_png_sha256_by_pts"] == base["analysis_png_sha256_by_pts"], (name, label)
            report[name] = result
            if args.roi_only:
                break
    prior.dump(args.out, report)


if __name__ == "__main__":
    main()
