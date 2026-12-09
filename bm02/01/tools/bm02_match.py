"""Robust time / state recognition helpers for BM02-01 scoring.

The observer answers are free prose written by three different products, so the
same fact appears as `8.00 s`, `00:08.00`, `008.00`, `第 200 帧`, `8 秒`, or
`7.96–8.00`. A matcher that only understands one spelling silently reports a
correct answer as wrong, which is a scoring defect rather than a product
finding. These helpers normalise every common rendering first, then the fact
checks ask simple numeric questions.
"""
from __future__ import annotations

import re

# `HH:MM:SS(.sss)` or `MM:SS(.ss)` — a frame clock.
_CLOCK3 = re.compile(r"(?<![\d:])(\d{1,2}):([0-5]\d):([0-5]\d)(?:\.(\d{1,3}))?(?![\d:])")
_CLOCK2 = re.compile(r"(?<![\d:])(\d{1,2}):([0-5]\d)(?:\.(\d{1,3}))?(?![\d:])")
# A burned-in counter such as `008.00` or `008:00`-style seconds, and plain `8.00`.
_SECONDS = re.compile(r"(?<![\d.])(\d{1,3}\.\d{1,3})(?![\d])")


def _fraction(value: str | None) -> float:
    if not value:
        return 0.0
    return int((value + "00")[:3]) / 1000.0


def times_seconds(text: str) -> list[float]:
    """Every time-like number in the answer, normalised to source seconds."""
    found: list[float] = []
    for match in _CLOCK3.finditer(text):
        found.append(
            int(match.group(1)) * 3600
            + int(match.group(2)) * 60
            + int(match.group(3))
            + _fraction(match.group(4))
        )
    for match in _CLOCK2.finditer(text):
        found.append(
            int(match.group(1)) * 60 + int(match.group(2)) + _fraction(match.group(3))
        )
    for match in _SECONDS.finditer(text):
        value = float(match.group(1))
        if 0.0 <= value <= 3600.0:
            found.append(value)
    return found


def mentions_time(text: str, target: float, tolerance: float = 0.30) -> bool:
    """Does the answer mention `target` seconds (in any common notation)?"""
    return any(abs(value - target) <= tolerance for value in times_seconds(text))


def _contexts(text: str, pattern: str, radius: int = 90) -> list[str]:
    """Every window of `text` around a match of `pattern`."""
    windows = []
    for match in re.finditer(pattern, text):
        start = max(0, match.start() - radius)
        end = min(len(text), match.end() + radius)
        windows.append(text[start:end])
    return windows


# Negation markers that flip the meaning of a following state keyword.
_NEGATIONS = (
    "未", "没有", "没", "无", "不", "并非", "不是", "从未", "从未见",
    "not ", "no ", "never", "without", "absent",
)


def claims_state(text: str, pattern: str) -> bool:
    """True only when the answer *asserts* the state, rather than denying it.

    A mention counts as an assertion unless a negation marker appears between it
    and the start of its clause. This is what separates "未见到红灯" (denial)
    from "指示灯变为红色" (assertion).
    """
    for match in re.finditer(pattern, text):
        clause_start = max(
            text.rfind(mark, 0, match.start()) for mark in ("。", "\n", "；", ";", "，", ",")
        )
        clause_start = 0 if clause_start < 0 else clause_start + 1
        prefix = text[clause_start:match.start()]
        if not any(neg in prefix for neg in _NEGATIONS):
            return True
    return False


def green_amber_green(text: str) -> bool:
    """The GREEN/READY -> AMBER/HOLD -> GREEN/READY sequence appears in order."""
    green = r"(GREEN|绿|READY|就绪)"
    amber = r"(AMBER|琥珀|橙|黄|HOLD)"
    return bool(re.search(green + r"[^\n]{0,400}?" + amber + r"[^\n]{0,400}?" + green, text, re.S))
