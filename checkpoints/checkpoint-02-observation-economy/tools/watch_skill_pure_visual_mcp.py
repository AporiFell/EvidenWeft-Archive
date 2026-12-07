"""Pure-visual MCP wrapper for watch-skill (zero modification to watch-skill package).

Enforces the revised SO-01 Pure-Visual Tool Isolation Protocol by removing all
non-visual shell/file/HTTP/UI/live-capture tools from FastMCP before serving.
"""
from __future__ import annotations

import argparse
import asyncio
import json

import scipy.linalg.blas, imagehash, cv2, scenedetect, rapidocr  # noqa: E402, F401
from watch_skill.surfaces.mcp import server as ws_server  # noqa: E402

PURE_VISUAL_ALLOWLIST = frozenset({
    "watch_video",
    "ask_video",
    "get_moment",
    "extract_chapters",
    "extract_bug_report",
    "analyze_hook",
    "list_videos",
    "search_videos",
    "library_overview",
    "library_synthesize",
    "check_source",
    "get_status",
    "cancel_job",
    "execution_plan",
    "report_mistake",
    "stats",
})


def apply_pure_visual_isolation() -> dict:
    before = {t.name for t in asyncio.run(ws_server.mcp.list_tools())}
    to_remove = sorted(before - PURE_VISUAL_ALLOWLIST)
    for name in to_remove:
        ws_server.mcp.local_provider.remove_tool(name)
    after = {t.name for t in asyncio.run(ws_server.mcp.list_tools())}
    assert after == PURE_VISUAL_ALLOWLIST, f"Allowlist mismatch: extra={after - PURE_VISUAL_ALLOWLIST}, missing={PURE_VISUAL_ALLOWLIST - after}"
    return {
        "before_count": len(before),
        "after_count": len(after),
        "removed_count": len(to_remove),
        "allowed": sorted(after),
        "removed": to_remove,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-check", action="store_true", help="Print JSON summary of pure-visual filtering and exit without starting stdio server.")
    args = ap.parse_args()
    summary = apply_pure_visual_isolation()
    if args.self_check:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return
    ws_server.main()


if __name__ == "__main__":
    main()
