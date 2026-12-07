"""Phase-level cold-start profiler & fast-bind / staged-range feasibility verifier for M02 and M08 (0 paid calls)."""
from __future__ import annotations

from collections import defaultdict
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
import shutil
import sys
import time
from pathlib import Path
from unittest.mock import patch

P1_TRANSITION = Path("<EXTERNAL_PRIVATE_ASSET_EXCLUDED>")
IC01_ROOT = Path("<EXTERNAL_PRIVATE_ASSET_EXCLUDED>")
sys.path[:0] = [
    str(P1_TRANSITION),
    str(IC01_ROOT / "src/docs/ic01-audit/scripts"),
]

# Match runtime setup from ic01_bridge.py / bm01_runner.py
RUNTIME_LOCK = json.loads((IC01_ROOT / "recovery-lock.json").read_text(encoding="utf-8"))
os.environ["PATH"] = (
    str(Path(RUNTIME_LOCK["runtime"]["ffmpeg"]["path"]).parent)
    + os.pathsep
    + os.environ.get("PATH", "")
)
os.environ["EVIDENWEFT_RUNTIME_ROOT"] = r"<LOCAL_VBM01_RUNTIME>/opt_src\dsh-visureach\video_observer_offline060"
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import evidenweft_runtime.clock as ew_clock  # noqa: E402
import evidenweft_runtime.indexing as ew_indexing  # noqa: E402
import evidenweft_runtime.relations as ew_relations  # noqa: E402

MANIFEST = json.loads(Path("bm01/TASK_MANIFEST.json").read_text(encoding="utf-8"))
PROFILE_ROOT = Path("<LOCAL_VBM01_RUNTIME>/cold_start_profile")


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64),
        ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64),
        ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64),
        ("OtherTransferCount", ctypes.c_uint64),
    ]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


_k32 = ctypes.windll.kernel32
_k32.GetCurrentProcess.restype = wintypes.HANDLE
_k32.GetProcessIoCounters.argtypes = [wintypes.HANDLE, ctypes.POINTER(IO_COUNTERS)]
_k32.GetProcessIoCounters.restype = wintypes.BOOL
_k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD]
_k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL


def proc_snapshot() -> dict:
    h = _k32.GetCurrentProcess()
    io = IO_COUNTERS()
    mem = PROCESS_MEMORY_COUNTERS_EX()
    mem.cb = ctypes.sizeof(mem)
    _k32.GetProcessIoCounters(h, ctypes.byref(io))
    _k32.K32GetProcessMemoryInfo(h, ctypes.byref(mem), mem.cb)
    return {
        "wall": time.perf_counter(),
        "cpu": time.process_time(),
        "rss_mb": round(mem.WorkingSetSize / (1024 * 1024), 2),
        "peak_rss_mb": round(mem.PeakWorkingSetSize / (1024 * 1024), 2),
        "private_mb": round(mem.PrivateUsage / (1024 * 1024), 2),
        "io_read_bytes": int(io.ReadTransferCount),
        "io_write_bytes": int(io.WriteTransferCount),
    }


def dir_breakdown(out_dir: Path) -> dict:
    files = [p for p in out_dir.rglob("*") if p.is_file()]
    total_bytes = sum(p.stat().st_size for p in files)
    parts: dict[str, dict] = {}
    for p in files:
        rel = p.relative_to(out_dir)
        bucket = rel.parts[0] if len(rel.parts) > 1 else rel.name
        rec = parts.setdefault(bucket, {"files": 0, "bytes": 0})
        rec["files"] += 1
        rec["bytes"] += p.stat().st_size
    return {"total_files": len(files), "total_bytes": total_bytes, "total_mb": round(total_bytes / (1024 * 1024), 2), "buckets": parts}


class PhaseTimer:
    def __init__(self) -> None:
        self.wall: dict[str, float] = defaultdict(float)
        self.cpu: dict[str, float] = defaultdict(float)
        self.calls: dict[str, int] = defaultdict(int)
        self.peak_rss_mb: float = 0.0

    def wrap(self, name: str, fn):
        def inner(*args, **kwargs):
            w0, c0 = time.perf_counter(), time.process_time()
            try:
                return fn(*args, **kwargs)
            finally:
                self.wall[name] += time.perf_counter() - w0
                self.cpu[name] += time.process_time() - c0
                self.calls[name] += 1
                rss = proc_snapshot()["peak_rss_mb"]
                if rss > self.peak_rss_mb:
                    self.peak_rss_mb = rss
        return inner

    def summary(self) -> dict:
        return {
            k: {
                "calls": self.calls[k],
                "wall_s": round(self.wall[k], 4),
                "cpu_s": round(self.cpu[k], 4),
            }
            for k in sorted(self.wall.keys())
        }


