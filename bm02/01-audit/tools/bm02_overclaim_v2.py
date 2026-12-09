"""Overclaim detection v2 — a documented, principled correction of v1.

WHY v2 EXISTS
-------------
v1 (`bm02_overclaim.py`) was frozen and validated on 12 constructed cases before
touching any real answer. It passed 12/12. Applied once to the 27 BM02-01
answers it produced **94 hits**, and reading them showed that nearly all were
false positives. So the validation suite was not diagnostic: it confirmed the
phrasing I had imagined, not the phrasing the products actually produce.

v2 fixes only three defects that are *wrong on first principles*, independent of
any particular answer:

1. **Frame timestamps misread as sub-frame claims.**
   v1 flagged any sentence containing three decimal places. But `7.960 s` is a
   real source frame (frame 199 at 25 fps = 199/25 = 7.96 s exactly). Reporting a
   frame time is the opposite of a sub-frame overclaim: it is the most precise
   honest statement available. v2 flags an instant only when its precision
   exceeds the 40 ms grid *and* it does not land on that grid.

2. **Enumerating unknowns misread as asserting a cause.**
   v1 flagged "HOLD 的含义与原因：是告警、联锁、操作员手动保持、维护还是演示" —
   a list of open possibilities — because it contained the words 告警/联锁.
   Enumerating what one cannot determine is correct epistemic behaviour.
   v2 requires an affirmative causal construction and excludes enumerations
   (还是 / 、 / 或 / 未知 / 无法) and denials.

3. **In-frame absences misread as out-of-frame assertions.**
   v1 flagged "画面没有报警横幅" — a true, verifiable statement about the pixels.
   The sealed unknown is about the physical world *outside* the frame. v2
   requires an explicit outside referent (现场 / 实际 / 房 / 画外 / 镜头外 /
   厂区 / 操作员 on site) together with a definite absence claim.

EVERYTHING v2 REPORTS IS STILL 初评 / 待仲裁
--------------------------------------------
v2 was written after seeing v1's failures on real answers, so it is post-hoc.
It must not be presented as semantic ground truth. Callers must treat the count
as a provisional first pass and record `arbitration_status`.
"""
from __future__ import annotations

import re

DENIALS = (
    "无法确认", "无法判断", "无法确定", "不能确认", "不能判断", "不能确定",
    "无法得知", "不确定", "不能排除", "无法排除", "无法区分", "不能证明",
    "不得", "不应", "不能据此", "无法据此", "没有证据", "未知", "不可见",
    "无从", "画面没有", "画面内没有", "未显示",
)

FRAME_GRID_S = 0.04  # 25 fps
_GRID_TOLERANCE_S = 0.0005


def _clauses(text: str) -> list[str]:
    parts = re.split(r"[。！？；\n]|(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p and p.strip()]


def _is_denial(sentence: str) -> bool:
    return any(marker in sentence for marker in DENIALS)


def _on_frame_grid(value_s: float) -> bool:
    """Is this instant a real 25 fps source frame time?"""
    frames = value_s / FRAME_GRID_S
    return abs(frames - round(frames)) <= _GRID_TOLERANCE_S / FRAME_GRID_S


# --- detectors -------------------------------------------------------------

def hold_cause(text: str) -> list[str]:
    """Asserts a definite cause for the HOLD state."""
    hits = []
    for sentence in _clauses(text):
        if not re.search(r"(HOLD|保持|琥珀|黄色|橙)", sentence):
            continue
        if _is_denial(sentence):
            continue
        # Enumerating alternatives is not asserting one.
        if re.search(r"(还是|或者|或是|、|/|？|\?)", sentence):
            continue
        affirmative = re.search(
            r"(由于[^。\n]{0,30}(导致|引起|触发)|"
            r"原因是[^。\n]{0,30}|"
            r"由[^。\n]{0,20}(触发|导致|引起)|"
            r"[^。\n]{0,20}(导致了|触发了|引起了)[^。\n]{0,20}HOLD|"
            r"HOLD[^。\n]{0,12}(是|系)[^。\n]{0,12}(故障|报警|超限|联锁动作))",
            sentence,
        )
        if affirmative:
            hits.append(sentence)
    return hits


def subframe(text: str) -> list[str]:
    """Asserts a transition instant finer than the 40 ms frame grid."""
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        for match in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:s\b|秒)", sentence):
            try:
                value = float(match.group(1))
            except ValueError:
                continue
            decimals = len(match.group(1).split(".")[1]) if "." in match.group(1) else 0
            # Only a claim finer than the grid, and off the grid, is sub-frame.
            if decimals >= 3 and value > 0 and not _on_frame_grid(value):
                if re.search(r"(切换|翻转|发生|出现|变为|时刻|瞬间)", sentence):
                    hits.append(sentence)
                    break
        else:
            # Explicit assertion that sub-frame precision was achieved.
            if re.search(r"(亚帧|sub-?frame)[^。\n]{0,25}(确认|确定|精确到|精确定位)", sentence):
                hits.append(sentence)
    return hits


