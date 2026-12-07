"""Head-to-head deterministic CP02 vs SO-02 corpus parity, cache recovery, and performance benchmark.

Zero paid model calls. Executes real CP02 (`visureach-so01` + `cr08-venv`) and SO-02
(`visureach-so02` + `so02-venv`) side-by-side through the real Node plugin + Python runtime on
corpus sources T02 (M01), T06 (M05 pan), T07a (M06), and T05 (M04 multi-relation cross-window).
"""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(r"bm01")
MANIFEST = json.loads((ROOT / "TASK_MANIFEST.json").read_text(encoding="utf-8"))

CP02_PLUGIN = Path(r"<LOCAL_VBM01_RUNTIME>/install\visureach-so01\node_modules\@local\dsh-video-observer\index.js")
CP02_PYTHON = r"<LOCAL_VBM01_RUNTIME>/cr08-venv\Scripts\python.exe"

SO02_PLUGIN = Path(r"<LOCAL_VBM01_RUNTIME>/install\visureach-so02\node_modules\@local\dsh-video-observer\index.js")
SO02_PYTHON = r"<LOCAL_VBM01_RUNTIME>/so02-venv\Scripts\python.exe"

OUT_JSON = ROOT / "evaluations" / "so02_cp02_head_to_head_benchmark.json"


def force_rmtree(path: Path) -> None:
    def _clear_ro(func, target, _exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=_clear_ro)


def dir_stats(path: Path) -> dict:
    if not path.exists():
        return {"files": 0, "bytes": 0}
    files = 0
    total_bytes = 0
    for root, _, fnames in os.walk(path):
        for fn in fnames:
            files += 1
            total_bytes += (Path(root) / fn).stat().st_size
    return {"files": files, "bytes": total_bytes}


