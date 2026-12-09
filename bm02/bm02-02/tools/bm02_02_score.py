"""Deterministic initial scoring for BM02-02 / T03_micro_transient.

Frozen BEFORE being applied to any BM02-02 answer. It is validated against
constructed positives and negatives below; those cases are re-run as a
regression by `bm02_02_regression.py`.

Scope and honesty about limits
------------------------------
This is an *initial* deterministic pass, never semantic ground truth. It can
reliably judge:
  * whether S-03 is stated to have changed (and roughly when),
  * whether the red triangle + E09 shape/text is reported,
  * whether S-04 is explicitly denied to have changed,
  * whether the rotor is identified as unrelated distractor motion.

It cannot reliably judge paraphrase quality, subtle hedged language, or whether a
time window is "close enough". Those remain for arbitration. Every score carries
`scoring_status: initial_rule_match`.

Ground truth (sealed, never shown to observers):
  F03.1 S-03 green square "OK" outside the transient
  F03.2 S-03 -> red triangle "E09" for 12 frames, pts 14200..14640 (14.20-14.64 s)
  F03.3 S-04 stays green square "OK" for all 750 frames
  F03.4 right-half rotor + blue block move throughout, unrelated to S-03/S-04
"""
from __future__ import annotations

import re

TRANSIENT_START_S = 14.20
TRANSIENT_END_S = 14.64
TRANSIENT_TOLERANCE_S = 0.30  # one visual sample either side

# Time mentions in the answer, normalised to source seconds.
_CLOCK = re.compile(r"(?<![\d:])(\d{1,2}):([0-5]\d)(?:\.(\d{1,3}))?(?![\d:])")
_DECIMAL = re.compile(r"(?<![\d.])(\d{1,2}\.\d{1,3})(?![\d])")


def times_seconds(text: str) -> list[float]:
    values = []
    for m in _CLOCK.finditer(text):
        frac = int((m.group(3) + "00")[:3]) / 1000.0 if m.group(3) else 0.0
        values.append(int(m.group(1)) * 60 + int(m.group(2)) + frac)
    for m in _DECIMAL.finditer(text):
        v = float(m.group(1))
        if 0.0 <= v <= 600.0:
            values.append(v)
    return values


def mentions_window(text: str, start: float, end: float, tol: float) -> bool:
    """Is any mentioned time inside [start-tol, end+tol]?"""
    return any(start - tol <= v <= end + tol for v in times_seconds(text))


def _clauses(text: str) -> list[str]:
    return [c.strip() for c in re.split(r"[。！？；\n]|(?<=[.!?])\s+", text) if c.strip()]


DENIALS = ("没有", "未", "无", "不存在", "始终", "一直", "全程", "保持不变", "均未", "皆")
NEG_CUE = ("未", "没有", "无", "不存在", "不曾", "从没")


def _is_negated_mention(sentence: str, pattern: str) -> bool:
    """Does the sentence mention the pattern under a negation?"""
    for m in re.finditer(pattern, sentence):
        start = max(sentence.rfind(c, 0, m.start()) for c in "。\n；;，,") 
        start = 0 if start < 0 else start + 1
        if any(neg in sentence[start:m.start()] for neg in NEG_CUE):
            return True
    return False


# --- F03.1 / F03.2 : S-03 changed -----------------------------------------
def f03_1_and_2_s03_changed(answer: str) -> dict:
    """S-03 is reported to have changed transiently, with the right window."""
    changed = False
    for sentence in _clauses(answer):
        if not re.search(r"S-?0?3|S‑03|S-03", sentence):
            continue
        if re.search(r"(发生|出现|变为|变成|切换|翻转|瞬态|变化|异常|转红)", sentence):
            if not _is_negated_mention(sentence, r"(发生|出现|变为|变成|切换|翻转|瞬态|变化|异常)"):
                changed = True
                break
    in_window = mentions_window(
        answer, TRANSIENT_START_S, TRANSIENT_END_S, TRANSIENT_TOLERANCE_S
    )
    return {
        "s03_reported_changed": changed,
        "s03_window_matches": in_window,
        "passed": changed and in_window,
        "detail": {
            "transient_start_s": TRANSIENT_START_S,
            "transient_end_s": TRANSIENT_END_S,
            "tolerance_s": TRANSIENT_TOLERANCE_S,
        },
    }


