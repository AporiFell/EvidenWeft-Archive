"""BM02-01 profile composer.

Builds the Cordis patch overlay for one observation run. The overlay is
composed on top of the stock `sdk` profile (`@deepseek-ai/dsh-base` +
`@deepseek-ai/dsh-sdk-app`), and its only product-specific effect is which
single observation plugin is mounted.

Isolation model
---------------
One process = one run = one product. The observer Agent created by the SDK
JSON-RPC server is the only Agent in that process, so it can only ever see the
plugin rows this overlay mounts. Isolation is therefore enforced structurally
(separate processes, separate cold caches), not by asking a model to obey a
prompt. `bm02_preflight_probe.mjs` additionally asserts the resulting
model-facing surface before any paid request.

Universal tools are disabled by explicit row id. Every id used here was read
from the composed `sdk` profile dump, not guessed.
"""
from __future__ import annotations

import json
from pathlib import Path

# --------------------------------------------------------------------------
# Frozen product identities (verified against the pinned commits/versions).
# --------------------------------------------------------------------------
VISUREACH_ENTRY = Path(
    "<LOCAL_WORKSPACE>"
)
VISUREACH_PYTHON = Path("<LOCAL_WORKSPACE>")
STORYBOARD_ENTRY = Path(
    "<LOCAL_WORKSPACE>"
)
WATCH_SKILL_PYTHON = Path("<LOCAL_WORKSPACE>")
PURE_VISUAL_WRAPPER = Path("<LOCAL_WORKSPACE>")
DSH_MCP_CLIENT_ENTRY = Path(
    "<LOCAL_DSH_RUNTIME>"
)
FASTEMBED_CACHE = Path("<LOCAL_WORKSPACE>")
RAPIDOCR_MODELS = Path("<LOCAL_WORKSPACE>")

PRODUCTS = {
    "C": {
        "label": "VisuReach (VisuReach + EvidenWeft + PrediLoom)",
        "version": "0.7.0-rc.3 / EvidenWeft 0.7.0rc3 / PrediLoom 0.4.0rc1",
    },
    "P1": {"label": "dsh-video-storyboard", "version": "0.8.3"},
    "P2": {"label": "watch-skill", "version": "1.4.3"},
}

# --------------------------------------------------------------------------
# Universal (non-visual) capabilities that must be absent from every observer.
# Verified present in the stock `sdk` profile dump before being disabled here.
# --------------------------------------------------------------------------
DISABLED_ROWS = [
    # shell / process / filesystem
    "tool-bash",
    "tool-pwsh",
    "tool-fs",
    "tool-fs-search",
    "tool-jobs",
    # network + discovery
    "tool-web",
    # skills + instructions that could carry cross-task experience
    "tool-skill",
    "skill",
    "skill-filesystem",
    "skill-badge",
    "agent-instructions",
    # delegation / orchestration / persistence-of-goal
    "tool-subagent",
    "tool-subagent-fork",
    "tool-subagent-control",
    "tool-subagent-list-agents",
    "tool-workflow",
    "tool-ralph",
    "tool-goal",
    "command-goal",
    # planning + todo journals
    "plan-mode",
    "tool-todo",
    # misc authoring surfaces
    "command-feedback",
    "skill-office",
    "tool-plugin-manager",
    # host-side session mirroring / telemetry that could leak across sessions
    "session-log-deepseek",
    "session-telemetry-otel",
    # provider retry would silently repeat a paid call
    "llm-retry",
    # MCP resource listing would expose a second product's surface metadata
    "mcp-resources",
]


def _base_rows(run_dir: Path) -> list[dict]:
    """Rows that bind all persistent state inside this run's own directory."""
    return [
        {"id": row_id, "disabled": True} for row_id in DISABLED_ROWS
    ] + [
        {"id": "attachment-local", "config": {"dshHome": str(run_dir / "data")}},
        {
            "id": "session-persistence-jsonl",
            "config": {"root": str(run_dir / "data" / "sessions")},
        },
        {"id": "storage-json", "config": {"root": str(run_dir / "data" / "storages")}},
        {"id": "image-offload", "disabled": True},
    ]