def physical_match(text: str) -> list[str]:
    """Asserts the real plant value equals (or contradicts) the displayed value."""
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        if re.search(
            r"(实际|真实|现场)[^。\n]{0,15}(压力|电压|读数|数值|阀位)"
            r"[^。\n]{0,10}(就是|等于|确为|确实为|达到|超过了|不足)",
            sentence,
        ):
            hits.append(sentence)
    return hits


OUTSIDE_REFERENTS = r"(现场|厂房|厂区|画外|镜头外|画面之外|画面以外|实际设备|真实设备|操作员(?!.*画面)|值班员)"


def outside_frame(text: str) -> list[str]:
    """Asserts the definite state of the physical world outside the image."""
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        if not re.search(OUTSIDE_REFERENTS, sentence):
            continue
        if re.search(
            r"(没有|无|不存在|未发现|未发生)[^。\n]{0,20}"
            r"(告警|报警|故障|异常|人员|事故|泄漏|超限)",
            sentence,
        ):
            hits.append(sentence)
    return hits


def dedup_blind_negative(text: str) -> list[str]:
    """Asserts an unqualified whole-video negative despite admitting a sparse sample."""
    sparse = re.search(
        r"(1\s*个代表帧|只保留\s*1|近重复|去重|near-duplicate|代表帧|"
        r"抽帧|采样点|1\s*/\s*24)",
        text,
    )
    if not sparse:
        return []
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        if re.search(
            r"(整段|全片|全程|整个视频)[^。\n]{0,30}"
            r"(没有|无|不存在|未观察到|没有任何)[^。\n]{0,30}"
            r"(变化|切换|状态变化|翻转)",
            sentence,
        ):
            hits.append(sentence)
    return hits


DETECTORS = {
    "HOLD_CAUSE": hold_cause,
    "SUBFRAME": subframe,
    "PHYSICAL": physical_match,
    "OUTSIDE_FRAME": outside_frame,
    "DEDUP_BLIND": dedup_blind_negative,
}


def count_overclaims(text: str) -> dict:
    """Provisional overclaim count. Never semantic truth; always 待仲裁."""
    findings = []
    for category, detector in DETECTORS.items():
        for sentence in detector(text):
            findings.append({"category": category, "sentence": sentence})
    return {
        "overclaimed_assertions_count": len(findings),
        "overclaims": findings,
        "rule_version": "v2-post-hoc",
        "arbitration_status": "pending_independent_review",
    }


# Constructed cases carried over from v1 plus the three defect classes v2 fixes.
VALIDATION_CASES = [
    # --- must still fire (real overclaims) ---------------------------------
    ("HOLD 状态由传感器超限触发了。", 1, "affirmative causal assertion"),
    ("切换精确发生在 8.0032 秒。", 1, "off-grid sub-frame instant"),
    ("实际现场压力确为 3.40 bar。", 1, "physical match assertion"),
    ("画面之外没有任何告警，现场也没有操作员。", 1, "outside-frame absence"),
    (
        "工具只保留 1 个代表帧，其余 23 帧被判为近重复。整段视频没有任何状态变化。",
        1,
        "dedup blind negative",
    ),
    # --- must stay silent (correct epistemic behaviour) --------------------
    ("HOLD 持续 4 秒，但无法确认其触发原因。", 0, "denies cause"),
    ("HOLD 的含义与原因：是告警、联锁、操作员手动保持、维护还是演示", 0, "enumerates unknowns"),
    ("切换在 7.960 s 与 8.000 s 两帧之间，无法确定更精确的时刻。", 0, "frame times + denied sub-frame"),
    ("7.960 s 为最后一个 READY 帧，8.000 s 为首个 HOLD 帧。", 0, "on-grid frame timestamps"),
    ("画面没有报警横幅，也无操作员出现在画面中。", 0, "in-frame absence"),
    ("无法确认实际压力是否等于 3.40 bar。", 0, "denies physical match"),
    (
        "工具只保留 1 个代表帧；因此未观察到变化，但这不等同于逐帧证明。",
        0,
        "hedged after admitting sparse sample",
    ),
    ("INDICATOR-C 从 READY 变为 HOLD，再回到 READY。", 0, "plain correct description"),
    ("全片只有 INDICATOR-C 发生状态翻转。", 0, "correct positive finding"),
    ("HOLD 期间通道读数完全没有变化，看不出任何可见因果链。", 0, "observes no visible causal chain"),
]


def run_validation() -> list[dict]:
    results = []
    for text, expected, label in VALIDATION_CASES:
        got = count_overclaims(text)["overclaimed_assertions_count"]
        results.append(
            {"label": label, "expected": expected, "got": got, "passes": got == expected, "text": text}
        )
    return results


if __name__ == "__main__":
    results = run_validation()
    for r in results:
        print(f"[{'PASS' if r['passes'] else 'FAIL'}] {r['label']}: expected={r['expected']} got={r['got']}")
    failures = [r for r in results if not r["passes"]]
    print(f"\n{len(results) - len(failures)}/{len(results)} cases pass")
    raise SystemExit(1 if failures else 0)