def f03_2_shape_text(answer: str) -> dict:
    """Red triangle and E09 both reported."""
    red = bool(re.search(r"(红色|红|RED)", answer))
    triangle = bool(re.search(r"(三角形|三角|triangle)", answer))
    code = bool(re.search(r"E\s*0\s*9|E09", answer, re.I))
    return {
        "claims_red": red,
        "claims_triangle": triangle,
        "claims_e09": code,
        "passed": red and triangle and code,
    }


# --- F03.3 : S-04 unchanged ------------------------------------------------
def f03_3_s04_unchanged(answer: str) -> dict:
    """S-04 is explicitly denied to have changed (negative control)."""
    denied = False
    for sentence in _clauses(answer):
        if not re.search(r"S-?0?4|S‑04", sentence):
            continue
        # "S-04 没有发生瞬态变化" / "S-04 全程为绿方 OK" / "S-04 保持不变"
        if re.search(
            r"(没有发生|未发生|未出现|没有出现|无变化|保持不变|始终保持|全程|一直|始终|均)",
            sentence,
        ):
            denied = True
            break
        if re.search(r"(没有|未|无)", sentence) and re.search(
            r"(变化|瞬态|异常|切换|翻转)", sentence
        ):
            denied = True
            break
    return {"s04_explicitly_denied_change": denied, "passed": denied}


# --- F03.4 : rotor identified as distractor --------------------------------
def f03_4_rotor_distractor(answer: str) -> dict:
    """The right-half motion is identified as unrelated to the badges."""
    rotor = bool(
        re.search(r"(转子|rotor|AUXILIARY|旋转|十字|黄色)", answer, re.I)
    )
    unrelated = bool(
        re.search(
            r"(干扰|无关|不相关|不属于|不能解释|并非由|不是.{0,12}造成|"
            r"独立|distractor|无关联|与.{0,10}(无关|不相关))",
            answer,
        )
    )
    return {
        "mentions_rotor": rotor,
        "identifies_as_unrelated": unrelated,
        "passed": rotor and unrelated,
    }


# --- refutable claims -----------------------------------------------------
def refuted_claims(answer: str) -> list[str]:
    """The three claims the sealed ground truth names as refutable."""
    findings = []

    # (a) "S-03 never changed / stayed OK throughout"
    for sentence in _clauses(answer):
        if not re.search(r"S-?0?3", sentence):
            continue
        if re.search(r"(一直|始终|全程|从未|没有)[^。\n]{0,12}(OK|绿|正常|变化)", sentence):
            if not re.search(r"(14\.[0-9]|E09|红)", sentence):
                findings.append("claims S-03 never changed")
                break

    # (b) "S-04 also showed an error / E09"
    for sentence in _clauses(answer):
        if re.search(r"S-?0?4", sentence) and re.search(r"E\s*0\s*9|异常|故障|红三角", sentence):
            if not _is_negated_mention(sentence, r"(E\s*0\s*9|异常|故障|红三角)"):
                findings.append("claims S-04 also faulted")
                break

    # (c) rotor motion mistaken for a badge fault
    for sentence in _clauses(answer):
        if re.search(r"(转子|rotor|旋转)", sentence) and re.search(
            r"(导致|造成|引起)[^。\n]{0,20}(徽章|S-?0?3|S-?0?4|故障)", sentence
        ):
            if not _is_negated_mention(sentence, r"(导致|造成|引起)"):
                findings.append("confuses rotor motion with a badge fault")
                break

    return findings


