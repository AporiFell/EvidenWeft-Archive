"""Run Stage 1 zero-paid SO-01 deterministic acceptance tests & DSH host verification."""
from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm01_runner as runner  # noqa: E402

SO01_ENTRY = Path("<LOCAL_VBM01_RUNTIME>/install/visureach-so01/node_modules/@local/dsh-video-observer/index.js")
SO01_PYTHON = "<LOCAL_VBM01_RUNTIME>/cr08-venv/Scripts/python.exe"
PROBE_SCRIPT = Path(__file__).resolve().parent / "so01_windows_dsh_probe.mjs"
PURE_VISUAL_WRAPPER = Path(__file__).resolve().parent / "watch_skill_pure_visual_mcp.py"

OUT_ROOT = Path("<LOCAL_VBM01_RUNTIME>/so01_accept/dsh_runs")
MEDIA_ROOT = Path("<LOCAL_VBM01_RUNTIME>/so01_accept/media")
SUMMARY_PATH = Path("<LOCAL_VBM01_RUNTIME>/so01_accept/so01_stage1_verify.json")


def force_rmtree(path: Path) -> None:
    def _clear_ro(func, target, _exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=_clear_ro)


def ensure_test_media() -> dict[str, str]:
    MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    ffmpeg = runner.RUNTIME_LOCK["runtime"]["ffmpeg"]["path"]

    # 1. Static identical-pixel 3s video (10fps lossless/near-lossless exact PNG frames repeated -> identical decoded frames!)
    static_clip = MEDIA_ROOT / "static_test.mp4"
    if not static_clip.exists():
        subprocess.run(
            [
                ffmpeg, "-v", "error", "-y",
                "-f", "lavfi", "-i", "color=c=0x1e3a5f:s=320x180:r=5:d=3",
                "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                str(static_clip),
            ],
            check=True,
        )

    # 2. True VFR video with non-uniform frame presentation gaps (0.0s, 0.1s, 0.6s, 1.4s, 1.5s, 2.5s)
    vfr_clip = MEDIA_ROOT / "vfr_test.mp4"
    if not vfr_clip.exists():
        tmp_frames = MEDIA_ROOT / "vfr_frames"
        force_rmtree(tmp_frames)
        tmp_frames.mkdir(parents=True, exist_ok=True)
        colors = ["red", "green", "blue", "yellow", "cyan", "white"]
        durs = [0.1, 0.5, 0.8, 0.1, 1.0, 0.5]
        concat_txt = tmp_frames / "concat.txt"
        lines = []
        for i, (col, dur) in enumerate(zip(colors, durs)):
            png = tmp_frames / f"f{i}.png"
            subprocess.run(
                [ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={col}:s=320x180:d=0.1", "-frames:v", "1", str(png)],
                check=True,
            )
            lines.append(f"file '{png.as_posix()}'")
            lines.append(f"duration {dur}")
        lines.append(f"file '{(tmp_frames / 'f5.png').as_posix()}'")
        concat_txt.write_text("\n".join(lines), encoding="utf-8")
        subprocess.run(
            [
                ffmpeg, "-v", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-fps_mode", "vfr", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                str(vfr_clip),
            ],
            check=True,
        )
        force_rmtree(tmp_frames)

    return {
        "M02": runner.MANIFEST["sources"]["M02_micro_transient"]["file"],
        "VFR": str(vfr_clip),
        "STATIC": str(static_clip),
    }


def write_profile(mode: str, out: Path, probe_config: dict) -> tuple[Path, Path, Path, Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    cache, home, tmp, work = [out / name for name in ("cache", "data", "tmp", "work")]
    for p in (cache, home, tmp, work):
        p.mkdir(exist_ok=True)

    insert = []
    if mode == "P2_pure_visual_isolation":
        watch_data = out / "watch-data"
        watch_data.mkdir(parents=True, exist_ok=True)
        insert.append(
            {
                "id": "bm01-watch-skill-mcp-pure-visual",
                "name": runner.DSH_MCP_CLIENT_ENTRY.as_uri(),
                "config": {
                    "serverName": "watch_skill",
                    "transport": "stdio",
                    "command": str(runner.WATCH_SKILL_PYTHON),
                    "args": [str(PURE_VISUAL_WRAPPER)],
                    "toolCallTimeoutMs": 120000,
                    "failOnStartupError": True,
                    "env": {
                        "WATCHSKILL_DATA_DIR": str(watch_data),
                        "WATCHSKILL_SCENE_DESCRIPTIONS": "off",
                        "FASTMCP_CHECK_FOR_UPDATES": "off",
                        "FASTMCP_SHOW_SERVER_BANNER": "false",
                        "HF_HUB_OFFLINE": "1",
                    },
                },
            }
        )
    else:
        cond = "B" if mode == "B_dynamic" else "C"
        disc = "static" if mode == "C_static" else "dynamic"
        dyn = False if mode == "C_dynamic_fallback" else True
        plugin_cfg = {
            "cacheDir": str(cache),
            "pythonPath": SO01_PYTHON,
            "frameLimit": 0,
            "ic01": True,
            "fullSourceIndex": True,
            "demandScope": "scope",
            "sampleFps": 5,
            "purposeGate": True,
            "disclosureMode": disc,
            "supportsDynamicRegistration": dyn,
            "experimentCondition": cond,
        }
        insert.append(
            {
                "id": f"so01-visureach-{mode}",
                "name": SO01_ENTRY.as_uri(),
                "config": plugin_cfg,
            }
        )
    insert.append(
        {
            "id": "so01-windows-probe",
            "name": PROBE_SCRIPT.as_uri(),
            "config": probe_config,
        }
    )

    rows = [
        {"id": "plan-mode", "disabled": True},
        {"id": "llm-retry", "disabled": True},
        {"id": "attachment-local", "config": {"dshHome": str(home)}},
        {"id": "session-persistence-jsonl", "config": {"root": str(home / "sessions")}},
        {"id": "storage-json", "config": {"root": str(home / "storages")}},
        {"insert": insert},
    ]
    profile = out / "profile.yml"
    profile.write_text(
        runner.OVERLAY_YML + "\n" + "".join("- " + json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    return profile, home, cache, tmp, work


def run_case(mode: str, media: dict[str, str]) -> dict:
    run_dir = OUT_ROOT / mode
    force_rmtree(run_dir)
    probe_out = run_dir / "probe_result.json"
    probe_cfg = {
        "mode": mode,
        "out": str(probe_out),
        "work": str(run_dir / "work"),
        "cacheDir": str(run_dir / "cache"),
        "media": media,
    }
    profile, home, cache, temp, work = write_profile(mode, run_dir, probe_cfg)
    host = runner.JournalTransport(run_dir, profile, temp)
    stop: dict = {"kind": "not_started"}
    usage: runner.Counter = runner.Counter()
    try:
        host.result(host.send("initialize", runner.ROUTE | {"cwd": str(work)}), 180)
        call = host.send(
            "session/prompt",
            {
                "sessionId": host.session,
                "contentBlocks": [{"type": "text", "text": f"SO-01 offline DSH check: {mode}"}],
            },
        )
        deadline = runner.time.monotonic() + 300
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
                if event["type"] == "assistant/message":
                    msg_usage = event.get("data", {}).get("message", {}).get("usage") or {}
                    for k, v in msg_usage.items():
                        if isinstance(v, int) and not isinstance(v, bool):
                            usage[k] += v
                if event["type"] == "turn/end":
                    end = event["data"].get("reason")
            if msg.get("method") == "session.status" and params.get("status") == "idle" and end:
                stop = end
                break
    except (RuntimeError, ValueError, OSError, TimeoutError) as error:
        stop = {"kind": "technical_failure", "detail": str(error)}
    finally:
        host.close(orderly=True)

    rows, tail = runner.read_committed(run_dir / "sdk-receipts.jsonl")
    assert not tail, f"Corrupt journal tail in {mode}"
    assert probe_out.exists(), f"Missing probe output for {mode}: stop={stop}"
    data = json.loads(probe_out.read_text(encoding="utf-8"))
    assert data["paid_model_requests"] == 0, f"Paid request leaked in {mode}"
    assert data["provider_start_intercepted"] >= 1, f"Guard did not fire in {mode}"
    assert dict(usage) == {}, f"Unexpected usage in {mode}: {dict(usage)}"
    assert data.get("finish") == "passed", f"Probe failed in {mode}: {data.get('error')}"
    data["wall_seconds"] = round(runner.time.monotonic() - host.start, 3)
    data["journal_lines"] = len(rows)
    return data


def main() -> None:
    media = ensure_test_media()
    modes = [
        "C_so01_full_accept",
        "C_vfr_and_static_accept",
        "B_dynamic",
        "C_static",
        "C_dynamic_fallback",
        "P2_pure_visual_isolation",
    ]
    results = {}
    for m in modes:
        print(f"Running {m}...", flush=True)
        res = run_case(m, media)
        results[m] = res
        print(f"  -> {m}: finish={res['finish']} init={res['initial_surface']['tool_count']} final={res['final_surface']['tool_count']} wall={res['wall_seconds']}s paid={res['paid_model_requests']}", flush=True)
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