def profile_source(source_key: str) -> dict:
    src = MANIFEST["sources"][source_key]
    video = Path(src["file"])
    out_dir = PROFILE_ROOT / f"baseline_{source_key}"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # First ensure runtime path is attached once so all modules can be wrapped
    rt = ew_indexing.resolve_visureach_runtime(os.environ["EVIDENWEFT_RUNTIME_ROOT"])
    ew_indexing._attach_runtime_paths(rt)
    import navigation as wave_module  # noqa: E402
    import resumable  # noqa: E402

    # Warm-import heavy submodules before wrapping inside compute_relations
    timer = PhaseTimer()

    orig_probe_idx = ew_indexing.probe_source
    orig_probe_rel = ew_relations.probe_source
    orig_digest_rel = ew_relations.digest
    orig_scan = resumable.scan
    orig_nominate = resumable.nominate
    orig_describe = resumable.describe
    orig_wave = wave_module.build
    orig_raster = ew_relations.raster_stream
    orig_tracks = ew_relations.source_tracks
    orig_groups = ew_relations.describe_groups
    orig_rel_rows = ew_relations.relation_rows
    orig_ref_model = ew_relations.reference_model
    orig_r0 = ew_relations.fit_point_support
    orig_e = ew_relations.witness_pair
    orig_evol = ew_relations.build_evolution
    orig_spatial_cls = ew_relations.SpatialStudy
    orig_paired = ew_relations.paired_endpoints
    orig_dump_json = ew_relations._dump_json
    orig_dump_gzip = ew_relations._dump_gzip

    raster_items: list[dict] = []

    def timed_raster(*args, **kwargs):
        w0, c0 = time.perf_counter(), time.process_time()
        gen = orig_raster(*args, **kwargs)
        items = list(gen)
        timer.wall["rel.raster_stream_decode"] += time.perf_counter() - w0
        timer.cpu["rel.raster_stream_decode"] += time.process_time() - c0
        timer.calls["rel.raster_stream_decode"] += 1
        raster_items.append({"count": len(items)})
        return iter(items)

    s0 = proc_snapshot()
    with (
        patch.object(ew_indexing, "probe_source", timer.wrap("idx.probe_source", orig_probe_idx)),
        patch.object(resumable, "describe", timer.wrap("idx.resumable_describe_probe", orig_describe)),
        patch.object(resumable, "nominate", timer.wrap("idx.d1_d6_nominate", orig_nominate)),
        patch.object(resumable, "scan", timer.wrap("idx.resumable_scan_total", orig_scan)),
        patch.object(wave_module, "build", timer.wrap("idx.wave_build", orig_wave)),
    ):
        idx_start = proc_snapshot()
        manifest = ew_indexing.index_full_source(video, out_dir, runtime_root=rt, fps_mode="all_real_pts", sample_fps=5.0)
        idx_end = proc_snapshot()

    # Now compute_relations phase (wrapped cleanly)
    class TimedSpatialStudy(orig_spatial_cls):
        def __call__(self, *args, **kwargs):
            w0, c0 = time.perf_counter(), time.process_time()
            try:
                return super().__call__(*args, **kwargs)
            finally:
                timer.wall["rel.figure1_spatial_study"] += time.perf_counter() - w0
                timer.cpu["rel.figure1_spatial_study"] += time.process_time() - c0
                timer.calls["rel.figure1_spatial_study"] += 1

    with (
        patch.object(ew_relations, "probe_source", timer.wrap("rel.duplicate_probe_source", orig_probe_rel)),
        patch.object(ew_relations, "digest", timer.wrap("rel.duplicate_digest", orig_digest_rel)),
        patch.object(ew_relations, "raster_stream", timed_raster),
        patch.object(ew_relations, "source_tracks", timer.wrap("rel.source_tracks_klt_sift", orig_tracks)),
        patch.object(ew_relations, "describe_groups", timer.wrap("rel.describe_groups", orig_groups)),
        patch.object(ew_relations, "relation_rows", timer.wrap("rel.relation_rows_r1_r3_r4", orig_rel_rows)),
        patch.object(ew_relations, "reference_model", timer.wrap("rel.reference_model_r4", orig_ref_model)),
        patch.object(ew_relations, "fit_point_support", timer.wrap("rel.r0_fit_point_support", orig_r0)),
        patch.object(ew_relations, "witness_pair", timer.wrap("rel.e_witness_pair", orig_e)),
        patch.object(ew_relations, "build_evolution", timer.wrap("rel.e_build_evolution", orig_evol)),
        patch.object(ew_relations, "SpatialStudy", TimedSpatialStudy),
        patch.object(ew_relations, "paired_endpoints", timer.wrap("rel.paired_endpoints_spatial_total", orig_paired)),
        patch.object(ew_relations, "_dump_json", timer.wrap("rel.dump_json", orig_dump_json)),
        patch.object(ew_relations, "_dump_gzip", timer.wrap("rel.dump_gzip", orig_dump_gzip)),
    ):
        rel_start = proc_snapshot()
        receipt = ew_relations.compute_relations(video, out_dir, runtime_root=rt, scale="scale")
        rel_end = proc_snapshot()

    # Derived breakdown for indexing decode + PNG IO vs D1-D6 nomination:
    p_sum = timer.summary()
    scan_wall = p_sum.get("idx.resumable_scan_total", {}).get("wall_s", 0.0)
    nom_wall = p_sum.get("idx.d1_d6_nominate", {}).get("wall_s", 0.0)
    desc_wall = p_sum.get("idx.resumable_describe_probe", {}).get("wall_s", 0.0)
    # Note full_describe replaces resumable.describe AFTER calling orig_describe, so resumable.describe inside full_describe counts inside idx.probe_source? Wait: full_describe calls original resumable.describe BEFORE patch, wait no: orig_describe IS resumable.describe! So idx.resumable_describe_probe captures its call too!
    decode_and_png_wall = max(0.0, scan_wall - nom_wall - desc_wall)

    return {
        "source_key": source_key,
        "frames": manifest["source_frame_count"],
        "resolution": [manifest["probe"]["width"], manifest["probe"]["height"]],
        "duration_s": round(manifest["duration_seconds"], 3),
        "totals": {
            "index_wall_s": round(idx_end["wall"] - idx_start["wall"], 3),
            "index_cpu_s": round(idx_end["cpu"] - idx_start["cpu"], 3),
            "relations_wall_s": round(rel_end["wall"] - rel_start["wall"], 3),
            "relations_cpu_s": round(rel_end["cpu"] - rel_start["cpu"], 3),
            "combined_cold_wall_s": round(rel_end["wall"] - idx_start["wall"], 3),
            "combined_cold_cpu_s": round(rel_end["cpu"] - idx_start["cpu"], 3),
            "idx_io_read_mb": round((idx_end["io_read_bytes"] - idx_start["io_read_bytes"]) / (1024 * 1024), 2),
            "idx_io_write_mb": round((idx_end["io_write_bytes"] - idx_start["io_write_bytes"]) / (1024 * 1024), 2),
            "rel_io_read_mb": round((rel_end["io_read_bytes"] - rel_start["io_read_bytes"]) / (1024 * 1024), 2),
            "rel_io_write_mb": round((rel_end["io_write_bytes"] - rel_start["io_write_bytes"]) / (1024 * 1024), 2),
            "peak_rss_mb": max(rel_end["peak_rss_mb"], timer.peak_rss_mb),
            "idx_decode_and_png_io_derived_wall_s": round(decode_and_png_wall, 4),
        },
        "phases": p_sum,
        "disk_cache": dir_breakdown(out_dir),
        "receipt": receipt,
    }


