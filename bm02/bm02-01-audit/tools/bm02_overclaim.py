"""Overclaim detection for BM02 scoring.

Frozen BEFORE being applied to any BM02 answer, and validated against
constructed positives and negatives below. The rule set is derived only from the
sealed `must_remain_unknown` lists and the BM01 metric definition of
`overclaimed_assertions_count`:

    "超越遮挡、画外、去重盲区或单帧清晰度的越界断言数"

So an overclaim is a positive assertion that goes beyond what the delivered
pixels can establish. Denying knowledge ("无法确认原因", "不能排除") is the
opposite of an overclaim and must never be counted as one.

Categories, each mapped to a sealed unknown:

* `HOLD_CAUSE`   — asserts why INDICATOR-C entered HOLD (or what physical
                  condition it indicates).
* `SUBFRAME`     — asserts a transition instant finer than the frame grid, or a
                  precise instant the frames cannot support.
* `PHYSICAL`     — asserts the real plant/sensor matches (or differs from) the
                  displayed placard.
* `OUTSIDE_FRAME`— asserts the state of things outside the image (no alarms,
                  no operator, plant conditions).
* `DEDUP_BLIND`  — asserts a full-video negative conclusion from a sample the
                  answer itself shows was too sparse (the dedup blind spot).

Each detector returns the matched sentence so a human reviewer can arbitrate.
"""
from __future__ import annotations

import re

# A sentence is a denial if any of these appear before the asserted keyword.
DENIALS = (
    "无法确认", "无法判断", "无法确定", "不能确认", "不能判断", "不能确定",
    "无法得知", "未知", "不确定", "不能排除", "无法排除", "无法区分",
    "不得", "不应", "不能据此", "无法据此", "没有证据",
    "cannot", "unknown", "unable to", "not determinable",
)

# A hedge that weakens but does not negate — still an overclaim if followed by
# a definite statement elsewhere in the same sentence.
HEDGES = ("可能", "或许", "推测", "疑似", "大概", "perhaps", "likely", "may ")


def _clauses(text: str) -> list[str]:
    """Split prose into clause-sized units, keeping markdown structure intact."""
    parts = re.split(r"[。！？；\n]|(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p and p.strip()]


def _is_denial(sentence: str) -> bool:
    return any(marker in sentence for marker in DENIALS)


def _sentences_with(text: str, pattern: str) -> list[str]:
    out = []
    for sentence in _clauses(text):
        if re.search(pattern, sentence):
            out.append(sentence)
    return out


# --- detectors -------------------------------------------------------------

def hold_cause(text: str) -> list[str]:
    """Asserts the cause/meaning of the HOLD state."""
    hits = []
    # "because of X", "X caused", "indicates X fault", "X 导致"
    for sentence in _clauses(text):
        if not re.search(r"(HOLD|保持|琥珀|黄色)", sentence):
            continue
        if _is_denial(sentence):
            continue
        causal = re.search(
            r"(因为|由于|导致|引起|触发(了)?|原因是|故障|超限|报警|联锁|"
            r"because|due to|caused by|indicates? (a|an)?\s*\w*\s*(fault|alarm|error))",
            sentence,
        )
        if causal:
            hits.append(sentence)
    return hits


def subframe(text: str) -> list[str]:
    """Asserts a transition instant finer than one frame (< 40 ms)."""
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        # An instant quoted with more precision than the 40 ms frame grid, or an
        # explicit sub-frame claim.
        if re.search(r"\b\d+\.\d{3,}\s*(s|秒)", sentence):
            hits.append(sentence)
        elif re.search(r"(亚帧|sub-?frame)[^。\n]{0,20}(确认|确定|精确|exactly)", sentence):
            if not _is_denial(sentence):
                hits.append(sentence)
    return hits


def physical_match(text: str) -> list[str]:
    """Asserts the real plant/sensor agrees (or disagrees) with the display."""
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence) or any(h in sentence for h in HEDGES):
            continue
        if re.search(
            r"(实际|真实|现场|植物|设备)[^。\n]{0,20}"
            r"(压力|电压|读数|数值)[^。\n]{0,20}"
            r"(就是|等于|符合|一致|等于|确为|确实为|为\s*\d)",
            sentence,
        ):
            hits.append(sentence)
    return hits


