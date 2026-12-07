"""SO-02 §1 Supplementary Performance Semantics Decomposition & CP02 Global Cache Audit."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_so02_parity_and_perf as bench  # noqa: E402

OUT_JSON = bench.ROOT / "evaluations" / "so02_semantic_decomposition_and_cache_audit.json"


def main() -> None:
    root = Path(r"<LOCAL_VBM01_RUNTIME>/so02_sem_decomp")
    bench.force_rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    t02_vid = bench.MANIFEST["sources"]["M01_static_board"]["file"]

    out: dict = {"t02_isolated_cold_comparison": {}, "cp02_cache_audit": {}}

    # 1. Isolated single-query cold comparisons across ALL 5 modes on T02
    cases = [
        ("CP02_full_reqs", bench.CP02_PLUGIN, bench.CP02_PYTHON, {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "relations": ["R0", "R1", "R3", "R4"], "page_size": 24}),
        ("SO02_global_filtered_full_reqs", bench.SO02_PLUGIN, bench.SO02_PYTHON, {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "relations": ["R0", "R1", "R3", "R4"], "ranking_scope": "global_filtered", "page_size": 24}),
        ("SO02_roi_local_full_reqs", bench.SO02_PLUGIN, bench.SO02_PYTHON, {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "relations": ["R0", "R1", "R3", "R4"], "ranking_scope": "roi_local", "page_size": 24}),
        ("CP02_d2_only", bench.CP02_PLUGIN, bench.CP02_PYTHON, {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "page_size": 24}),
        ("SO02_global_filtered_d2_only", bench.SO02_PLUGIN, bench.SO02_PYTHON, {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "ranking_scope": "global_filtered", "page_size": 24}),
        ("SO02_roi_local_d2_only", bench.SO02_PLUGIN, bench.SO02_PYTHON, {"goal": "T02", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "ranking_scope": "roi_local", "page_size": 24}),
    ]
    for name, plugin, py, qargs in cases:
        drv = root / f"case_{name}_drv"
        drv.mkdir(parents=True, exist_ok=True)
        cdir = root / f"case_{name}_cache"
        res = bench.run_node_query(plugin, py, cdir, t02_vid, [{"label": name, "tool": "observation_query", "args": qargs}], measure_script_dir=drv)
        st = res["steps"][0]
        r = st["result"]
        out["t02_isolated_cold_comparison"][name] = {
            "step_wall_s": st["wall_s"],
            "host_metrics": res["host_metrics"],
            "cache_stats": bench.dir_stats(cdir),
            "ranking_scope": r["computed_scope"].get("ranking_scope"),
            "parity_with_global_filtered": r["computed_scope"].get("parity_with_global_filtered"),
            "computed_dimensions": r["computed_scope"].get("computed_dimensions"),
            "computed_relations": r["computed_scope"].get("computed_relations"),
            "candidates_total": r["candidates"]["total_matching"],
            "candidate_pts": [c["pts"] for c in r["candidates"]["items"]],
            "demand_coverage": r["computed_scope"].get("demand_coverage"),
        }
        print(f"  {name}: step={st['wall_s']}s cpu={res['host_metrics']['job_total_cpu_s']}s mem={res['host_metrics']['peak_job_memory_mb']}MB files={out['t02_isolated_cold_comparison'][name]['cache_stats']['files']}", flush=True)

    # 2. CP02 vs SO02 Global/Cross-ROI Cache Hit Rationality Audit
    # Scenario A: Step 1 asks ROI_1=[630,60,290,150]; Step 2 asks NO ROI (global); Step 3 asks ROI_2=[100,400,200,150] (different ROI!)
    audit_qs = [
        {"label": "step1_roi1", "tool": "observation_query", "args": {"goal": "ROI 1", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "page_size": 24}},
        {"label": "step2_no_roi_global", "tool": "observation_query", "args": {"goal": "Global no ROI", "start": 0, "end": 24, "page_size": 24}},
        {"label": "step3_roi2_diff", "tool": "observation_query", "args": {"goal": "ROI 2", "start": 0, "end": 24, "roi": [100, 400, 200, 150], "page_size": 24}},
    ]
    for arm, plugin, py, extra_args in [
        ("CP02", bench.CP02_PLUGIN, bench.CP02_PYTHON, {}),
        ("SO02_roi_local_then_global", bench.SO02_PLUGIN, bench.SO02_PYTHON, {}),
        ("SO02_global_filtered", bench.SO02_PLUGIN, bench.SO02_PYTHON, {"ranking_scope": "global_filtered"}),
    ]:
        drv = root / f"audit_{arm}_drv"
        drv.mkdir(parents=True, exist_ok=True)
        cdir = root / f"audit_{arm}_cache"
        qs = [{"label": q["label"], "tool": q["tool"], "args": ({**q["args"], **extra_args} if "roi" in q["args"] else dict(q["args"]))} for q in audit_qs]
        res = bench.run_node_query(plugin, py, cdir, t02_vid, qs, measure_script_dir=drv)
        req_dirs = sorted(cdir.glob("observer-index-v5/*/requests/*"))
        out["cp02_cache_audit"][arm] = {
            "request_folder_count": len(req_dirs),
            "steps": [
                {
                    "label": s["label"],
                    "wall_s": s["wall_s"],
                    "demand_cache_hit": s["result"]["computed_scope"].get("demand_cache_hit"),
                    "ranking_scope": s["result"]["computed_scope"].get("ranking_scope"),
                    "roi_native_xywh": s["result"]["computed_scope"].get("roi_native_xywh"),
                    "candidates_total": s["result"]["candidates"]["total_matching"],
                    "outside_roi_filtered_count": s["result"]["candidates"]["outside_roi_filtered_count"],
                }
                for s in res["steps"]
            ],
        }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