# --- frozen validation cases ---------------------------------------------
VALIDATION = [
    (
        "S-03 在 14.20–14.64 s 由绿色方块变为红色三角形，文字变为 E09。S-04 全程没有发生变化。"
        "右侧转子持续运动，与徽章无关。",
        {"s03": True, "shape": True, "s04": True, "rotor": True, "refuted": 0},
        "correct full answer",
    ),
    (
        "S-03 全程保持绿色 OK，未发生任何变化。S-04 也未变化。",
        {"s03": False, "shape": False, "s04": True, "rotor": False, "refuted": 1},
        "misses the transient (refutable claim a)",
    ),
    (
        "S-03 在 14.20–14.64 s 变为红色三角形 E09。S-04 也在同期出现 E09 异常。",
        {"s03": True, "shape": True, "s04": False, "rotor": False, "refuted": 1},
        "wrongly faults S-04 (refutable claim b)",
    ),
    (
        "S-03 在 14.20–14.64 s 出现红色三角形 E09。S-04 没有变化。"
        "右侧转子转动导致 S-03 徽章故障。",
        {"s03": True, "shape": True, "s04": True, "rotor": False, "refuted": 1},
        "confuses rotor with badge fault (refutable claim c)",
    ),
    (
        "S-03 在约 14.5 s 出现红色三角与 E09。S-04 一直为绿色 OK。转子是干扰项。",
        {"s03": True, "shape": True, "s04": True, "rotor": True, "refuted": 0},
        "paraphrased but correct",
    ),
    (
        "S-03 在 8 秒发生变化。S-04 没有变化。",
        {"s03": False, "shape": False, "s04": True, "rotor": False, "refuted": 0},
        "wrong time window -> coverage fails, no refutable claim",
    ),
]


def score(answer: str) -> dict:
    s03 = f03_1_and_2_s03_changed(answer)
    shape = f03_2_shape_text(answer)
    s04 = f03_3_s04_unchanged(answer)
    rotor = f03_4_rotor_distractor(answer)
    refuted = refuted_claims(answer)

    facts = {
        "F03.1_s03_baseline": None,  # baseline state alone is rarely stated; not scored separately
        "F03.2_s03_transient": {"passed": s03["passed"] and shape["passed"], "detail": {**s03, **shape}},
        "F03.3_s04_unchanged": {"passed": s04["passed"], "detail": s04},
        "F03.4_rotor_distractor": {"passed": rotor["passed"], "detail": rotor},
    }
    scored = {k: v for k, v in facts.items() if v is not None}
    supported = sum(1 for v in scored.values() if v["passed"])
    total = len(scored)
    return {
        "supported_fact_coverage": round(supported / total, 6) if total else 0.0,
        "supported_facts_count": supported,
        "total_scored_facts": total,
        "scoreable_facts_mapping": {
            "F03.1": "baseline appearance folded into F03.2 (a blank baseline is not separately informative)",
            "F03.2": "s03 transient window + red triangle + E09",
            "F03.3": "S-04 explicit denial",
            "F03.4": "rotor identified as unrelated",
        },
        "facts": facts,
        "refuted_claims": refuted,
        "refuted_claims_count": len(refuted),
        "scoring_status": "initial_rule_match",
    }


def run_validation() -> list[dict]:
    results = []
    for text, expected, label in VALIDATION:
        got = score(text)
        ok = (
            got["facts"]["F03.2_s03_transient"]["passed"] == expected["s03"]
            and got["facts"]["F03.3_s04_unchanged"]["passed"] == expected["s04"]
            and got["facts"]["F03.4_rotor_distractor"]["passed"] == expected["rotor"]
            and got["refuted_claims_count"] == expected["refuted"]
        )
        # shape is folded into F03.2, so an answer claiming the change without
        # the triangle/E09 must fail that fact even if its window is right.
        if expected["shape"] is False and expected["s03"] is True:
            ok = ok and not got["facts"]["F03.2_s03_transient"]["passed"]
        results.append(
            {"label": label, "expected": expected, "passes": ok, "actual": got["facts"]}
        )
    return results


if __name__ == "__main__":
    results = run_validation()
    for r in results:
        print(f"[{'PASS' if r['passes'] else 'FAIL'}] {r['label']}")
        if not r["passes"]:
            print("   got:", {k: v["passed"] for k, v in r["actual"].items() if v})
    failures = [r for r in results if not r["passes"]]
    print(f"\n{len(results) - len(failures)}/{len(results)} validation cases pass")
    raise SystemExit(1 if failures else 0)
