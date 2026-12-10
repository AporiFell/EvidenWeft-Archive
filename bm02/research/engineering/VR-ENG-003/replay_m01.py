"""Run the published T12/M01 tool sequence and one labeled order control."""
import argparse
import platform
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

M01 = "35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1"
RUN = "T12_m01_open_observation__C__R1"
RECEIPTS = "bm02/01/observations/bm02_01_27_receipts_sanitized.json"
CROP_PTS = {54: 0, 56: 0, 61: 0, 63: 0, 65: 8000}
CASES = {
    "history": None,
    # Same public arguments, with no prior ROI work to populate legacy registration.
    "global-first-control": (14, 16, 38, 31, 40),
}
COVERAGE_FIELDS = (
    "bounds_pts", "range_seconds", "output_pts_status", "output_pts_count", "measurements",
    "output_roi_native_xywh", "roi_native_xywh", "actual_computed_region_native_xywh",
    "actual_computed_region_analysis_xywh", "support_neighborhood_px", "global_shared_context",
    "ranking_scope", "parity_with_global_filtered",
)


def motion_storage(cache):
    report = {}
    for name, pattern in (("roi_registration", "win-*-motion.json"), ("global_motion", "*-motion.zlib")):
        files = list(cache.rglob(pattern))
        report[name] = {"files": len(files), "bytes": sum(path.stat().st_size for path in files)}
    return report


def replay(spec, case, root, media, args, telemetry, verify_pixels):
    prior = telemetry.prior
    if CASES[case] is not None:
        by_event = {call["event_index"]: call for call in spec["calls"]}
        calls = [by_event[event] for event in CASES[case]]
    else:
        calls = spec["calls"]
    config = {"isi02FeatureStorage": "zlib", "isi02LazyTriggerRasters": True, "unobservedAxis": True,
              "evidenweftPath": str(args.ew), "prediloomPath": str(args.pl)}
    cache = root / "cache"
    rows, delivered, seen, features, catalogs = [], {}, set(), set(), set()
    with prior.product(args.plugin / "mcp_stdio.js", Path(sys.executable), root,
                       [media.parent], config) as (client, names):
        for call in calls:
            event, name = call["event_index"], call["name"]
            assert name in names
            arguments = dict(call["arguments"])
            if name == "video_open":
                arguments["path"] = str(media)
            if event in CROP_PTS:
                # PTS established by the public crop reasons and shared historical ID.
                arguments["evidence_id"] = delivered[CROP_PTS[event]]
            error, text, images, timing = telemetry.run_call(client, name, arguments)
            addresses = prior.FRAME_LINE.findall(text)
            delivered.update((int(pts), ref) for pts, ref in addresses)
            scrubbed = text.replace(str(root), "<run>").replace(str(media), "<media>")
            scrubbed = re.sub(r"\bev-[0-9a-f]+\b",
                              lambda m: next((f"ev-at-{pts}" for pts, ref in delivered.items()
                                              if ref == m[0]), "<evidence-ref>"), scrubbed)
            if error:
                assert name != "video_open", scrubbed
            row = {"event": event, "tool": name, "error": error, "transport_sha256": images,
                   "delivered_pts": [int(pts) for pts, _ in addresses], "timing": timing,
                   "demand": prior.demand_delta(root, seen)}
            if error:
                row["error_text"] = scrubbed
            if name == "observation_query" and not error:
                value = prior.decoded(scrubbed)
                assert value
                scope = value["computed_scope"]
                semantic = {key: value.get(key) for key in (
                    "status", "query_understanding", "candidates", "uncomputed_scope", "delivered_in_window")}
                semantic["coverage"] = {key: scope.get(key) for key in COVERAGE_FIELDS}
                row.update(semantic_sha256=telemetry.digest(semantic),
                           candidate_pts_in_order=[item["pts"] for item in value["candidates"]["items"]],
                           unknown_sha256=telemetry.digest(value["uncomputed_scope"]),
                           dimensions=value["query_understanding"]["mapped_dimensions"],
                           bounds_pts=scope["bounds_pts"], requested_roi=arguments.get("roi"))
            row["motion_features"] = []
            for path in sorted(cache.rglob("window-features.json")):
                if path not in features:
                    features.add(path)
                    row["motion_features"].extend(prior.load(path))
            row["new_catalogue_frame_digests"] = []
            for path in sorted(cache.glob("**/requests/*/**/catalog.json")):
                if path not in catalogs:
                    catalogs.add(path)
                    frames = prior.load(path)["frames"]
                    row["new_catalogue_frame_digests"].append(
                        telemetry.digest(telemetry.normalized(frames, root, media, {})))
            row["new_catalogue_frame_digests"].sort()
            rows.append(row)
            print(f"{case} {event} {name} error={error} wall={timing['wall_s']}", file=sys.stderr, flush=True)
    native = sorted((p for p in cache.rglob("frame_*.png") if p.parent.name == "native"), key=lambda p: p.name)
    return {"case": case, "calls": rows, "native_png": {p.name: prior.sha(p.read_bytes()) for p in native},
            "independent_source": verify_pixels(cache, media), "cache": telemetry.cache(root),
            "registration_storage": motion_storage(cache)}


def git_head(repo):
    return subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "plugin", "ew", "pl", "out"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--case", choices=CASES, required=True)
    args = parser.parse_args()
    for key, path in vars(args).items():
        if isinstance(path, Path):
            setattr(args, key, path.resolve())
    prior_dir = Path(__file__).resolve().parents[1] / "VR-ENG-001"
    sys.path[:0] = [str(args.inputs / "bm01/research/isi-02/tools"), str(prior_dir)]
    import telemetry
    from source_check import check_native_pixels

    prior = telemetry.prior
    media = args.inputs / "bm01/corpus/media/bm01_static_board.mp4"
    assert prior.sha(media.read_bytes()) == M01
    receipts = args.inputs / RECEIPTS
    spec, = [run for run in prior.load(receipts)["runs"] if run["run_id"] == RUN]
    with TemporaryDirectory(prefix="vr003-") as temp:
        report = replay(spec, args.case, Path(temp), media, args, telemetry, check_native_pixels)
    report["provenance"] = {
        "run_id": RUN, "input_media_sha256": M01, "public_receipt_sha256": prior.sha(receipts.read_bytes()),
        "lock_sha256": prior.sha((args.inputs / "bm02/01/EXPERIMENT_LOCK.json").read_bytes()),
        "visureach": git_head(args.plugin), "evidenweft": git_head(args.ew), "prediloom": git_head(args.pl),
        "kernel": platform.release(), "python": platform.python_version(),
        "node": subprocess.check_output(["node", "--version"], text=True).strip(),
        "ffmpeg": subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0],
    }
    prior.dump(args.out, report)


if __name__ == "__main__":
    main()
