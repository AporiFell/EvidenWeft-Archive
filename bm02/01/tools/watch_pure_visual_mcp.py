"""Pure-visual MCP wrapper for watch-skill 1.4.3 (no modification to the package).

BM02-01 isolation requirement: a P2 observer must be a *pure visual* observer.
watch-skill registers 39 MCP tools, of which 23 can execute shell commands,
read/write files, issue HTTP requests, probe the host, or capture live streams.
Leaving them advertised would let a P2 run solve the task without looking at
pixels, which is not the behaviour under test.

This wrapper strips the FastMCP registry down to the 16 recorded-video visual
tools before the stdio server starts. It is the same established protocol used
in BM01 SO-01/SO-02; it does not touch the frozen watch-skill source tree.

Run with `--self-check` to print the before/after tool inventory and exit.
"""
from __future__ import annotations

import argparse
import asyncio
import json

# Imported for their side effect: the server module expects these providers to
# resolve their native libraries at import time.
import scipy.linalg.blas  # noqa: F401
import imagehash  # noqa: F401
import cv2  # noqa: F401
import scenedetect  # noqa: F401
import rapidocr  # noqa: F401

from watch_skill.surfaces.mcp import server as ws_server  # noqa: E402

# The 16 tools that only read a recorded video and return frames/measurements.
PURE_VISUAL_ALLOWLIST = frozenset(
    {
        # core recorded-video viewing and localization
        "watch_video",
        "ask_video",
        "get_moment",
        "extract_chapters",
        "extract_bug_report",
        "analyze_hook",
        # index / library / job state
        "list_videos",
        "search_videos",
        "library_overview",
        "library_synthesize",
        "check_source",
        "get_status",
        "cancel_job",
        # read-only planning / feedback / stats
        "execution_plan",
        "report_mistake",
        "stats",
    }
)


def apply_pure_visual_isolation() -> dict:
    before = {tool.name for tool in asyncio.run(ws_server.mcp.list_tools())}
    removed = sorted(before - PURE_VISUAL_ALLOWLIST)
    for name in removed:
        ws_server.mcp.local_provider.remove_tool(name)
    after = {tool.name for tool in asyncio.run(ws_server.mcp.list_tools())}
    missing = sorted(PURE_VISUAL_ALLOWLIST - after)
    extra = sorted(after - PURE_VISUAL_ALLOWLIST)
    assert not missing, f"pure-visual allowlist tool missing: {missing}"
    assert not extra, f"non-allowlisted tool survived: {extra}"
    return {
        "before_count": len(before),
        "after_count": len(after),
        "removed_count": len(removed),
        "allowed": sorted(after),
        "removed": removed,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Print the pure-visual filtering summary and exit without serving.",
    )
    args = parser.parse_args()
    summary = apply_pure_visual_isolation()
    if args.self_check:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return
    ws_server.main()


if __name__ == "__main__":
    main()