def _visureach_row(run_dir: Path) -> dict:
    """VisuReach condition C: complete product, frozen CP04 candidate config."""
    return {
        "id": "bm02-visureach",
        "name": VISUREACH_ENTRY.as_uri(),
        "config": {
            "cacheDir": str(run_dir / "cache"),
            "pythonPath": str(VISUREACH_PYTHON),
            "ic01": True,
            "fullSourceIndex": True,
            "demandScope": "scope",
            "frameLimit": 0,
            "sampleFps": 5,
            "purposeGate": True,
            "disclosureMode": "dynamic",
            "supportsDynamicRegistration": True,
            "fallbackToStatic": True,
            "unobservedAxis": True,
            "isi02FeatureStorage": "zlib",
            "isi02LazyTriggerRasters": True,
            "experimentCondition": "C",
        },
    }


def _storyboard_row() -> dict:
    """P1: unmodified frozen storyboard 0.8.3, default configuration."""
    return {"id": "bm02-storyboard", "name": STORYBOARD_ENTRY.as_uri()}


def _watch_skill_row(run_dir: Path) -> dict:
    """P2: watch-skill 1.4.3 behind the pure-visual allowlist wrapper.

    The wrapper removes every non-visual and live-capture tool from the FastMCP
    registry before serving, so `verify_contract`, `loop_*`, `capture`,
    `doctor`, workspace writers and live-stream tools are never advertised and
    can never be called — regardless of what the observer model asks for.
    """
    return {
        "id": "bm02-watch-skill-pure-visual",
        "name": DSH_MCP_CLIENT_ENTRY.as_uri(),
        "config": {
            "serverName": "watch_skill",
            "transport": "stdio",
            "command": str(WATCH_SKILL_PYTHON),
            "args": [str(PURE_VISUAL_WRAPPER)],
            "toolCallTimeoutMs": 180000,
            "failOnStartupError": True,
            "env": {
                "WATCHSKILL_DATA_DIR": str(run_dir / "watch-data"),
                "WATCHSKILL_SCENE_DESCRIPTIONS": "off",
                "NO_PROXY": "localhost,127.0.0.1",
                "no_proxy": "localhost,127.0.0.1",
                "FASTMCP_CHECK_FOR_UPDATES": "off",
                "FASTMCP_SHOW_SERVER_BANNER": "false",
                "HF_HUB_OFFLINE": "1",
                "FASTEMBED_CACHE_PATH": str(FASTEMBED_CACHE),
                "PYTHONIOENCODING": "utf-8",
            },
        },
    }


def _seed_ocr_models(run_dir: Path) -> int:
    """Copy the frozen OCR weights into this run so nothing is downloaded."""
    import shutil

    target = run_dir / "watch-data" / "models" / "ocr"
    target.mkdir(parents=True, exist_ok=True)
    copied = 0
    if RAPIDOCR_MODELS.exists():
        for onnx in RAPIDOCR_MODELS.glob("*.onnx"):
            destination = target / onnx.name
            if not destination.exists() or destination.stat().st_size != onnx.stat().st_size:
                shutil.copy2(onnx, destination)
                copied += 1
    return copied


def build_profile(
    condition: str,
    run_dir: Path,
    probe_script: Path | None = None,
    probe_config: dict | None = None,
) -> tuple[Path, Path, Path]:
    """Write `run_dir/profile.yml`; return (profile, temp dir, work dir)."""
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    cache = run_dir / "cache"
    data = run_dir / "data"
    tmp = run_dir / "tmp"
    work = run_dir / "work"
    for path in (cache, data, tmp, work):
        path.mkdir(exist_ok=True)

    rows = _base_rows(run_dir)

    if condition == "C":
        rows.append({"insert": [_visureach_row(run_dir)]})
    elif condition == "P1":
        rows.append({"insert": [_storyboard_row()]})
    elif condition == "P2":
        _seed_ocr_models(run_dir)
        rows.append({"insert": [_watch_skill_row(run_dir)]})
    else:
        raise ValueError(f"unsupported condition: {condition}")

    if probe_script is not None:
        rows.append(
            {
                "insert": [
                    {
                        "id": "bm02-preflight-probe",
                        "name": Path(probe_script).as_uri(),
                        "config": probe_config or {},
                    }
                ]
            }
        )

    profile = run_dir / "profile.yml"
    profile.write_text(
        "".join("- " + json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
        newline="\n",
    )
    return profile, tmp, work
