"""Exercise guarded ROI ordering and feature-cache failures via the static MCP product."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def damage_feature(cache, case):
    feature, = cache.rglob("*-motion.zlib")
    if case == "corrupt":
        data = bytearray(feature.read_bytes())
        data[-1] ^= 1
        feature.write_bytes(data)
    else:
        feature.unlink()
        if case == "unreadable":
            # read_bytes raises IsADirectoryError even for a privileged runner.
            feature.mkdir()


def replay(root, media, case, client, telemetry, verify_pixels):
    before_roi = case != "roi-first"
    query = {"goal": "Locate local pixel changes.", "intent": "local_change_detection",
             "dimensions": ["D2"], "start": 0, "end": 1.2, "page_size": 24}
    rois = {"roi-a": [40, 260, 120, 80], "roi-b": [80, 260, 140, 80]}
    global_query = ("global", "observation_query", query)
    roi_queries = [(name, "observation_query", query | {"roi": roi, "ranking_scope": "roi_local"})
                   for name, roi in rois.items()]
    calls = [
        ("open", "video_open", {"path": str(media)}),
        ("goal", "observation_goal", {"goal": "Locate changes and inspect the corresponding source frames."}),
    ]
    calls.extend([global_query, *roi_queries] if before_roi else [*roi_queries, global_query])
    calls.extend([
        ("deliver", "delivery_request", {"pts": [400, 500, 600, 800, 900],
                                         "reason": "Inspect source frames around local change."}),
        ("invalid", "observation_query", query | {"roi": [600, 359, 50, 50]}),
    ])
    results = {}
    seen = set()
    for label, name, arguments in calls:
        if label == "roi-a" and case in ("corrupt", "missing", "unreadable"):
            damage_feature(root / "cache", case)
        error, text, images, timing = telemetry.run_call(client, name, arguments)
        assert error == (label == "invalid"), (case, label, text)
        row = {"error": error, "transport_sha256": images, "timing": timing,
               "demand": telemetry.prior.demand_delta(root, seen)}
        if error:
            row["error_text"] = text.replace(str(root), "<run>")
        if label in ("global", "roi-a", "roi-b"):
            value = json.loads(text)
            scope = value["computed_scope"]
            row["semantic"] = {key: value[key] for key in ("status", "candidates", "uncomputed_scope")}
            row["semantic"]["scope"] = {key: scope[key] for key in (
                "bounds_pts", "output_pts_count", "measurements", "roi_native_xywh",
                "ranking_scope", "parity_with_global_filtered", "global_shared_context")}
        if label == "deliver":
            row["pts"] = [int(pts) for pts, _ in telemetry.prior.FRAME_LINE.findall(text)]
            assert row["pts"] == arguments["pts"] and len(images) == len(arguments["pts"])
        results[label] = row

    cache = root / "cache"
    pixels = verify_pixels(cache, media)
    assert len(pixels) == 5 and all(item["equal"] for item in pixels)
    native = sorted((p for p in cache.rglob("frame_*.png") if p.parent.name == "native"), key=lambda p: p.name)
    return {"calls": results, "independent_source": pixels, "cache": telemetry.cache(root),
            "native_png": {p.name: telemetry.prior.sha(p.read_bytes()) for p in native},
            "fixture_sha256": telemetry.prior.sha(media.read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "plugin", "ew", "pl", "study"):
        parser.add_argument(f"--{name}", required=True, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    sys.path[:0] = [str(args.inputs / "bm01/research/isi-02/tools"), str(args.study),
                    str(args.ew), str(args.ew / "tests")]
    import telemetry
    from source_check import check_native_pixels
    from test_so02_spatial_demand import _make_competition_and_closure_clip

    config = {"isi02FeatureStorage": "zlib", "isi02LazyTriggerRasters": True, "unobservedAxis": True,
              "evidenweftPath": str(args.ew), "prediloomPath": str(args.pl)}
    report = {}
    with TemporaryDirectory(prefix="vr002-fixture-") as temp:
        work = Path(temp)
        media = _make_competition_and_closure_clip(work / "fixture.mp4")
        for case in ("global-first", "roi-first", "corrupt", "missing", "unreadable"):
            root = work / case
            root.mkdir()
            with telemetry.prior.product(args.plugin / "mcp_stdio.js", Path(sys.executable), root,
                                         [work], config) as (client, _):
                report[case] = replay(root, media, case, client, telemetry, check_native_pixels)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