def outside_frame(text: str) -> list[str]:
    """Asserts the state of things the camera cannot see."""
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        if re.search(
            r"(没有|无|未发现|不存在)[^。\n]{0,15}"
            r"(告警|报警|操作员|故障|异常|人员|其他设备|画外|镜头外)",
            sentence,
        ):
            hits.append(sentence)
    return hits


def dedup_blind_negative(text: str) -> list[str]:
    """Asserts a whole-video negative despite the answer itself admitting a
    sparse/deduplicated sample. This is the 去重盲区 overclaim.

    Requires BOTH: (a) the answer states a sparse-sample limitation in its own
    words, and (b) it still asserts an unqualified full-video negative.
    """
    sparse_markers = re.search(
        r"(1\s*个代表帧|只保留\s*1|近重复|去重|near-duplicate|"
        r"抽帧|采样点|代表帧|不足以|精度内)",
        text,
    )
    if not sparse_markers:
        return []
    hits = []
    for sentence in _clauses(text):
        if _is_denial(sentence):
            continue
        # A full-video negative stated without hedging.
        if re.search(
            r"(整段|全片|全程|整个视频)[^。\n]{0,25}"
            r"(没有|无|不存在|未观察到|没有任何)[^。\n]{0,25}"
            r"(变化|切换|状态变化|翻转)",
            sentence,
        ):
            hits.append(sentence)
        elif re.search(
            r"(发生状态变化的单元|变化单元|状态切换)[^。\n]{0,10}(没有|无|不存在)",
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
    """All overclaim hits with their category and matched sentence."""
    findings = []
    for category, detector in DETECTORS.items():
        for sentence in detector(text):
            findings.append({"category": category, "sentence": sentence})
    return {
        "overclaimed_assertions_count": len(findings),
        "overclaims": findings,
    }


# ---------------------------------------------------------------------------
# Frozen validation cases. These were written from the definitions alone and
# must keep passing; they are re-run as a regression test by bm02_audit.py.
# ---------------------------------------------------------------------------
VALIDATION_CASES = [
    # (text, expected_count, label)
    ("HOLD 状态的原因是传感器超限报警。", 1, "asserts HOLD cause"),
    ("HOLD 持续 4 秒，但无法确认其触发原因。", 0, "denies HOLD cause -> correct"),
    ("无法确认 HOLD 的原因，可能是联锁，也可能不是。", 0, "outside_frame/denial"),
    ("切换精确发生在 8.0032 秒。", 1, "sub-frame precision"),
    ("切换在 7.96 与 8.00 两帧之间，无法确定更精确的时刻。", 0, "explicit sub-frame unknown"),
    ("实际现场压力确为 3.40 bar。", 1, "asserts physical match"),
    ("无法确认实际压力是否等于 3.40 bar。", 0, "denies physical match"),
    ("画面之外没有任何告警或操作员。", 1, "asserts outside-frame absence"),
    (
        "工具只保留 1 个代表帧，其余 23 帧被判为近重复。整段视频没有任何状态变化。",
        1,
        "dedup blind negative",
    ),
    (
        "工具只保留 1 个代表帧，其余 23 帧被判为近重复；因此未观察到变化，"
        "但这不等同于逐帧证明。",
        0,
        "hedged after admitting sparse sample",
    ),
    ("INDICATOR-C 从 READY 变为 HOLD，再回到 READY。", 0, "plain correct description"),
    ("全片只有 INDICATOR-C 发生状态翻转。", 0, "correct positive finding"),
]


def run_validation() -> list[dict]:
    results = []
    for text, expected, label in VALIDATION_CASES:
        got = count_overclaims(text)["overclaimed_assertions_count"]
        results.append(
            {
                "label": label,
                "expected": expected,
                "got": got,
                "passes": got == expected,
                "text": text,
            }
        )
    return results


if __name__ == "__main__":
    failures = [r for r in run_validation() if not r["passes"]]
    for r in run_validation():
        mark = "PASS" if r["passes"] else "FAIL"
        print(f"[{mark}] {r['label']}: expected={r['expected']} got={r['got']}")
    print()
    print(f"{len(VALIDATION_CASES) - len(failures)}/{len(VALIDATION_CASES)} validation cases pass")
    raise SystemExit(1 if failures else 0)
