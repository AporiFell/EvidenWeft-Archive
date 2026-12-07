"""Standalone cold single-query metrics (CP02 vs SO02), active-relation T05 [0..32s] parity, and real-corpus recovery."""
from __future__ import annotations

import gzip
import json
import sys
import zlib
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_so02_parity_and_perf as bench  # noqa: E402
from evidenweft_runtime import compute_relations, resolve_visureach_runtime  # noqa: E402
from evidenweft_runtime.demand import bind_source, write_json  # noqa: E402
import evidenweft_runtime.relations as rel_mod  # noqa: E402

OUT_JSON = bench.ROOT / "evaluations" / "so02_extra_verification.json"


def main() -> None:
    root = Path(r"<LOCAL_VBM01_RUNTIME>/so02_extra")
    bench.force_rmtree(root)
    root.mkdir(parents=True, exist_ok=True)

    t02_vid = bench.MANIFEST["sources"]["M01_static_board"]["file"]
    t05_vid = bench.MANIFEST["sources"]["M04_multi_relation"]["file"]

    out: dict = {"isolated_cold_t02": {}, "t05_full_active_parity": {}, "corpus_recovery": {}}

    # 1. Isolated single cold query metrics for T02 (CP02 vs SO02 vs SO02_D2_only)
    t02_full_q = [{"label": "cold_t02", "tool": "observation_query", "args": {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "relations": ["R0", "R1", "R3", "R4"], "page_size": 24}}]
    t02_d2_q = [{"label": "cold_t02_d2", "tool": "observation_query", "args": {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "page_size": 24}}]

    for name, plugin, py, q in [
        ("CP02", bench.CP02_PLUGIN, bench.CP02_PYTHON, t02_full_q),
        ("SO02", bench.SO02_PLUGIN, bench.SO02_PYTHON, t02_full_q),
        ("SO02_D2_only", bench.SO02_PLUGIN, bench.SO02_PYTHON, t02_d2_q),
    ]:
        drv = root / f"iso_{name}_drv"
        drv.mkdir(parents=True, exist_ok=True)
        cdir = root / f"iso_{name}_cache"
        res = bench.run_node_query(plugin, py, cdir, t02_vid, q, measure_script_dir=drv)
        out["isolated_cold_t02"][name] = {
            "step_wall_s": res["steps"][0]["wall_s"],
            "host_metrics": res["host_metrics"],
            "cache_stats": bench.dir_stats(cdir),
            "computed_relations": res["steps"][0]["result"]["computed_scope"].get("computed_relations"),
            "candidates_total": res["steps"][0]["result"]["candidates"]["total_matching"],
        }
        print(f"Isolated {name}: step_wall={res['steps'][0]['wall_s']}s cpu={res['host_metrics']['job_total_cpu_s']}s mem={res['host_metrics']['peak_job_memory_mb']}MB files={out['isolated_cold_t02'][name]['cache_stats']['files']}", flush=True)

    # 2. T05 [4..18s] active relation + evolution parity (R0, R1, R3, R4, E all non-empty!)
    t05_q = [{"label": "t05_active", "tool": "observation_query", "args": {"goal": "Track active object interactions and evolution", "start": 4, "end": 18, "roi": [160, 160, 560, 340], "relations": ["R0", "R1", "R3", "R4", "E"], "ranking_scope": "global_filtered", "page_size": 24}}]
    t05_caches = {}
    for name, plugin, py in [("CP02", bench.CP02_PLUGIN, bench.CP02_PYTHON), ("SO02", bench.SO02_PLUGIN, bench.SO02_PYTHON)]:
        drv = root / f"t05_{name}_drv"
        drv.mkdir(parents=True, exist_ok=True)
        cdir = root / f"t05_{name}_cache"
        res = bench.run_node_query(plugin, py, cdir, t05_vid, t05_q, measure_script_dir=drv)
        t05_caches[name] = cdir
        out["t05_full_active_parity"][name] = {
            "step_wall_s": res["steps"][0]["wall_s"],
            "host_metrics": res["host_metrics"],
            "cache_stats": bench.dir_stats(cdir),
            "routes_summary": bench.extract_routes_signature(cdir),
            "candidates_total": res["steps"][0]["result"]["candidates"]["total_matching"],
        }
        print(f"T05 active {name}: step_wall={res['steps'][0]['wall_s']}s routes={out['t05_full_active_parity'][name]['routes_summary']}", flush=True)

    cp_req = sorted(t05_caches["CP02"].glob("observer-index-v5/*/requests/*/complete.json"))[0].parent
    so_req = sorted(t05_caches["SO02"].glob("observer-index-v5/*/requests/*/complete.json"))[0].parent
    cp_routes = json.loads((cp_req / "routes.json").read_text(encoding="utf-8"))
    so_routes = json.loads((so_req / "routes.json").read_text(encoding="utf-8"))
    with gzip.open(cp_req / "measurements.json.gz", "rt", encoding="utf-8") as f:
        cp_meas = json.load(f)
    with gzip.open(so_req / "measurements.json.gz", "rt", encoding="utf-8") as f:
        so_meas = json.load(f)
    norm_c = lambda comps: [(c["pts"], c["root"], c["modes"], c["source_frame_ids"], c["arms"], c.get("R0"), c.get("reference")) for c in comps]
    parity_checks = {
        "routes_per_pts_exact_eq": cp_routes["per_pts"] == so_routes["per_pts"],
        "routes_evolution_exact_eq": cp_routes["evolution"] == so_routes["evolution"],
        "measurements_exact_eq": norm_c(cp_meas["comparisons"]) == norm_c(so_meas["comparisons"]),
        "measurements_evolution_exact_eq": cp_meas["evolution"] == so_meas["evolution"],
        "cp_rows": json.loads((cp_req / "relations-receipt.json").read_text())["rows"],
        "so_rows": json.loads((so_req / "relations-receipt.json").read_text())["rows"],
        "cp_stage_counts": json.loads((cp_req / "relations-receipt.json").read_text())["stage_counts"],
        "so_stage_counts": json.loads((so_req / "relations-receipt.json").read_text())["stage_counts"],
    }
    assert all(v for k, v in parity_checks.items() if k.endswith("_exact_eq")), f"T05 parity failure: {parity_checks}"
    out["t05_full_active_parity"]["parity_checks"] = parity_checks

    # 3. Real corpus (T02) mid-compute interruption + bundle corruption recovery
    rt = resolve_visureach_runtime(r"<VISUREACH_REPO>/video_observer_offline060")
    stream, clock, pool = bind_source(t02_vid)
    rec_cache = root / "t02_recovery_cache"
    rec_out = root / "t02_recovery_out"
    write_json(rec_out / "manifest.json", {"video_sha256": stream["sha256"], "time_base": stream["time_base"], "pool": pool})
    orig_tracks = rel_mod.source_tracks
    cnt = {"n": 0}

    def fail_at_500(*args, **kwargs):
        cnt["n"] += 1
        if cnt["n"] == 500:
            raise RuntimeError("Simulated mid-compute power loss at pair 500")
        return orig_tracks(*args, **kwargs)

    interrupted = False
    with patch.object(rel_mod, "source_tracks", fail_at_500):
        try:
            compute_relations(t02_vid, rec_out, runtime_root=rt, source_binding=(stream, clock), bounds_pts=[0, 24000], enabled=("R0", "R1", "R3", "R4"), root_cache=rec_cache)
        except RuntimeError:
            interrupted = True
    assert interrupted
    win_dir = rec_cache / "windows"
    seg_files = sorted(win_dir.glob("win-0-seg-*.zlib"))
    # At 500 pairs with batch=128, >= 3 segments (384 pairs) MUST survive on disk!
    assert len(seg_files) >= 3, f"Expected >=3 committed segments before pair 500, got {len(seg_files)}"
    # Inject a truncated temp + corrupt one middle segment to test both interruption resume AND corruption quarantine!
    (win_dir / ".win-0.bundle.zlib.pending.crash").write_bytes(b"incomplete")
    seg_to_corrupt = seg_files[1]
    raw_seg = seg_to_corrupt.read_bytes()
    seg_to_corrupt.write_bytes(raw_seg[: len(raw_seg) // 2])
    rec_resumed = compute_relations(t02_vid, rec_out, runtime_root=rt, source_binding=(stream, clock), bounds_pts=[0, 24000], enabled=("R0", "R1", "R3", "R4"), root_cache=rec_cache)
    resumed_routes = json.loads((rec_out / "routes.json").read_text(encoding="utf-8"))
    cp_t02_req = sorted((root / "iso_CP02_cache").glob("observer-index-v5/*/requests/*/complete.json"))[0].parent
    cp_t02_routes = json.loads((cp_t02_req / "routes.json").read_text(encoding="utf-8"))
    out["corpus_recovery"] = {
        "interrupted_at_pair": 500,
        "committed_segments_preserved": len(seg_files),
        "corrupted_segment_name": seg_to_corrupt.name,
        "resumed_stage_counts": rec_resumed["stage_counts"],
        "stale_pending_cleaned": not (win_dir / ".win-0.bundle.zlib.pending.crash").exists(),
        "final_compacted_bundle_exists": (win_dir / "win-0.bundle.zlib").is_file(),
        "recovered_routes_exact_eq_CP02": resumed_routes["per_pts"] == cp_t02_routes["per_pts"],
    }
    assert out["corpus_recovery"]["recovered_routes_exact_eq_CP02"]
    assert rec_resumed["stage_counts"].get("corrupt_cache_segments_discarded") == 1
    assert rec_resumed["stage_counts"].get("tracks_reused", 0) >= 256

    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
