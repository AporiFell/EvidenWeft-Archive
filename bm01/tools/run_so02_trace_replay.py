"""Complete product offline replay of 5 SO-01 traces + historical T08 long video trace on CP02 vs SO-02.

Zero paid model calls. Executes real DSH SDK hosts sequentially inside Win32 Job Objects to measure
CPU, peak job memory, cache file/byte footprints, first-original-frame latency, and evidence parity.
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import stat
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm01_runner as runner  # noqa: E402

CP02_ENTRY = Path(r"<LOCAL_VBM01_RUNTIME>/install\visureach-so01\node_modules\@local\dsh-video-observer\index.js")
CP02_PYTHON = r"<LOCAL_VBM01_RUNTIME>/cr08-venv\Scripts\python.exe"
SO02_ENTRY = Path(r"<LOCAL_VBM01_RUNTIME>/install\visureach-so02\node_modules\@local\dsh-video-observer\index.js")
SO02_PYTHON = r"<LOCAL_VBM01_RUNTIME>/so02-venv\Scripts\python.exe"

PROBE_SCRIPT = Path(__file__).resolve().parent / "so02_trace_replay_probe.mjs"
OUT_ROOT = Path(os.environ.get("SO02_REPLAY_OUT", "./work/so02_replay"))
REPORT_JSON = Path(__file__).resolve().parent.parent / "evaluations" / "so02" / "so02_trace_replay_comparison.json"

TRACES = [
    ("T02_corner_indicator", Path(r"<LOCAL_VBM01_RUNTIME>/runs_so01\T02_corner_indicator__C\sdk-receipts.jsonl"), "dynamic"),
    ("T12_m01_open_observation", Path(r"<LOCAL_VBM01_RUNTIME>/runs_so01\T12_m01_open_observation__C\sdk-receipts.jsonl"), "dynamic"),
    ("T07a_endpoints_active", Path(r"<LOCAL_VBM01_RUNTIME>/runs_so01\T07a_endpoints_active__C\sdk-receipts.jsonl"), "dynamic"),
    ("T09_real_bottle_flip", Path(r"<LOCAL_VBM01_RUNTIME>/runs_so01\T09_real_bottle_flip__C\sdk-receipts.jsonl"), "dynamic"),
    ("T11_m09_competing_trajectory", Path(r"<LOCAL_VBM01_RUNTIME>/runs_so01\T11_m09_competing_trajectory__C\sdk-receipts.jsonl"), "dynamic"),
    ("T08_long_localization", Path(r"<LOCAL_VBM01_RUNTIME>/runs\T08_long_localization__C\sdk-receipts.jsonl"), "static"),
]


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64), ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64), ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64), ("OtherTransferCount", ctypes.c_uint64),
    ]


class JOBOBJECT_BASIC_ACCOUNTING_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("TotalUserTime", ctypes.c_int64), ("TotalKernelTime", ctypes.c_int64),
        ("ThisPeriodTotalUserTime", ctypes.c_int64), ("ThisPeriodTotalKernelTime", ctypes.c_int64),
        ("TotalPageFaultCount", ctypes.c_uint32), ("TotalProcesses", ctypes.c_uint32),
        ("ActiveProcesses", ctypes.c_uint32), ("TotalTerminatedProcesses", ctypes.c_uint32),
    ]


class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", ctypes.c_byte * 64), ("IoInfo", IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


def force_rmtree(path: Path) -> None:
    def _clear_ro(func, target, _exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=_clear_ro)


def dir_stats(path: Path) -> dict:
    if not path.exists():
        return {"files": 0, "bytes": 0}
    files, total_bytes = 0, 0
    for root, _, fnames in os.walk(path):
        for fn in fnames:
            files += 1
            total_bytes += (Path(root) / fn).stat().st_size
    return {"files": files, "bytes": total_bytes}


def extract_trace_steps(receipts_path: Path) -> list[dict]:
    calls = []
    results = {}
    for line in receipts_path.read_text(encoding="utf-8").splitlines():
        ev = json.loads(line).get("notification", {}).get("params", {}).get("event", {})
        et = ev.get("type")
        if et == "tool/call":
            d = ev["data"]
            calls.append({
                "callId": d["callId"],
                "name": d["name"],
                "arguments": json.loads(d.get("arguments") or "{}"),
            })
        elif et == "tool/result":
            m = ev["data"]["message"]
            cid = m.get("toolCallId")
            texts = [b.get("text", "") for b in m.get("content", []) if b.get("type") == "text"]
            joined = "\n".join(texts)
            ref_m = re.search(r'"result_ref"\s*:\s*"([^"]+)"', joined)
            rev_m = re.search(r'"revision_id"\s*:\s*"([^"]+)"', joined)
            results[cid] = {
                "isError": bool(m.get("isError")),
                "text": joined,
                "result_ref": ref_m.group(1) if ref_m else None,
                "revision_id": rev_m.group(1) if rev_m else None,
            }
    out = []
    for c in calls:
        r = results.get(c["callId"], {})
        out.append({
            "name": c["name"],
            "arguments": c["arguments"],
            "original_isError": r.get("isError", False),
            "original_result_text": r.get("text", ""),
            "original_result_ref": r.get("result_ref"),
            "original_revision_id": r.get("revision_id"),
        })
    return out


def run_one_replay(task_id: str, arm: str, plugin_entry: Path, python_exe: str, trace_steps: list[dict], disclosure: str) -> dict:
    run_dir = OUT_ROOT / f"{task_id}__{arm}"
    force_rmtree(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    cache, home, tmp, work = [run_dir / name for name in ("cache", "data", "tmp", "work")]
    for p in (cache, home, tmp, work):
        p.mkdir(exist_ok=True)

    trace_json = run_dir / "trace_steps.json"
    trace_json.write_text(json.dumps(trace_steps, ensure_ascii=False), encoding="utf-8")
    probe_out = run_dir / "probe_result.json"
    probe_cfg = {
        "task": task_id,
        "arm": arm,
        "tracePath": str(trace_json),
        "out": str(probe_out),
        "work": str(work),
    }

    plugin_cfg = {
        "cacheDir": str(cache),
        "pythonPath": python_exe,
        "frameLimit": 0,
        "ic01": True,
        "fullSourceIndex": True,
        "demandScope": "scope",
        "sampleFps": 5,
        "purposeGate": True,
        "disclosureMode": disclosure,
        "supportsDynamicRegistration": disclosure == "dynamic",
        "experimentCondition": "C",
    }
    rows = [
        {"id": "plan-mode", "disabled": True},
        {"id": "llm-retry", "disabled": True},
        {"id": "attachment-local", "config": {"dshHome": str(home)}},
        {"id": "session-persistence-jsonl", "config": {"root": str(home / "sessions")}},
        {"id": "storage-json", "config": {"root": str(home / "storages")}},
        {"insert": [
            {"id": f"replay-{arm}", "name": plugin_entry.as_uri(), "config": plugin_cfg},
            {"id": "so02-trace-replay-probe", "name": PROBE_SCRIPT.as_uri(), "config": probe_cfg},
        ]},
    ]
    profile = run_dir / "profile.yml"
    profile.write_text(runner.OVERLAY_YML + "\n" + "".join("- " + json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    k32 = ctypes.windll.kernel32
    job = k32.CreateJobObjectW(None, None)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    host = runner.JournalTransport(run_dir, profile, tmp)
    h_proc = k32.OpenProcess(0x1F0FFF, False, host.proc.pid)
    k32.AssignProcessToJobObject(job, h_proc)

    stop = {"kind": "not_started"}
    try:
        host.result(host.send("initialize", runner.ROUTE | {"cwd": str(work)}), 180)
        call = host.send(
            "session/prompt",
            {"sessionId": host.session, "contentBlocks": [{"type": "text", "text": f"SO-02 offline trace replay: {task_id} {arm}"}]},
        )
        deadline = time.monotonic() + 900
        end = None
        while True:
            msg = host.receive(deadline)
            if msg.get("id") == call and "error" in msg:
                raise RuntimeError(str(msg["error"]))
            params = msg.get("params", {})
            if params.get("sessionId") != host.session:
                continue
            if msg.get("method") == "session.event":
                event = params["event"]
                if event["type"] == "turn/end":
                    end = event["data"].get("reason")
            if msg.get("method") == "session.status" and params.get("status") == "idle" and end:
                stop = end
                break
    finally:
        host.close(orderly=True)

    acct = JOBOBJECT_BASIC_ACCOUNTING_INFORMATION()
    ext = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    k32.QueryInformationJobObject(job, 1, ctypes.byref(acct), ctypes.sizeof(acct), None)
    k32.QueryInformationJobObject(job, 9, ctypes.byref(ext), ctypes.sizeof(ext), None)
    k32.CloseHandle(h_proc)
    k32.CloseHandle(job)

    assert probe_out.exists(), f"Missing probe output for {task_id} {arm}: stop={stop}"
    data = json.loads(probe_out.read_text(encoding="utf-8"))
    assert data["paid_model_requests"] == 0, f"Paid request leaked in {task_id} {arm}"
    assert data.get("finish") == "passed", f"Replay failed in {task_id} {arm}: {data.get('error')}"
    data["host_metrics"] = {
        "dsh_total_wall_s": round(time.monotonic() - host.start, 3),
        "job_user_cpu_s": round(acct.TotalUserTime / 1e7, 4),
        "job_kernel_cpu_s": round(acct.TotalKernelTime / 1e7, 4),
        "job_total_cpu_s": round((acct.TotalUserTime + acct.TotalKernelTime) / 1e7, 4),
        "peak_job_memory_mb": round(ext.PeakJobMemoryUsed / (1024 * 1024), 3),
        "peak_process_memory_mb": round(ext.PeakProcessMemoryUsed / (1024 * 1024), 3),
    }
    data["cache_stats"] = dir_stats(cache)
    return data


def main() -> None:
    report = {"policy": {"paid_model_calls": 0, "causal_no_future_lookahead": True}, "traces": {}}
    for task_id, receipts_path, disclosure in TRACES:
        steps = extract_trace_steps(receipts_path)
        print(f"=== Replaying {task_id} ({len(steps)} calls, {disclosure}) ===", flush=True)
        cp02_res = run_one_replay(task_id, "CP02", CP02_ENTRY, CP02_PYTHON, steps, disclosure)
        print(f"  CP02: tool_wall={cp02_res['summary']['total_tool_wall_s']}s first_img={cp02_res['summary']['first_original_frame_wall_s']}s cpu={cp02_res['host_metrics']['job_total_cpu_s']}s mem={cp02_res['host_metrics']['peak_job_memory_mb']}MB files={cp02_res['cache_stats']['files']}", flush=True)
        so02_res = run_one_replay(task_id, "SO02", SO02_ENTRY, SO02_PYTHON, steps, disclosure)
        print(f"  SO02: tool_wall={so02_res['summary']['total_tool_wall_s']}s first_img={so02_res['summary']['first_original_frame_wall_s']}s cpu={so02_res['host_metrics']['job_total_cpu_s']}s mem={so02_res['host_metrics']['peak_job_memory_mb']}MB files={so02_res['cache_stats']['files']}", flush=True)

        # Evidence consistency & local-ranking delta
        oq_deltas = []
        for s_cp, s_so in zip(cp02_res["steps"], so02_res["steps"]):
            if "observation_query" in s_cp and "observation_query" in s_so:
                oq_deltas.append({
                    "idx": s_cp["idx"],
                    "cp_wall_s": s_cp["wall_s"],
                    "so_wall_s": s_so["wall_s"],
                    "cp_candidates": s_cp["observation_query"]["candidates_total"],
                    "so_candidates": s_so["observation_query"]["candidates_total"],
                    "so_ranking_scope": s_so["observation_query"]["ranking_scope"],
                    "so_parity_with_global_filtered": s_so["observation_query"]["parity_with_global_filtered"],
                    "cp_pts_sample": s_cp["observation_query"]["candidate_pts"][:12],
                    "so_pts_sample": s_so["observation_query"]["candidate_pts"][:12],
                })
        report["traces"][task_id] = {
            "source_receipts": str(receipts_path),
            "CP02": cp02_res,
            "SO02": so02_res,
            "evidence_delivery_same_count": cp02_res["summary"]["total_tool_images"] == so02_res["summary"]["total_tool_images"],
            "observation_query_deltas": oq_deltas,
        }

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {REPORT_JSON}")


if __name__ == "__main__":
    main()
