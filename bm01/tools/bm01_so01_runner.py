"""VisuReach SO-01 Experiment Coordinator (builds strictly on bm01_round2_runner.py).

Refuses paid calls unless BOTH --run-approved and positive --cap-cny are explicitly passed.
Defaults Condition C to installed visureach-so01 and Condition P2 to Pure-Visual Isolation
(`watch_skill_pure_visual_mcp.py`, 16 pure-visual offline video tools only).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm01_round2_runner as r2  # noqa: E402
import bm01_runner as r1  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SO01_LOCK_PATH = ROOT / "SO01_RELEASE_CANDIDATE_LOCK.json"
SO01_ENTRY = Path("<LOCAL_VBM01_RUNTIME>/install/visureach-so01/node_modules/@local/dsh-video-observer/index.js")
PURE_VISUAL_WRAPPER = Path(__file__).resolve().parent / "watch_skill_pure_visual_mcp.py"

RUNS_SO01_ROOT = Path("<LOCAL_VBM01_RUNTIME>/runs_so01")
PREFLIGHT_SO01_ROOT = Path("<LOCAL_VBM01_RUNTIME>/so01_accept/preflight_tasks")
PREFLIGHT_SO01_SUMMARY = Path("<LOCAL_VBM01_RUNTIME>/so01_accept/so01_task_preflight.json")
SO01_SUMMARY_PATH = ROOT / "SO01_RUN_SUMMARY.json"

DEFAULT_SO01_TASKS = [
    "T09_real_bottle_flip",
    "T11_m09_competing_trajectory",
    "T07a_endpoints_active",
    "T02_corner_indicator",
    "T12_m01_open_observation",
]


def _patched_build_profile(condition: str, out: Path, probe_script: Path | None = None, probe_config: dict | None = None):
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
    if condition in ("B", "C", "C_SO01"):
        cond_code = "B" if condition == "B" else "C"
        insert.append({
            "id": f"bm01-so01-visureach-{condition.lower()}",
            "name": SO01_ENTRY.as_uri(),
            "config": {
                "cacheDir": str(cache),
                "pythonPath": r2.CR08_PYTHON,
                "frameLimit": 0,
                "ic01": True,
                "fullSourceIndex": True,
                "demandScope": "scope",
                "sampleFps": 5,
                "purposeGate": True,
                "disclosureMode": "dynamic",
                "supportsDynamicRegistration": True,
                "experimentCondition": cond_code,
            },
        })
    elif condition == "P1":
        insert.append({"id": "bm01-storyboard", "name": r1.STORYBOARD_ENTRY.as_uri()})
    elif condition == "P2":
        watch_data = out / "watch-data"
        ocr_models = watch_data / "models" / "ocr"
        ocr_models.mkdir(parents=True, exist_ok=True)
        bundled_ocr = Path("<LOCAL_VBM01_RUNTIME>/watch-venv/Lib/site-packages/rapidocr/models")
        if bundled_ocr.exists():
            for onnx in bundled_ocr.glob("*.onnx"):
                dst = ocr_models / onnx.name
                if not dst.exists():
                    r2.shutil.copy2(onnx, dst)
        insert.append({
            "id": "bm01-watch-skill-pure-visual",
            "name": r1.DSH_MCP_CLIENT_ENTRY.as_uri(),
            "config": {
                "serverName": "watch_skill",
                "transport": "stdio",
                "command": str(r1.WATCH_SKILL_PYTHON),
                "args": [str(PURE_VISUAL_WRAPPER)],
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
        })
    else:
        raise ValueError(f"Unsupported condition: {condition}")

    if probe_script is not None:
        insert.append({"id": "bm01-round2-probe", "name": probe_script.as_uri(), "config": probe_config or {}})

    rows.append({"insert": insert})
    profile = out / "profile.yml"
    profile.write_text(r1.OVERLAY_YML + "\n" + "".join("- " + json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return profile, tmp, work


def main() -> None:
    ap = argparse.ArgumentParser(description="BM01 SO-01 Runner (fail-closed paid budget gate)")
    ap.add_argument("--preflight", action="store_true", help="Zero-paid preflight across specified tasks and conditions.")
    ap.add_argument("--run-approved", action="store_true", help="Required flag to run paid experiments after user approval.")
    ap.add_argument("--cap-cny", type=float, default=0.0, help="Positive batch CNY cap required for --run-approved.")
    ap.add_argument("--per-run-cap-cny", type=float, default=1.10)
    ap.add_argument("--tasks", nargs="+", default=DEFAULT_SO01_TASKS)
    ap.add_argument("--conditions", nargs="+", default=["C"])
    args = ap.parse_args()

    r2.build_round2_profile = _patched_build_profile
    r2.PREFLIGHT_PROBE = Path(__file__).resolve().parent / "so01_preflight_probe.mjs"
    if SO01_LOCK_PATH.exists():
        r2.LOCK = json.loads(SO01_LOCK_PATH.read_text(encoding="utf-8"))

    if args.preflight:
        r2.run_preflight(args.tasks, args.conditions, preflight_root=PREFLIGHT_SO01_ROOT, preflight_summary=PREFLIGHT_SO01_SUMMARY)
    if args.run_approved:
        # Strict pre-run audit of frozen SO-01 install & in-flight overshoot headroom
        lock = json.loads(SO01_LOCK_PATH.read_text(encoding="utf-8"))
        vr_lock = lock["release_candidate"]["visureach"]
        assert Path(vr_lock["installed_entry"]).resolve() == SO01_ENTRY.resolve(), "Installed SO-01 entry mismatch"
        assert vr_lock["commit"] == "1925c3ae783ec4454f7282151e43709d72021147", "Commit lock mismatch"
        assert args.cap_cny <= 4.00 + 1e-9, f"Refusing cap > approved CNY 4.00 (got {args.cap_cny})"
        # Enforce strict in-flight overshoot reserve (CNY 0.15) on BOTH batch total and slot cap
        in_flight_reserve = 0.15
        effective_total_cap = max(0.25, args.cap_cny - in_flight_reserve) if args.cap_cny > 0.5 else args.cap_cny
        effective_slot_cap = min(args.per_run_cap_cny, effective_total_cap)
        print(
            f"[BUDGET_PRECHECK] approved_total_cap=CNY {args.cap_cny:.2f}, "
            f"in_flight_reserve=CNY {in_flight_reserve:.2f}, "
            f"effective_total_guard=CNY {effective_total_cap:.2f}, slot_cap=CNY {effective_slot_cap:.2f}",
            flush=True,
        )
        r2.run_paid(
            args.tasks,
            args.conditions,
            effective_total_cap,
            effective_slot_cap,
            min_slot_start_cny=0.25,
            soft_step_reserve_cny=in_flight_reserve,
            runs_dir=RUNS_SO01_ROOT,
            summary_path=SO01_SUMMARY_PATH,
            index_marker="## 7. SO-01 优化回归诊断轨迹 (`<LOCAL_VBM01_RUNTIME>/runs_so01`)",
        )
    elif not args.preflight:
        ap.error("Specify --preflight (zero paid) or --run-approved --cap-cny <positive>")


if __name__ == "__main__":
    main()
