"""Run deterministic zero-paid DSH verification for post-R1 contract fixes & capability discovery."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bm01_runner as runner  # noqa: E402

BASELINE_ENTRY = Path("<ic01-frozen-ref>/install/node_modules/@local/dsh-video-observer/index.js")
OPT_ENTRY = Path("<bm01-workdir>/install/visureach-opt/node_modules/@local/dsh-video-observer/index.js")
PROBE_SCRIPT = Path(__file__).resolve().parent / "post_r1_contract_and_discovery_probe.mjs"
OUT_ROOT = Path("<bm01-workdir>/post_r1_verify")
SUMMARY_PATH = Path("<bm01-workdir>/post_r1_verify.json")


def write_custom_profile(
    out: Path,
    entry: Path,
    condition: str,
    disclosure_mode: str,
    probe_config: dict,
    supports_dynamic: bool = True,
) -> tuple[Path, Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    cache, home, tmp, work = [out / name for name in ("cache", "data", "tmp", "work")]
    for p in (cache, home, tmp, work):
        p.mkdir(exist_ok=True)

    plugin_cfg = {
        "cacheDir": str(cache),
        "pythonPath": runner.RUNTIME_LOCK["runtime"]["python"]["path"],
        "frameLimit": 0,
        "ic01": True,
        "fullSourceIndex": True,
        "sampleFps": 5,
        "purposeGate": True,
        "disclosureMode": disclosure_mode,
        "supportsDynamicRegistration": supports_dynamic,
        "experimentCondition": condition,
    }
    rows = [
        {"id": "plan-mode", "disabled": True},
        {"id": "llm-retry", "disabled": True},
        {"id": "attachment-local", "config": {"dshHome": str(home)}},
        {"id": "session-persistence-jsonl", "config": {"root": str(home / "sessions")}},
        {"id": "storage-json", "config": {"root": str(home / "storages")}},
        {
            "insert": [
                {
                    "id": f"bm01-verify-{probe_config['mode']}",
                    "name": entry.as_uri(),
                    "config": plugin_cfg,
                },
                {
                    "id": "bm01-offline-probe",
                    "name": PROBE_SCRIPT.as_uri(),
                    "config": probe_config,
                },
            ]
        },
    ]
    profile = out / "profile.yml"
    profile.write_text(
        runner.OVERLAY_YML + "\n" + "".join("- " + json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    return profile, tmp, work


def run_case(
    mode: str,
    entry: Path,
    condition: str,
    disclosure_mode: str,
    probe_kind: str,
    supports_dynamic: bool = True,
) -> dict:
    run_dir = OUT_ROOT / mode
    if run_dir.exists():
        shutil.rmtree(run_dir)
    probe_out = run_dir / "probe_result.json"
    media_m02 = runner.MANIFEST["sources"]["M02_micro_transient"]["file"]
    probe_cfg = {
        "mode": mode,
        "probeKind": probe_kind,
        "out": str(probe_out),
        "work": str(run_dir / "work"),
        "media": {"M02": media_m02},
    }
    profile, temp, work = write_custom_profile(
        out=run_dir,
        entry=entry,
        condition=condition,
        disclosure_mode=disclosure_mode,
        probe_config=probe_cfg,
        supports_dynamic=supports_dynamic,
    )

    host = runner.JournalTransport(run_dir, profile, temp)
    stop: dict = {"kind": "not_started"}
    events: list[dict] = []
    usage: runner.Counter = runner.Counter()
    try:
        host.result(host.send("initialize", runner.ROUTE | {"cwd": str(work)}), 180)
        call = host.send(
            "session/prompt",
            {
                "sessionId": host.session,
                "contentBlocks": [{"type": "text", "text": f"Offline DSH check: {mode}"}],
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
                events.append(event)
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
    assert not tail
    assert probe_out.exists(), f"Missing probe output for {mode}: stop={stop}"
    data = json.loads(probe_out.read_text(encoding="utf-8"))
    assert data["paid_model_requests"] == 0, f"Paid request leaked in {mode}"
    assert data["provider_start_intercepted"] >= 1, f"Guard did not fire in {mode}"
    assert dict(usage) == {}, f"Unexpected usage in {mode}: {dict(usage)}"
    data["session_stop"] = stop
    data["wall_seconds"] = round(runner.time.monotonic() - host.start, 3)
    data["journal_lines"] = len(rows)
    return data


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    cases = [
        ("contract_before", BASELINE_ENTRY, "C", "static", "contract_regression", True),
        ("contract_after", OPT_ENTRY, "C", "static", "contract_regression", True),
        ("B_static", OPT_ENTRY, "B", "static", "discovery", True),
        ("C_static", OPT_ENTRY, "C", "static", "discovery", True),
        ("B_dynamic", OPT_ENTRY, "B", "dynamic", "discovery", True),
        ("C_dynamic", OPT_ENTRY, "C", "dynamic", "discovery", True),
        ("C_dynamic_fallback", OPT_ENTRY, "C", "dynamic", "discovery", False),
    ]
    selected = set(sys.argv[1:])
    results = json.loads(SUMMARY_PATH.read_text(encoding="utf-8")) if (selected and SUMMARY_PATH.exists()) else {}
    for mode, entry, cond, disc, kind, dyn in cases:
        if selected and mode not in selected:
            continue
        print(f"Running {mode} (cond={cond}, disclosure={disc}, dyn={dyn})...", flush=True)
        res = run_case(mode, entry, cond, disc, kind, dyn)
        results[mode] = res
        print(
            f"  -> {mode}: finish={res.get('finish')} tools={res.get('initial_surface', {}).get('tool_count')} "
            f"wall={res.get('wall_seconds')}s paid={res.get('paid_model_requests')}",
            flush=True,
        )
    SUMMARY_PATH.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