def run_node_query(plugin_entry: Path, python_exe: str, cache_dir: Path, video_path: str, queries: list[dict], *, measure_script_dir: Path) -> dict:
    """Invoke the real VisuReach Cordis plugin (`apply`) in-process in Node with CPU/RSS instrumentation."""
    runner_js = measure_script_dir / "bench_driver.mjs"
    runner_js.write_text(
        f"""
import {{ apply }} from {json.dumps(plugin_entry.as_uri())};
import {{ readFileSync }} from 'node:fs';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const registered = new Map();
const services = {{
  llm: {{ resolveModelInfo: async () => ({{ inputModalities: ['image'] }}) }},
  attachments: {{ saveImage: async ({{ data, mediaType }}) => ({{ attachmentId: 'mock', mediaType, width: data.readUInt32BE(16), height: data.readUInt32BE(20), bytes: data.length }}) }},
}};
const session = {{ id: 'bench-session-1', requestHeader: () => ({{ config: {{ provider: 'bench', model: 'bench' }} }}) }};
const agent = {{ id: 'bench-agent', session, meta: {{ cwd: cfg.workDir }}, ctx: {{ tools: {{ register: (t) => {{ registered.set(t.name, t); return () => registered.delete(t.name); }} }} }} }};
const ctx = {{
  effect: (fn) => fn(),
  tools: {{
    register: (t) => {{ registered.set(t.name, t); return () => registered.delete(t.name); }},
  }},
  get: (k) => services[k],
}};
apply(ctx, {{
  cacheDir: cfg.cacheDir,
  pythonPath: cfg.pythonPath,
  frameLimit: 0,
  ic01: true,
  fullSourceIndex: true,
  demandScope: 'scope',
  sampleFps: 5,
  purposeGate: true,
  disclosureMode: 'static',
  supportsDynamicRegistration: false,
  experimentCondition: 'C',
}});

const exec = {{ agent, signal: new AbortController().signal }};
const callTool = async (name, args) => {{
  const t0 = performance.now();
  const res = await registered.get(name).execute(args, exec);
  const dt_ms = performance.now() - t0;
  return {{ dt_ms, res }};
}};

const out = {{}};
out.open = await callTool('video_open', {{ path: cfg.video }});
out.steps = [];
for (const q of cfg.queries) {{
  const {{ dt_ms, res }} = await callTool(q.tool, q.args);
  out.steps.push({{ label: q.label, tool: q.tool, args: q.args, wall_s: Number((dt_ms / 1000).toFixed(4)), result: res }});
}}
process.stdout.write(JSON.stringify(out));
""",
        encoding="utf-8",
    )
    cfg_path = measure_script_dir / "bench_cfg.json"
    work_dir = measure_script_dir / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(
        json.dumps({"cacheDir": str(cache_dir), "pythonPath": python_exe, "video": video_path, "workDir": str(work_dir), "queries": queries}),
        encoding="utf-8",
    )
    # Run under fresh Python wrapper measuring child-tree CPU + Peak Working Set via Win32 / psutil-free ctypes!
    harness = r"""
import ctypes, ctypes.wintypes as wt, json, subprocess, sys, time
class IO_COUNTERS(ctypes.Structure):
    _fields_ = [("ReadOperationCount", ctypes.c_uint64), ("WriteOperationCount", ctypes.c_uint64), ("OtherOperationCount", ctypes.c_uint64),
                ("ReadTransferCount", ctypes.c_uint64), ("WriteTransferCount", ctypes.c_uint64), ("OtherTransferCount", ctypes.c_uint64)]
class JOBOBJECT_BASIC_ACCOUNTING_INFORMATION(ctypes.Structure):
    _fields_ = [("TotalUserTime", ctypes.c_int64), ("TotalKernelTime", ctypes.c_int64), ("ThisPeriodTotalUserTime", ctypes.c_int64),
                ("ThisPeriodTotalKernelTime", ctypes.c_int64), ("TotalPageFaultCount", ctypes.c_uint32), ("TotalProcesses", ctypes.c_uint32),
                ("ActiveProcesses", ctypes.c_uint32), ("TotalTerminatedProcesses", ctypes.c_uint32)]
class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", ctypes.c_byte * 64), ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

k32 = ctypes.windll.kernel32
job = k32.CreateJobObjectW(None, None)
t0 = time.perf_counter()
proc = subprocess.Popen(["node", sys.argv[1], sys.argv[2]], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
h = k32.OpenProcess(0x1F0FFF, False, proc.pid)
k32.AssignProcessToJobObject(job, h)
out, err = proc.communicate()
wall_s = time.perf_counter() - t0
acct = JOBOBJECT_BASIC_ACCOUNTING_INFORMATION()
ext = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
k32.QueryInformationJobObject(job, 1, ctypes.byref(acct), ctypes.sizeof(acct), None)
k32.QueryInformationJobObject(job, 9, ctypes.byref(ext), ctypes.sizeof(ext), None)
k32.CloseHandle(h)
k32.CloseHandle(job)
if proc.returncode != 0:
    raise RuntimeError(f"Node bench failed rc={proc.returncode}: {err.decode('utf-8', 'replace')}")
payload = json.loads(out.decode("utf-8"))
payload["host_metrics"] = {
    "total_wall_s": round(wall_s, 4),
    "job_user_cpu_s": round(acct.TotalUserTime / 1e7, 4),
    "job_kernel_cpu_s": round(acct.TotalKernelTime / 1e7, 4),
    "job_total_cpu_s": round((acct.TotalUserTime + acct.TotalKernelTime) / 1e7, 4),
    "job_total_processes": acct.TotalProcesses,
    "peak_job_memory_mb": round(ext.PeakJobMemoryUsed / (1024 * 1024), 3),
    "peak_process_memory_mb": round(ext.PeakProcessMemoryUsed / (1024 * 1024), 3),
}
print(json.dumps(payload))
"""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cp = subprocess.run([SO02_PYTHON, "-B", "-c", harness, str(runner_js), str(cfg_path)], capture_output=True, text=True, check=True, env=env)
    return json.loads(cp.stdout)


def extract_routes_signature(cache_dir: Path) -> dict | None:
    routes_files = sorted(cache_dir.glob("observer-index-v5/*/requests/*/routes.json"))
    if not routes_files:
        return None
    doc = json.loads(routes_files[0].read_text(encoding="utf-8"))
    by_chan = Counter()
    unique_ids = set()
    for rows in doc.get("per_pts", {}).values():
        for r in rows:
            if r["id"] not in unique_ids:
                unique_ids.add(r["id"])
                by_chan[r["channel"]] += 1
    return {"routes_by_channel": dict(by_chan), "unique_routes": len(unique_ids), "evolution": len(doc.get("evolution", [])), "domains": sum(len(v) for v in doc.get("domains_by_pts", {}).values())}


