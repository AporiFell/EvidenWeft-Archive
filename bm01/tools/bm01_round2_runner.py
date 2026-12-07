"""VisuReach-BM01 Round 2 Coordinator (CR-08 scope mode + immediate incremental persistence).

Defaults to CR-08 demandScope='scope' (bm01/cr08-integrated@4257d80 + EvidenWeft@3661b42
+ frozen PrediLoom@9e21208) for A/B/C, identical dynamic disclosure for B & C (with
PrediLoom additionally active in C), and unmodified frozen P1 (0.8.3) / P2 (1.4.3).
Refuses paid model runs unless BOTH --run-approved and positive --cap-cny are given.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm01_runner as r1  # noqa: E402
from win_proc_monitor import ProcessTreeMonitor  # noqa: E402
from durable_receipts import ReceiptJournal, read_committed  # noqa: E402
from p224_research.agent import parse_events  # noqa: E402
from plugin_integration_20261124.dsh_compare import native_artifacts  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOCK = json.loads((ROOT / "RELEASE_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((ROOT / "TASK_MANIFEST.json").read_text(encoding="utf-8"))

CR08_VISUREACH_ENTRY = Path(LOCK["release_candidate"]["visureach"]["installed_entry"])
CR08_PYTHON = LOCK["release_candidate"]["prediloom"]["venv"]
PREFLIGHT_PROBE = Path(__file__).resolve().parent / "round2_preflight_probe.mjs"

RUNS_R2_ROOT = Path("<LOCAL_VBM01_RUNTIME>/runs_r2")
PREFLIGHT_ROOT = Path("<LOCAL_VBM01_RUNTIME>/cr08_accept/r2_preflight")
PREFLIGHT_SUMMARY = Path("<LOCAL_VBM01_RUNTIME>/cr08_accept/round2_preflight.json")
R2_SUMMARY_PATH = ROOT / "ROUND2_SUMMARY.json"
RUN_INDEX_PATH = ROOT / "RUN_INDEX.md"


def force_rmtree(path: Path) -> None:
    def _clear_ro(func, target, _exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=_clear_ro)


def build_round2_profile(
    condition: str,
    out: Path,
    probe_script: Path | None = None,
    probe_config: dict | None = None,
) -> tuple[Path, Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    cache, home, tmp, work = [out / name for name in ("cache", "data", "tmp", "work")]
    for p in (cache, home, tmp, work):
        p.mkdir(exist_ok=True)

    rows: list[dict] = [
        {"id": "plan-mode", "disabled": True},
        {"id": "llm-retry", "disabled": True},
        {"id": "attachment-local", "config": {"dshHome": str(home)}},
        {"id": "session-persistence-jsonl", "config": {"root": str(home / "sessions")}},
        {"id": "storage-json", "config": {"root": str(home / "storages")}},
    ]

    insert: list[dict] = []
    if condition in ("A", "B", "C"):
        # B & C share identical dynamic disclosure; A exposes only the 7 time-navigation tools.
        disclosure_mode = "static" if condition == "A" else "dynamic"
        plugin_cfg = {
            "cacheDir": str(cache),
            "pythonPath": CR08_PYTHON,
            "frameLimit": 0,
            "ic01": True,
            "fullSourceIndex": True,
            "demandScope": "scope",
            "sampleFps": 5,
            "purposeGate": True,
            "disclosureMode": disclosure_mode,
            "supportsDynamicRegistration": True,
            "experimentCondition": condition,
        }
        insert.append(
            {
                "id": f"bm01-cr08-visureach-{condition.lower()}",
                "name": CR08_VISUREACH_ENTRY.as_uri(),
                "config": plugin_cfg,
            }
        )
    elif condition == "P1":
        insert.append(
            {
                "id": "bm01-storyboard",
                "name": r1.STORYBOARD_ENTRY.as_uri(),
            }
        )
    elif condition == "P2":
        watch_data = out / "watch-data"
        ocr_models = watch_data / "models" / "ocr"
        ocr_models.mkdir(parents=True, exist_ok=True)
        bundled_ocr = Path("<LOCAL_VBM01_RUNTIME>/watch-venv/Lib/site-packages/rapidocr/models")
        if bundled_ocr.exists():
            for onnx in bundled_ocr.glob("*.onnx"):
                dst = ocr_models / onnx.name
                if not dst.exists():
                    shutil.copy2(onnx, dst)
        insert.append(
            {
                "id": "bm01-watch-skill-mcp",
                "name": r1.DSH_MCP_CLIENT_ENTRY.as_uri(),
                "config": {
                    "serverName": "watch_skill",
                    "transport": "stdio",
                    "command": str(r1.WATCH_SKILL_PYTHON),
                    "args": [
                        "-c",
                        "import scipy.linalg.blas, imagehash, cv2, scenedetect, rapidocr; "
                        "from watch_skill.surfaces.mcp.server import main; main()",
                    ],
                    "toolCallTimeoutMs": 120000,
                    "failOnStartupError": True,
                    "env": {
                        "WATCHSKILL_DATA_DIR": str(watch_data),
                        "WATCHSKILL_SCENE_DESCRIPTIONS": "off",
                        "NO_PROXY": "localhost,127.0.0.1",
                        "no_proxy": "localhost,127.0.0.1",
                        "FASTMCP_CHECK_FOR_UPDATES": "off",
                        "FASTMCP_SHOW_SERVER_BANNER": "false",
                        "HF_HUB_OFFLINE": "1",
                        "FASTEMBED_CACHE_PATH": "<LOCAL_VBM01_RUNTIME>/shared-model-cache\\fastembed",
                    },
                },
            }
        )
    else:
        raise ValueError(f"Unsupported condition: {condition}")

    if probe_script is not None:
        insert.append(
            {
                "id": "bm01-round2-probe",
                "name": probe_script.as_uri(),
                "config": probe_config or {},
            }
        )

    rows.append({"insert": insert})
    profile = out / "profile.yml"
    profile.write_text(
        r1.OVERLAY_YML + "\n" + "".join("- " + json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    return profile, tmp, work


def _dir_bytes(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


def compute_telemetry(
    run_dir: Path,
    events: list[dict],
    rows: list[dict],
    *,
    condition: str | None = None,
    wall_seconds: float | None = None,
    video_duration_s: float | None = None,
    proc_resources: dict | None = None,
) -> dict:
    # 1. Exact per-step model wait vs tool execution vs first image delivery latency from SDK receipt timestamps
    first_image_s: float | None = None
    model_wait_s = 0.0
    tool_exec_s = 0.0
    pending_llm_t: float | None = None
    open_tools: dict[str, tuple[float, str | None]] = {}
    recheck_trace: list[dict] = []
    model_steps = 0
    pub_intermediate_count = 0
    obs_rec_accepted = 0
    errs_is_error = 0
    errs_internal_failed = 0

    for row in rows:
        t = float(row.get("elapsed_seconds") or 0.0)
        notif = row.get("notification") or {}
        if notif.get("method") != "session.event":
            continue
        ev = notif["params"]["event"]
        et = ev.get("type")
        data = ev.get("data") or {}
        if et in ("request/header", "step/start"):
            pending_llm_t = t
        elif et == "assistant/message":
            model_steps += 1
            if pending_llm_t is not None:
                model_wait_s += max(0.0, t - pending_llm_t)
                pending_llm_t = None
            blocks = (data.get("message") or {}).get("content", [])
            if any(b.get("type") == "text" and (b.get("text") or "").strip() for b in blocks):
                pub_intermediate_count += 1
        elif et == "turn/end" and pending_llm_t is not None:
            model_wait_s += max(0.0, t - pending_llm_t)
            pending_llm_t = None
        elif et == "tool/call":
            cid = str(data.get("callId") or len(open_tools))
            tname = data.get("name")
            open_tools[cid] = (t, tname)
            recheck_trace.append({"t_call": t, "tool": tname, "callId": cid})
        elif et == "tool/result":
            msg = data.get("message") or {}
            cid = str(data.get("callId") or msg.get("toolCallId") or "")
            t0, tname = open_tools.pop(cid, (t, None))
            tool_exec_s += max(0.0, t - t0)
            is_err = bool(data.get("error") or msg.get("isError"))
            if is_err:
                errs_is_error += 1
            txt = "".join(b.get("text", "") for b in msg.get("content", []) if b.get("type") == "text")
            if not is_err and '"status":"failed"' in txt.replace(" ", ""):
                errs_internal_failed += 1
            if tname == "observation_record" and not is_err and '"observation_revision"' in txt:
                obs_rec_accepted += 1
            img_blocks = [b for b in msg.get("content", []) if b.get("type") == "image"]
            if img_blocks and first_image_s is None:
                first_image_s = round(t, 3)
            recheck_trace.append(
                {
                    "t_result": t,
                    "callId": cid,
                    "tool": tname,
                    "is_error": is_err,
                    "images": len(img_blocks),
                }
            )

    first_original_s = first_image_s if condition in ("A", "B", "C") else None

    # 2. Actual computation coverage (CR-08 demand receipts + cache/data footprint)
    cache_dir = run_dir / "cache"
    dim_pts: dict[str, set[int]] = {}
    rel_pts: dict[str, set[int]] = {}
    wave_pts: set[int] = set()
    req_receipts = sorted(cache_dir.glob("observer-index-v5/*/requests/*/complete.json"))
    for p in req_receipts:
        pkt = json.loads(p.read_text(encoding="utf-8"))
        if "catalogue" in pkt:
            cov = pkt["catalogue"]["coverage"]
            for d in cov.get("capabilities", []):
                dim_pts.setdefault(d, set()).update(cov.get("output_pts", []))
        if "relations" in pkt:
            cov = pkt["relations"]["coverage"]
            for rc in cov.get("capabilities", []):
                rel_pts.setdefault(rc, set()).update(cov.get("output_pts", []))
        if "wave" in pkt:
            wave_pts.update(pkt["wave"]["coverage"].get("output_pts", []))

    cache_bytes = _dir_bytes(cache_dir)
    watch_bytes = _dir_bytes(run_dir / "watch-data")
    data_bytes = _dir_bytes(run_dir / "data")
    rebuildable_cache_bytes = cache_bytes + watch_bytes
    rtf = round(wall_seconds / video_duration_s, 3) if (wall_seconds is not None and video_duration_s) else None

    return {
        "first_image_delivery_latency_s": first_image_s,
        "first_original_frame_latency_s": first_original_s,
        "model_steps": model_steps,
        "model_wait_seconds": round(model_wait_s, 3),
        "tool_execution_seconds": round(tool_exec_s, 3),
        "rtf": rtf,
        "public_intermediate_count": pub_intermediate_count,
        "observation_record_accepted_count": obs_rec_accepted,
        "tool_errors_is_error": errs_is_error,
        "tool_errors_internal_failed": errs_internal_failed,
        "resources": {
            "cpu_user_seconds": (proc_resources or {}).get("cpu_user_seconds"),
            "cpu_system_seconds": (proc_resources or {}).get("cpu_system_seconds"),
            "cpu_total_seconds": (proc_resources or {}).get("cpu_total_seconds"),
            "peak_rss_mb": (proc_resources or {}).get("peak_rss_mb"),
            "persistent_data_bytes": data_bytes,
            "rebuildable_cache_bytes": rebuildable_cache_bytes,
            "cache_bytes": cache_bytes,
            "watch_data_bytes": watch_bytes,
        },
        "actual_computation_coverage": {
            "request_receipt_count": len(req_receipts),
            "dimensions_computed": {d: len(v) for d, v in sorted(dim_pts.items())},
            "relations_computed": {rc: len(v) for rc, v in sorted(rel_pts.items())},
            "wave_frames_computed": len(wave_pts),
            "cache_bytes": cache_bytes,
            "watch_data_bytes": watch_bytes,
        },
        "autonomous_recheck_trace": recheck_trace,
        "evaluation_slots": {
            "goal_completion": None,
            "verified_true_facts": [],
            "refuted_claims": [],
            "overclaimed_assertions": [],
            "unconfirmed_or_unknowns": [],
            "attribution": None,
        },
    }


def summarize_round2_dir(run_dir: Path) -> dict:
    res = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    rows, tail = read_committed(run_dir / "sdk-receipts.jsonl")
    assert not tail, f"Corrupt journal tail in {run_dir}"
    events = [r["notification"]["params"]["event"] for r in rows if r.get("notification", {}).get("method") == "session.event"]
    u = res.get("usage", {})
    exact_tot = sum(u.get(k, 0) for k in ("inputTokens", "cacheReadTokens", "cacheWriteTokens", "outputTokens"))
    task_map = {t["task_id"]: t for t in MANIFEST["tasks"]}
    dur_s = None
    if res["task_id"] in task_map:
        dur_s = MANIFEST["sources"][task_map[res["task_id"]]["source"]].get("duration_s")
    t = compute_telemetry(
        run_dir,
        events,
        rows,
        condition=res.get("condition"),
        wall_seconds=res.get("wall_seconds"),
        video_duration_s=dur_s,
        proc_resources=res.get("process_resources"),
    )
    imgs = res.get("images", [])
    uniq = {(i.get("attachment") or {}).get("sha256") or i.get("sha256") or (i.get("attachment") or {}).get("attachmentId") or i.get("attachmentId") for i in imgs if isinstance(i, dict)}
    return {
        "run_id": run_dir.name,
        "task_id": res["task_id"],
        "condition": res["condition"],
        "state": res["state"],
        "stop": res["stop"],
        "model_steps": t["model_steps"],
        "tool_calls": len(res.get("calls", [])),
        "tool_errors_is_error": t["tool_errors_is_error"],
        "tool_errors_internal_failed": t["tool_errors_internal_failed"],
        "image_attachments": len(imgs),
        "unique_images": len(uniq),
        "first_image_delivery_latency_s": t["first_image_delivery_latency_s"],
        "first_original_frame_latency_s": t["first_original_frame_latency_s"],
        "model_wait_seconds": t["model_wait_seconds"],
        "tool_execution_seconds": t["tool_execution_seconds"],
        "wall_seconds": res["wall_seconds"],
        "rtf": t["rtf"],
        "public_intermediate_count": t["public_intermediate_count"],
        "observation_record_accepted_count": t["observation_record_accepted_count"],
        "usage": u | {"totalTokens": exact_tot},
        "peak_proxy_cny": res["peak_proxy_cny"],
        "resources": t["resources"],
        "actual_computation_coverage": t["actual_computation_coverage"],
        "result_path": str(run_dir / "result.json"),
        "receipts_path": str(run_dir / "sdk-receipts.jsonl"),
    }


def persist_round2_index(
    runs: list[dict],
    *,
    runs_dir: Path = RUNS_R2_ROOT,
    summary_path: Path = R2_SUMMARY_PATH,
    marker: str = "## 5. Round 2 独立留出真实观察轨迹 (`<LOCAL_VBM01_RUNTIME>/runs_r2`)",
) -> None:
    payload = {
        "benchmark": MANIFEST["benchmark"],
        "lock_version": LOCK["lock_version"],
        "runs_dir": str(runs_dir),
        "completed_count": len(runs),
        "total_peak_proxy_cny": round(sum(r["peak_proxy_cny"] for r in runs), 6),
        "runs": runs,
    }
    r1.write_atomic(summary_path, payload)

    md_text = RUN_INDEX_PATH.read_text(encoding="utf-8")
    head = md_text.split(marker)[0].rstrip()
    lines = [
        head,
        "",
        marker,
        "",
        f"- 候选锁定：`{LOCK['release_candidate']['visureach']['branch']}@{LOCK['release_candidate']['visureach']['commit'][:7]}` + `EvidenWeft@{LOCK['release_candidate']['evidenweft']['commit'][:7]}` + `PrediLoom@{LOCK['release_candidate']['prediloom']['commit'][:7]}` (`P1={LOCK['competitors_frozen']['P1_storyboard']['version']}`, `P2={LOCK['competitors_frozen']['P2_watch_skill']['version']}`)",
        f"- 已完成场次：**{len(runs)}**，累计代理费用：**CNY {payload['total_peak_proxy_cny']:.4f}**",
        "",
        "| Run ID | Task | Cond | State | Calls (Err) | Imgs (Uniq) | 1st Img / Orig (s) | Wall (s) | RTF | CPU (s) | Peak RSS (MB) | Proxy CNY | Summary |",
        "|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in runs:
        res_blk = r.get("resources") or {}
        err_tot = (r.get("tool_errors_is_error") or 0) + (r.get("tool_errors_internal_failed") or 0)
        lines.append(
            f"| `{r['run_id']}` | `{r['task_id']}` | `{r['condition']}` | `{r['state']}` | "
            f"{r['tool_calls']} ({err_tot}) | {r['image_attachments']} ({r['unique_images']}) | "
            f"{r.get('first_image_delivery_latency_s')} / {r.get('first_original_frame_latency_s')} | "
            f"{r['wall_seconds']} | {r.get('rtf')} | {res_blk.get('cpu_total_seconds')} | {res_blk.get('peak_rss_mb')} | "
            f"{r['peak_proxy_cny']:.4f} | `{Path(r['result_path']).parent / 'auto_summary.json'}` |"
        )
    RUN_INDEX_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_preflight(
    tasks: list[str],
    conditions: list[str],
    *,
    preflight_root: Path = PREFLIGHT_ROOT,
    preflight_summary: Path = PREFLIGHT_SUMMARY,
) -> None:
    preflight_root.mkdir(parents=True, exist_ok=True)
    task_map = {t["task_id"]: t for t in MANIFEST["tasks"]}
    results = {}
    for tid in tasks:
        task = task_map[tid]
        src = MANIFEST["sources"][task["source"]]
        for cond in conditions:
            key = f"{tid}__{cond}"
            run_dir = preflight_root / key
            force_rmtree(run_dir)
            out_file = run_dir / "probe_result.json"
            probe_cfg = {
                "taskId": tid,
                "condition": cond,
                "videoPath": src["file"],
                "expectedFrames": src["frame_count"],
                "samplePts": src["first_pts"],
                "firstPts": src["first_pts"],
                "lastPts": src["last_pts"],
                "cacheDir": str(run_dir / "cache"),
                "work": str(run_dir / "work"),
                "out": str(out_file),
            }
            profile, temp, work = build_round2_profile(cond, run_dir, PREFLIGHT_PROBE, probe_cfg)
            host = r1.JournalTransport(run_dir, profile, temp)
            proc_mon = ProcessTreeMonitor(host.proc.pid).start()
            usage: Counter = Counter()
            stop: dict = {"kind": "not_started"}
            try:
                host.result(host.send("initialize", r1.ROUTE | {"cwd": str(work)}), 180)
                call = host.send(
                    "session/prompt",
                    {"sessionId": host.session, "contentBlocks": [{"type": "text", "text": f"Round 2 preflight: {key}"}]},
                )
                deadline = time.monotonic() + 240
                end = None
                while True:
                    msg = host.receive(deadline)
                    if msg.get("id") == call and "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    params = msg.get("params", {})
                    if params.get("sessionId") != host.session:
                        continue
                    if msg.get("method") == "session.event":
                        ev = params["event"]
                        if ev["type"] == "assistant/message":
                            for k, v in (ev.get("data", {}).get("usage") or ev.get("data", {}).get("message", {}).get("usage") or {}).items():
                                if isinstance(v, int) and not isinstance(v, bool):
                                    usage[k] += v
                        if ev["type"] == "turn/end":
                            end = ev["data"].get("reason")
                    if msg.get("method") == "session.status" and params.get("status") == "idle" and end:
                        stop = end
                        break
            finally:
                proc_resources = proc_mon.stop()
                host.close(orderly=True)

            data = json.loads(out_file.read_text(encoding="utf-8"))
            assert data["finish"] == "passed", f"Preflight failed on {key}: {data}"
            assert data["paid_model_requests"] == 0, f"Paid request leaked on {key}"
            assert dict(usage) == {}, f"Unexpected usage on {key}"
            data["wall_seconds"] = round(time.monotonic() - host.start, 3)
            data["session_stop"] = stop
            data["resources"] = proc_resources | {
                "persistent_data_bytes": _dir_bytes(run_dir / "data"),
                "rebuildable_cache_bytes": _dir_bytes(run_dir / "cache") + _dir_bytes(run_dir / "watch-data"),
            }
            results[key] = data
            print(
                f"  [PREFLIGHT OK] {key}: init_tools={data['initial_surface']['tool_count']} "
                f"final_tools={data['final_surface']['tool_count']} wall={data['wall_seconds']}s "
                f"cpu={proc_resources.get('cpu_total_seconds')}s rss={proc_resources.get('peak_rss_mb')}MB paid=0",
                flush=True,
            )
    r1.write_atomic(preflight_summary, {"paid_model_requests": 0, "cases": results})
    print(f"Saved {preflight_summary}")


def run_paid(
    tasks: list[str],
    conditions: list[str],
    cap_cny: float,
    per_run_cap_cny: float,
    min_slot_start_cny: float = 0.25,
    soft_step_reserve_cny: float = 0.08,
    runs_dir: Path = RUNS_R2_ROOT,
    summary_path: Path = R2_SUMMARY_PATH,
    index_marker: str = "## 5. Round 2 独立留出真实观察轨迹 (`<LOCAL_VBM01_RUNTIME>/runs_r2`)",
) -> None:
    """Execute approved paid observation slots with hard start gating and overshoot telemetry.

    NOTE on in-flight overshoot risk: DSH emits token usage only after a step's LLM call completes
    (`assistant/message`). Therefore:
    1) Within a single slot, the final completed step can overshoot `slot_cap` by at most 1 LLM step
       (`~CNY 0.01-0.15` typical; `~CNY 0.56` theoretical worst-case uncached high-context 32k output).
       We reduce overshoot on tight remaining budget via `soft_step_reserve_cny` (`slot_guard = slot_cap - reserve`
       when `remaining < per_run_cap`), preventing launching another turn right near the cap.
    2) If `proc.kill()` aborts an active HTTP request (`in_flight_llm_on_close=True`), provider server billing
       for that interrupted request can exceed locally recorded `sdk-receipts.jsonl` usage.
    """
    if cap_cny <= 0:
        raise SystemExit("Refusing paid run without positive --cap-cny.")
    task_map = {t["task_id"]: t for t in MANIFEST["tasks"]}
    runs_dir.mkdir(parents=True, exist_ok=True)
    completed = [
        summarize_round2_dir(d)
        for d in sorted(runs_dir.iterdir())
        if d.is_dir() and (d / "result.json").exists()
    ]
    spent = sum(Decimal(str(r["peak_proxy_cny"])) for r in completed)
    total_cap = Decimal(str(cap_cny))
    per_run_cap = Decimal(str(per_run_cap_cny))
    min_start = Decimal(str(min_slot_start_cny))
    step_reserve = Decimal(str(soft_step_reserve_cny))

    for tid in tasks:
        task = task_map[tid]
        prompt = r1.build_task_prompt(task)
        for cond in conditions:
            run_id = f"{tid}__{cond}"
            run_dir = runs_dir / run_id
            if (run_dir / "result.json").exists() or (run_dir / "dispatch.json").exists():
                print(f"[SKIP] {run_id} already exists.", flush=True)
                continue
            remaining = total_cap - spent
            if remaining < min_start:
                print(f"[STOP] Remaining budget CNY {remaining:.4f} < min_slot_start CNY {min_start:.2f}; stopping to avoid doomed overshoot.", flush=True)
                return
            slot_cap = min(per_run_cap, remaining)
            # Apply single-step safety trigger when constrained by total_cap rather than per_run_cap
            guard_trigger = max(Decimal("0.01"), slot_cap - step_reserve) if remaining < per_run_cap else slot_cap
            profile, temp, work = build_round2_profile(cond, run_dir)
            host = r1.JournalTransport(run_dir, profile, temp)
            proc_mon = ProcessTreeMonitor(host.proc.pid).start()
            stop: dict = {"kind": "not_started"}
            usage: Counter = Counter()
            headers: list = []
            prompt_sent = False
            in_flight_llm = False
            try:
                host.result(host.send("initialize", r1.ROUTE | {"cwd": str(work)}), 180)
                r1.write_atomic(
                    run_dir / "dispatch.json",
                    {
                        "session_id": host.session,
                        "task_id": tid,
                        "condition": cond,
                        "route": r1.ROUTE,
                        "lock_version": LOCK["lock_version"],
                        "slot_cap_cny": float(slot_cap),
                        "guard_trigger_cny": float(guard_trigger),
                        "state": "dispatching",
                    },
                )
                call = host.send("session/prompt", {"sessionId": host.session, "contentBlocks": [{"type": "text", "text": prompt}]})
                prompt_sent = True
                deadline = time.monotonic() + r1.WATCHDOG_SECONDS
                end = None
                while True:
                    msg = host.receive(deadline)
                    if msg.get("id") == call and "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    params = msg.get("params", {})
                    if params.get("sessionId") != host.session:
                        continue
                    if msg.get("method") == "session.event":
                        ev = params["event"]
                        kind = ev["type"]
                        if kind in ("llm/retry", "llm/retry-reset"):
                            raise RuntimeError("Unexpected provider retry event")
                        if kind in ("request/header", "step/start"):
                            in_flight_llm = True
                        if kind == "request/header":
                            settings = ev["data"].get("config") or ev["data"].get("header", {}).get("config") or {}
                            actual = {k: settings.get(k) for k in r1.ROUTE}
                            headers.append(actual)
                            if actual != r1.ROUTE:
                                raise RuntimeError(f"Provider route drift: {actual}")
                        if kind == "assistant/message":
                            in_flight_llm = False
                            msg_u = ev.get("data", {}).get("usage") or ev.get("data", {}).get("message", {}).get("usage") or {}
                            for k, v in msg_u.items():
                                if isinstance(v, int) and not isinstance(v, bool):
                                    usage[k] += v
                            used_cny = r1.cost_usd(dict(usage)) * r1.CNY_PER_USD
                            r1.write_atomic(
                                run_dir / "progress.json",
                                {"used_cny_peak_proxy": float(used_cny), "usage": dict(usage), "request_headers": len(headers)},
                            )
                            if used_cny >= guard_trigger:
                                stop = {
                                    "kind": "budget_guard",
                                    "used_cny_peak_proxy": float(used_cny),
                                    "guard_trigger_cny": float(guard_trigger),
                                    "slot_cap_cny": float(slot_cap),
                                }
                                break
                        if kind == "turn/end":
                            in_flight_llm = False
                            end = ev["data"].get("reason")
                    if msg.get("method") == "session.status" and params.get("status") == "idle" and end:
                        in_flight_llm = False
                        stop = end
                        break
            except (RuntimeError, ValueError, OSError, TimeoutError) as error:
                stop = {"kind": "technical_failure", "detail": str(error), "in_flight_llm": in_flight_llm}
            finally:
                in_flight_on_close = in_flight_llm
                proc_resources = proc_mon.stop()
                stop_kind = stop.get("kind") if isinstance(stop, dict) else None
                host.close(orderly=stop_kind != "budget_guard")

            rows, tail = read_committed(run_dir / "sdk-receipts.jsonl")
            assert not tail
            events = [r["notification"]["params"]["event"] for r in rows if r["notification"]["method"] == "session.event"]
            parsed = parse_events(events, [])
            u = parsed["provider_usage_tokens"]
            verified = bool(headers and parsed["provider_context"])
            public_intermediate = [
                {"event_index": i, "text": text}
                for i, e in enumerate(events)
                if e.get("type") == "assistant/message"
                for b in (e.get("data") or {}).get("message", {}).get("content", [])
                if b.get("type") == "text"
                for text in [b.get("text", "")]
                if text.strip()
            ]
            receipt = native_artifacts(events) | {
                "task_id": tid,
                "condition": cond,
                "session_id": host.session,
                "stop": stop,
                "route_verified": verified,
                "observed_configs": headers,
                "provider_context": parsed["provider_context"],
                "usage": u,
                "answer": parsed["final_answer_text"],
                "public_intermediate": public_intermediate,
                "events": len(events),
                "journal_lines": len(rows),
                "offline": False,
                "wall_seconds": round(time.monotonic() - host.start, 3),
                "peak_proxy_usd": float(r1.cost_usd(u)),
                "peak_proxy_cny": float(r1.cost_usd(u) * r1.CNY_PER_USD),
                "slot_cap_cny": float(slot_cap),
                "slot_budget_overshoot_cny": max(0.0, round(float(r1.cost_usd(u) * r1.CNY_PER_USD - slot_cap), 6)),
                "in_flight_llm_on_close": in_flight_on_close,
                "prompt_sent": prompt_sent,
                "process_resources": proc_resources,
            }
            receipt["state"] = (
                "completed"
                if (stop.get("kind") if isinstance(stop, dict) else stop) == "completed" and verified and receipt["answer"].strip()
                else "incomplete"
            )
            r1.write_atomic(run_dir / "result.json", receipt)
            summary_row = summarize_round2_dir(run_dir)
            dur_s = MANIFEST["sources"][task["source"]].get("duration_s")
            r1.write_atomic(
                run_dir / "auto_summary.json",
                summary_row | compute_telemetry(
                    run_dir,
                    events,
                    rows,
                    condition=cond,
                    wall_seconds=receipt["wall_seconds"],
                    video_duration_s=dur_s,
                    proc_resources=proc_resources,
                ),
            )
            completed.append(summary_row)
            spent += Decimal(str(summary_row["peak_proxy_cny"]))
            persist_round2_index(completed, runs_dir=runs_dir, summary_path=summary_path, marker=index_marker)
            print(
                f"  -> {run_id}: state={summary_row['state']} 1st_orig={summary_row['first_original_frame_latency_s']}s "
                f"wall={summary_row['wall_seconds']}s cny={summary_row['peak_proxy_cny']:.4f} total_batch=CNY {spent:.4f}",
                flush=True,
            )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--run-approved", action="store_true")
    ap.add_argument("--tasks", nargs="+", default=["T09_real_bottle_flip", "T05_relation_evolution"])
    ap.add_argument("--conditions", nargs="+", default=["A", "B", "C", "P1", "P2"])
    ap.add_argument("--cap-cny", type=float, default=0.0)
    ap.add_argument("--per-run-cap-cny", type=float, default=2.50)
    ap.add_argument("--runs-dir", type=Path, default=RUNS_R2_ROOT)
    ap.add_argument("--summary-json", type=Path, default=R2_SUMMARY_PATH)
    ap.add_argument("--preflight-dir", type=Path, default=PREFLIGHT_ROOT)
    ap.add_argument("--preflight-summary", type=Path, default=PREFLIGHT_SUMMARY)
    ap.add_argument("--index-section", default="## 5. Round 2 独立留出真实观察轨迹 (`<LOCAL_VBM01_RUNTIME>/runs_r2`)")
    args = ap.parse_args()

    if not args.preflight_only and not args.run_approved:
        raise SystemExit("Specify --preflight-only or --run-approved.")
    if args.preflight_only:
        run_preflight(args.tasks, args.conditions, preflight_root=args.preflight_dir, preflight_summary=args.preflight_summary)
    else:
        run_paid(
            args.tasks,
            args.conditions,
            args.cap_cny,
            args.per_run_cap_cny,
            runs_dir=args.runs_dir,
            summary_path=args.summary_json,
            index_marker=args.index_section,
        )


if __name__ == "__main__":
    main()
