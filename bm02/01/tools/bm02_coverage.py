"""Extract the source-frame timestamps a product actually delivered.

Each product reports timing differently:

* **C (VisuReach)** — native frames carry `pts=<ticks>` on each delivered frame
  line, with `time_base=1/1000`.
* **P1 (storyboard)** — delivers a packed contact sheet with an explicit
  `window="lo-hi"` coverage bound and a timestamped index; individual cell
  times appear as `MM:SS.SS`.
* **P2 (watch-skill)** — delivers frames plus a report listing `t=MM:SS` per
  frame and `[MM:SS]` OCR rows.

Design rule: **only unambiguous frame-time syntax counts.** Explicit `pts=`,
`MM:SS` clock times, and storyboard `window=` bounds are frame-clock syntax.
A bare "6.0s" in prose (e.g. "largest gap 6.0s") is *not* a frame time and is
deliberately not matched, because admitting it would let a text gap masquerade
as visual coverage.

A timestamp is only counted when it came from a tool result that actually
attached at least one image, so a text-only mention of a time can never be
mistaken for something the agent saw.

Units: integer source PTS in milliseconds (the video's `time_base` is `1/1000`).
"""
from __future__ import annotations

import re

# MM:SS or MM:SS.sss — a frame clock, never a prose number.
_MMSS = re.compile(r"(?<![\d:])(\d{1,2}):([0-5]\d)(?:\.(\d{1,3}))?(?![\d:])")
# C: exact source PTS in ticks.
_PTS = re.compile(r"pts=(\d{1,9})")
# P1: the interval a storyboard/zoom actually covers.
_WINDOW = re.compile(r"window=\"?(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\"?")
# P1/P2: explicit per-frame list entries such as "t=00:01" are covered by _MMSS.

DEFAULT_DURATION_MS = 24_000
# The last decodable PTS sits below `duration_s` by more than one frame on this
# clip (last_pts = 23920 ms of a 24000 ms container), so a window that ends
# within the final second is the whole video, not a sub-window.
DEFAULT_SAMPLE_SLACK_MS = 1000


def _mmss_to_ms(minutes: str, seconds: str, fraction: str | None) -> int:
    total = int(minutes) * 60 + int(seconds)
    if fraction:
        return total * 1000 + int((fraction + "00")[:3])
    return total * 1000


def timestamps_from_text(text: str) -> set[int]:
    """Every unambiguous frame timestamp (ms) stated in one tool result."""
    found: set[int] = set()
    for match in _PTS.finditer(text):
        found.add(int(match.group(1)))
    for match in _MMSS.finditer(text):
        found.add(_mmss_to_ms(match.group(1), match.group(2), match.group(3)))
    for match in _WINDOW.finditer(text):
        for value in match.groups():
            found.add(int(round(float(value) * 1000)))
    return found


def delivered_timestamps(result: dict) -> tuple[set[int], dict]:
    """Union of frame timestamps reported by *image-bearing* tool results."""
    union: set[int] = set()
    provenance: list[dict] = []
    for tool_result in result.get("tool_results", []):
        if not tool_result.get("images"):
            continue
        stamps = timestamps_from_text(tool_result.get("text") or "")
        union |= stamps
        provenance.append(
            {
                "tool": tool_result.get("tool"),
                "images": tool_result.get("images"),
                "timestamps_found": len(stamps),
            }
        )
    return union, {
        "rule": "timestamps parsed only from tool results that attached images",
        "contributing_tool_results": provenance,
    }


def duration_ms(result: dict) -> int:
    seconds = result.get("media_duration_s")
    return int(round(float(seconds) * 1000)) if seconds else DEFAULT_DURATION_MS


def coverage(stamps_ms: set[int], lo_ms: int, hi_ms: int, total_ms: int) -> dict:
    """Did the observer actually look inside this ground-truth evidence window?

    A window spanning the entire video is satisfied by any delivered frame: for a
    static scene, one look is one look at every part of it. A *sub-window* is
    only satisfied by a delivered timestamp that physically falls inside it, so
    an agent that never sampled the 8-12 s region cannot claim coverage of it.
    """
    # A ground-truth window whose upper bound reaches the end of the clip is the
    # whole video. The last decodable PTS is legitimately below `duration_s`
    # (23920 ms of a 24000 ms container), so an exact equality can never hold.
    is_full = lo_ms <= 0 and hi_ms >= total_ms - DEFAULT_SAMPLE_SLACK_MS
    inside = sorted(t for t in stamps_ms if lo_ms <= t <= hi_ms)
    if is_full:
        return {
            "covered": bool(stamps_ms),
            "in_window_count": len(inside),
            "window_ms": [lo_ms, hi_ms],
            "rule": "full_video_window_satisfied_by_any_delivery",
        }
    return {
        "covered": bool(inside),
        "in_window_count": len(inside),
        "window_ms": [lo_ms, hi_ms],
        "rule": "requires_a_delivered_timestamp_inside_the_window",
    }