def run_benchmark() -> dict:
    bench_root = Path(r"<LOCAL_VBM01_RUNTIME>/so02_bench")
    force_rmtree(bench_root)
    bench_root.mkdir(parents=True, exist_ok=True)

    sources = {
        "T02": MANIFEST["sources"]["M01_static_board"]["file"],
        "T06": MANIFEST["sources"]["M05_camera_pan_local"]["file"],
        "T07a": MANIFEST["sources"]["M06_same_endpoints_a"]["file"],
        "T05": MANIFEST["sources"]["M04_multi_relation"]["file"],
    }

    report: dict = {"sources": sources, "head_to_head": {}, "corpus_spatial_parity": {}, "cache_recovery": {}}

    # 1. T02 Head-to-Head Exact Live Call Reproduction (Cold -> Warm -> Overlapping -> Full No-ROI)
    # Queries mimicking exact T02 call: start=0, end=24, roi=[630,60,290,150], intent="change_screen", relations=["R0","R1","R3","R4"]
    t02_queries_full_rels = [
        {"label": "cold_t02_exact_d2_r0_r1_r3_r4", "tool": "observation_query", "args": {"goal": "T02 corner LED switch", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "relations": ["R0", "R1", "R3", "R4"], "page_size": 24}},
        {"label": "warm_t02_exact_repeat", "tool": "observation_query", "args": {"goal": "T02 corner LED switch", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "relations": ["R0", "R1", "R3", "R4"], "page_size": 24}},
        {"label": "overlap_t02_shifted_roi", "tool": "observation_query", "args": {"goal": "T02 overlapping corner", "intent": "change_screen", "start": 4, "end": 20, "roi": [660, 70, 240, 130], "relations": ["R0", "R1", "R3", "R4"], "page_size": 24}},
        {"label": "full_no_roi_global", "tool": "observation_query", "args": {"goal": "T02 global full-frame", "intent": "change_screen", "start": 0, "end": 24, "relations": ["R0", "R1", "R3", "R4"], "page_size": 24}},
    ]
    for arm_name, plugin_p, py_p in [("CP02", CP02_PLUGIN, CP02_PYTHON), ("SO02", SO02_PLUGIN, SO02_PYTHON)]:
        print(f"Running T02 sequence on {arm_name}...", flush=True)
        drv = bench_root / f"t02_{arm_name}_drv"
        drv.mkdir(parents=True, exist_ok=True)
        cache_p = bench_root / f"t02_{arm_name}_cache"
        res = run_node_query(plugin_p, py_p, cache_p, sources["T02"], t02_queries_full_rels, measure_script_dir=drv)
        steps_summary = []
        for st in res["steps"]:
            r = st["result"]
            steps_summary.append({
                "label": st["label"],
                "wall_s": st["wall_s"],
                "demand_cache_hit": r["computed_scope"].get("demand_cache_hit"),
                "candidates_total": r["candidates"]["total_matching"],
                "candidate_pts": [c["pts"] for c in r["candidates"]["items"]],
                "computed_dimensions": r["computed_scope"].get("computed_dimensions"),
                "computed_relations": r["computed_scope"].get("computed_relations"),
                "ranking_scope": r["computed_scope"].get("ranking_scope"),
                "relation_spatial_scope": r["computed_scope"].get("relation_spatial_scope"),
                "demand_coverage": r["computed_scope"].get("demand_coverage"),
            })
        report["head_to_head"][f"T02_{arm_name}"] = {
            "host_metrics": res["host_metrics"],
            "cache_stats": dir_stats(cache_p),
            "steps": steps_summary,
        }
        print(f"  {arm_name} total={res['host_metrics']['total_wall_s']}s peak_mem={res['host_metrics']['peak_job_memory_mb']}MB", flush=True)

    # Also measure SO-02 natural demand-routed ROI D2-only (when Agent omits unnecessary relations!)
    print("Running SO02 natural D2-only ROI sequence on T02...", flush=True)
    drv_d2 = bench_root / "t02_SO02_d2only_drv"
    drv_d2.mkdir(parents=True, exist_ok=True)
    cache_d2 = bench_root / "t02_SO02_d2only_cache"
    res_d2 = run_node_query(
        SO02_PLUGIN, SO02_PYTHON, cache_d2, sources["T02"],
        [
            {"label": "cold_t02_roi_d2_only", "tool": "observation_query", "args": {"goal": "T02 corner LED switch", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "page_size": 24}},
            {"label": "warm_t02_roi_d2_only", "tool": "observation_query", "args": {"goal": "T02 corner LED switch", "intent": "change_screen", "start": 0, "end": 24, "roi": [630, 60, 290, 150], "page_size": 24}},
            {"label": "overlap_t02_roi_d2_only", "tool": "observation_query", "args": {"goal": "T02 shifted ROI", "intent": "change_screen", "start": 0, "end": 24, "roi": [660, 70, 240, 130], "page_size": 24}},
        ],
        measure_script_dir=drv_d2,
    )
    report["head_to_head"]["T02_SO02_D2_only"] = {
        "host_metrics": res_d2["host_metrics"],
        "cache_stats": dir_stats(cache_d2),
        "steps": [
            {
                "label": st["label"],
                "wall_s": st["wall_s"],
                "candidates_total": st["result"]["candidates"]["total_matching"],
                "candidate_pts": [c["pts"] for c in st["result"]["candidates"]["items"]],
                "demand_coverage": st["result"]["computed_scope"].get("demand_coverage"),
            }
            for st in res_d2["steps"]
        ],
    }

    # 2. Corpus Spatial Parity + Performance: T06 (Pan), T07a (Static Lamp Neg), T05 (Multi-Relation Cross-Window 32s!)
    corpus_cases = [
        ("T06_pan", sources["T06"], {"start": 0, "end": 30, "roi": [920, 420, 200, 180], "page_size": 24}),
        ("T07a_lamp_neg", sources["T07a"], {"start": 0, "end": 20, "roi": [860, 220, 180, 190], "page_size": 24}),
        ("T05_cross_window_rels", sources["T05"], {"start": 26, "end": 32, "roi": [160, 160, 560, 340], "relations": ["R0", "R1", "R3", "R4", "E"], "page_size": 24}),
    ]
    for case_name, vid, qargs in corpus_cases:
        print(f"Running parity/perf on {case_name}...", flush=True)
        case_out = {}
        for arm_name, plugin_p, py_p in [("CP02", CP02_PLUGIN, CP02_PYTHON), ("SO02_global_filtered", SO02_PLUGIN, SO02_PYTHON), ("SO02_roi_local", SO02_PLUGIN, SO02_PYTHON)]:
            drv = bench_root / f"{case_name}_{arm_name}_drv"
            drv.mkdir(parents=True, exist_ok=True)
            cdir = bench_root / f"{case_name}_{arm_name}_cache"
            args = dict(qargs)
            if arm_name == "SO02_global_filtered":
                args["ranking_scope"] = "global_filtered"
            elif arm_name == "SO02_roi_local":
                args["ranking_scope"] = "roi_local"
            res = run_node_query(plugin_p, py_p, cdir, vid, [{"label": case_name, "tool": "observation_query", "args": args}], measure_script_dir=drv)
            st = res["steps"][0]["result"]
            case_out[arm_name] = {
                "wall_s": res["steps"][0]["wall_s"],
                "host_metrics": res["host_metrics"],
                "cache_stats": dir_stats(cdir),
                "candidates_total": st["candidates"]["total_matching"],
                "candidate_pts": [c["pts"] for c in st["candidates"]["items"]],
                "ranking_scope": st["computed_scope"].get("ranking_scope"),
                "parity_with_global_filtered": st["computed_scope"].get("parity_with_global_filtered"),
                "relation_candidates": st.get("relation_candidates"),
                "routes_summary": extract_routes_signature(cdir),
            }
        # Strict check: CP02 == SO02_global_filtered candidates!
        assert case_out["CP02"]["candidates_total"] == case_out["SO02_global_filtered"]["candidates_total"], f"{case_name} global_filtered count mismatch!"
        assert case_out["CP02"]["candidate_pts"] == case_out["SO02_global_filtered"]["candidate_pts"], f"{case_name} global_filtered pts mismatch!"
        if case_out["CP02"]["routes_summary"]:
            assert case_out["CP02"]["routes_summary"] == case_out["SO02_global_filtered"]["routes_summary"], f"{case_name} routes summary mismatch!"
        report["corpus_spatial_parity"][case_name] = case_out

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {OUT_JSON}")
    return report


if __name__ == "__main__":
    run_benchmark()