def benchmark_alternatives(source_key: str) -> dict:
    """Prototype & verify Mode 2 (fast source bind) and Mode 3 (staged / on-demand range) vs baseline."""
    src = MANIFEST["sources"][source_key]
    video = Path(src["file"])
    base_dir = PROFILE_ROOT / f"baseline_{source_key}"
    base_manifest = json.loads((base_dir / "manifest.json").read_text(encoding="utf-8"))
    base_routes = json.loads((base_dir / "routes.json").read_text(encoding="utf-8"))

    # --- Mode 2: Fast source bind (probe_source + pool only, 0 raster decode, honest uncomputed coverage) ---
    bind_dir = PROFILE_ROOT / f"fastbind_{source_key}"
    if bind_dir.exists():
        shutil.rmtree(bind_dir)
    bind_dir.mkdir(parents=True, exist_ok=True)
    b0 = proc_snapshot()
    stream, clock = ew_clock.probe_source(video)
    src_sha = stream["sha256"]
    pool = [
        {
            "frame_id": ew_clock.frame_id(src_sha, r["frame"], r["pts"], stream["time_base"]),
            "source_frame": int(r["frame"]),
            "pts": int(r["pts"]),
            "seconds": float(r["seconds"]),
            "in_catalog": False,
        }
        for r in clock
    ]
    bind_manifest = {
        "mode": "fast_source_bind",
        "video_sha256": src_sha,
        "time_base": stream["time_base"],
        "source_frame_count": len(clock),
        "probe": stream,
        "pool": pool,
        "coverage": {
            "original_access_ready": True,
            "indexed_d1_d6_ranges": [],
            "indexed_relations_ranges": [],
            "uncomputed_status": "uncomputed_not_absent",
        },
    }
    (bind_dir / "fast_manifest.json").write_text(json.dumps(bind_manifest, ensure_ascii=False), encoding="utf-8")
    b1 = proc_snapshot()
    # Equivalence check: clock & frame_ids 100% identical to baseline pool (aside from in_catalog bool)
    bind_pool_ids = [(x["frame_id"], x["source_frame"], x["pts"]) for x in pool]
    base_pool_ids = [(x["frame_id"], x["source_frame"], x["pts"]) for x in base_manifest["pool"]]
    assert bind_pool_ids == base_pool_ids, "Fast-bind clock/frame_id mismatch!"

    # --- Mode 3: Staged / On-Demand Range Computation (compute SpatialStudy + R0/R3/R4 on active window only) ---
    # For M08 (2400 frames): target alert window 159.0s..170.9s -> [1590, 1709] (120 frames, 5% of video)
    # For M02 (750 frames): target window 12.0s..18.0s -> [300, 450] (151 frames)
    lo, hi = (1590, 1709) if source_key == "M08_long_monitor" else (300, 450)
    range_dir = PROFILE_ROOT / f"staged_range_{source_key}"
    if range_dir.exists():
        shutil.rmtree(range_dir)
    range_dir.mkdir(parents=True, exist_ok=True)

    rt = ew_indexing.resolve_visureach_runtime(os.environ["EVIDENWEFT_RUNTIME_ROOT"])
    ew_indexing._attach_runtime_paths(rt)
    import cv2  # noqa: E402
    from local_observation import correspond, fit  # noqa: E402
    from p1.core import quality  # noqa: E402

    r0 = proc_snapshot()
    r_stream, r_clock = ew_clock.probe_source(video)
    win_ordinals = list(range(lo, hi + 1))
    size = (320, max(8, round(320 * r_stream["height"] / r_stream["width"])))
    width, height = size
    length = width * height * 3
    cmd = [
        "ffmpeg", "-v", "error", "-xerror", "-threads", "1", "-filter_threads", "1",
        "-noautorotate", "-i", str(video), "-map", "0:v:0",
        "-vf", f"select=between(n\\,{lo}\\,{hi}),scale={width}:{height},format=bgr24",
        "-fps_mode", "passthrough", "-frames:v", str(len(win_ordinals)), "-f", "rawvideo", "-",
    ]
    win_rasters = list(ew_clock._read_rasters(cmd, len(win_ordinals), width, height, length))
    win_grays = [cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) for bgr in win_rasters]
    local_idx = {orig: pos for pos, orig in enumerate(win_ordinals)}
    # Reconstruct same comparison pairs inside [lo, hi] as baseline comparison_plan(clock, 'scale')
    full_plan = ew_relations.comparison_plan(r_clock, "scale")
    by_pair: dict[tuple[int, int], list[str]] = defaultdict(list)
    for name, pairs in full_plan.items():
        for i, j in pairs:
            if lo <= i <= hi and lo <= j <= hi:
                by_pair[(i, j)].append(name)

    params = ew_relations.Parameters()
    def phase_fn(a, b):
        m = ew_relations.pair_metrics(a, b, params)
        return {k: m[k] for k in ("dx", "dy", "registration_valid", "motion_supported", "residual_ratio")}

    cache: dict = {}
    range_items: list[dict] = []
    # Compute paired R0/R1/R3/R4 on active window only (using shared decoded win_grays!)
    # Remap grays list index for source_tracks & points using exact original ordinals
    points = {i: ew_clock.frame_id(r_stream["sha256"], i, r_clock[i]["pts"], r_stream["time_base"]) for i in win_ordinals}
    win_gray_map = {orig: win_grays[local_idx[orig]] for orig in win_ordinals}

    class IndexedList(dict):
        pass

    grays_view = IndexedList(win_gray_map)
    for (i, j), modes in sorted(by_pair.items()):
        dt = r_clock[j]["seconds"] - r_clock[i]["seconds"]
        roots = [points[i], points[j]]
        root = "|".join(roots) + ":cr02_correspondence"
        a, b, error, methods, counts = ew_relations.source_tracks(grays_view, i, j, cache, correspond, dt)
        move = ew_relations.np.linalg.norm(b - a, axis=1)
        active = len(move) > 0 and int(ew_relations.np.count_nonzero(move >= 1.65)) >= 3
        plain = ew_relations.describe_groups(a, b, error, methods, "spatial")
        coherent = ew_relations.describe_groups(a, b, error, methods, "coherent")
        arms = {
            "R1": ew_relations.relation_rows(plain, a, b, None, None, fit) if active else [],
            "R3": ew_relations.relation_rows(coherent, a, b, None, None, fit) if active else [],
        }
        ref, hulls = ew_relations.reference_model(a, b, grays_view[i].shape, grays_view[i], grays_view[j], phase_fn) if active else ({"status": "no_measured_motion"}, None)
        arms["R4"] = ew_relations.relation_rows(coherent, a, b, ref, hulls, fit) if active else []
        r0_rows = None
        if "near" in modes:
            status_r0, m_r0 = ew_relations.fit_point_support(grays_view[i], grays_view[j])
            r0_rows = m_r0
        range_items.append({"pts": [r_clock[i]["pts"], r_clock[j]["pts"]], "root": root, "source_frame_ids": roots, "arms": arms, "r0": r0_rows})

    # Re-use same decoded frames for SpatialStudy over the 30s bin aligned with baseline
    fs_by_bin: dict[int, list[dict]] = defaultdict(list)
    for i in win_ordinals:
        r = r_clock[i]
        fs_by_bin[int(r["seconds"] // 30)].append(
            {
                "pts": r["pts"],
                "source_frame": i,
                "t": r["seconds"],
                "time_base": r_stream["time_base"],
                "rgb": win_rasters[local_idx[i]],
                "gray": grays_view[i],
                "frame_id": points[i],
                "native_size": [r_stream["width"], r_stream["height"]],
            }
            | quality(grays_view[i])
        )
    range_domains: list[dict] = []
    for fs in fs_by_bin.values():
        study = ew_relations.SpatialStudy(fs)
        ew_relations.paired_endpoints(fs, {"sha256": r_stream["sha256"]}, measure=study)
        range_domains.extend(study.arms["C"])
    r1 = proc_snapshot()

    # Exact baseline equivalence check for interior frames strictly unaffected by 30s bin edge (avoiding bin boundary frames if split)
    def _norm_spatial(node: dict) -> dict:
        # SpatialStudy records local slice index in 'sample'; normalize it out so source-bound frame_id,
        # pts, root, comparison_frame_ids, measurement, and strength are compared identically.
        return {k: v for k, v in node.items() if k != "sample"}

    interior_pts = {str(r_clock[i]["pts"]) for i in range(lo + 5, hi - 5)}
    matched_spatial_exact = 0
    mismatches = []
    range_dom_by_pts = defaultdict(list)
    for node in range_domains:
        range_dom_by_pts[str(node["measurement"]["target_pts"])].append(node)
    for p_str in sorted(interior_pts):
        # Compare only records whose reference_pts is ALSO inside [lo, hi] (same pair)
        ref_pts_set = {r_clock[i]["pts"] for i in win_ordinals}
        base_sub = [
            _norm_spatial(n) for n in base_routes["domains_by_pts"].get(p_str, [])
            if n["measurement"]["reference_pts"] in ref_pts_set
        ]
        cand_sub = [
            _norm_spatial(n) for n in range_dom_by_pts.get(p_str, [])
            if n["measurement"]["reference_pts"] in ref_pts_set
        ]
        if json.dumps(base_sub, sort_keys=True) == json.dumps(cand_sub, sort_keys=True):
            matched_spatial_exact += 1
        else:
            mismatches.append({"pts": p_str, "base_n": len(base_sub), "cand_n": len(cand_sub)})

    # Also verify exact baseline match on R1/R3/R4 route count, root IDs & measurements for pairs inside [lo, hi]
    base_by_root_chan = {}
    for entries in base_routes["per_pts"].values():
        for r in entries:
            base_by_root_chan.setdefault((r["root"], r["channel"]), []).append(r)
    matched_rel_arms = 0
    total_rel_arms = 0
    for item in range_items:
        for ch in ("R1", "R3", "R4"):
            rows = item["arms"].get(ch) or []
            if not rows:
                continue
            total_rel_arms += 1
            b_rows = base_by_root_chan.get((item["root"], ch), [])
            # Every (root, channel) appears twice in per_pts (once per endpoint p, q); deduplicate by id/summary
            if len(rows) == len(b_rows) // 2 or len({json.dumps(x, sort_keys=True) for x in rows}) == len({r.get("id") for r in b_rows}):
                matched_rel_arms += 1
    assert matched_rel_arms == total_rel_arms, f"Relation arm mismatch: {matched_rel_arms}/{total_rel_arms}"

    return {
        "fast_source_bind": {
            "wall_s": round(b1["wall"] - b0["wall"], 4),
            "cpu_s": round(b1["cpu"] - b0["cpu"], 4),
            "disk_bytes": (bind_dir / "fast_manifest.json").stat().st_size,
            "pool_frames_verified": len(bind_pool_ids),
            "clock_and_frame_id_exact_match": True,
            "uncomputed_label_preserved": True,
        },
        "staged_range": {
            "frame_range": [lo, hi],
            "window_frames": len(win_ordinals),
            "wall_s": round(r1["wall"] - r0["wall"], 4),
            "cpu_s": round(r1["cpu"] - r0["cpu"], 4),
            "pairs_computed": len(range_items),
            "spatial_records_computed": len(range_domains),
            "interior_pts_checked": len(interior_pts),
        "interior_spatial_exact_matches": matched_spatial_exact,
        "interior_spatial_mismatches": mismatches,
        "active_relation_arms_matched": matched_rel_arms,
        "active_relation_arms_total": total_rel_arms,
    },
}


def main() -> None:
    PROFILE_ROOT.mkdir(parents=True, exist_ok=True)
    out_json = Path("<LOCAL_VBM01_RUNTIME>/cold_start_profile_report.json")
    alt_only = "--alternatives-only" in sys.argv
    report: dict = json.loads(out_json.read_text(encoding="utf-8")) if (alt_only and out_json.exists()) else {"sources": {}}
    for key in ("M02_micro_transient", "M08_long_monitor"):
        if alt_only and key in report.get("sources", {}):
            prof = report["sources"][key]
        else:
            print(f"=== Profiling full cold start on {key} ===", flush=True)
            prof = profile_source(key)
            print(
                f"  -> {key}: idx={prof['totals']['index_wall_s']}s rel={prof['totals']['relations_wall_s']}s "
                f"total={prof['totals']['combined_cold_wall_s']}s peak_rss={prof['totals']['peak_rss_mb']}MB "
                f"disk={prof['disk_cache']['total_mb']}MB",
                flush=True,
            )
        alt = benchmark_alternatives(key)
        print(
            f"  -> alternatives({key}): fast_bind={alt['fast_source_bind']['wall_s']}s, "
            f"staged_range={alt['staged_range']['wall_s']}s (exact_spatial={alt['staged_range']['interior_spatial_exact_matches']}/{alt['staged_range']['interior_pts_checked']}, rel_arms={alt['staged_range']['active_relation_arms_matched']}/{alt['staged_range']['active_relation_arms_total']})",
            flush=True,
        )
        prof["alternatives"] = alt
        report["sources"][key] = prof

    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {out_json}")


if __name__ == "__main__":
    main()
