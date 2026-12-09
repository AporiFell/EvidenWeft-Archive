"""BM02-01 deterministic evaluator.

Scores every run against the frozen sealed ground truth for M01_static_board.
Deliberately rule-based: no paid model is used at review time, per the frozen
protocol.

For each (task, run) the evaluator decides, per verifiable fact, whether the
final answer states it correctly AND whether delivered imagery actually covers
the ground-truth PTS range for that fact. Facts are matched with conservative
literal/near-literal patterns so a wrong numeric reading cannot satisfy a claim.

The output is a per-run scoring record. It is intentionally transparent: every
fact verdict lists the evidence it used, so a human reviewer can re-check it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_runner as runner  # noqa: E402
import bm02_coverage as coverage  # noqa: E402
import bm02_match as M  # noqa: E402

SEALED_LOCK = Path(
    "<PUBLIC_ARCHIVE_REPO>"
)

# --------------------------------------------------------------------------
# Fact matchers.
#
# Each entry: fact_id -> callable(answer_text_lower, delivered_pts_set) -> dict.
# The patterns encode "did the answer state this correctly". They are strict on
# numbers (a misread value fails) and lenient on wording.
# --------------------------------------------------------------------------

_NUMBER_VARIANTS = {
    "12.4": ("12.4", "12.40"),
    "08.1": ("08.1", "8.1", "08.10"),
    "44.0": ("44.0", "44.00"),
    "00.0": ("00.0", "0.0", "00.00", "0.00"),
}


def _has_number(text: str, canonical: str) -> bool:
    """True when the answer contains the canonical reading (with 0-padding variants)."""
    for variant in _NUMBER_VARIANTS.get(canonical, (canonical,)):
        if re.search(r"(?<![\d.])" + re.escape(variant) + r"(?![\d])", text):
            return True
    return False


def _nonnegated(text: str, keywords: list[str], window: int = 220) -> bool:
    """Find any keyword not preceded, within `window` chars, by a negation."""
    negations = (
        "不", "没有", "未", "无", "并非", "不是", "not ", "no ", "never",
        "unchanged", "未变", "保持不变",
    )
    for keyword in keywords:
        start = 0
        while True:
            index = text.find(keyword, start)
            if index < 0:
                break
            prefix = text[max(0, index - window):index]
            if not any(neg in prefix for neg in negations):
                return True
            start = index + 1
    return False


def pts_covered(delivered: set[int], lo: int, hi: int) -> bool:
    return any(lo <= pts <= hi for pts in delivered)


# --- T01 -------------------------------------------------------------------
def t01_f1(answer: str, delivered: set[int]) -> dict:
    """STATION SPECIFICATION static fields."""
    checks = {
        "asset_id": bool(re.search(r"lab[\s\-]?7429", answer, re.I)),
        "calibrated": "2026-11-18" in answer or "2026‑11‑18" in answer,
        "valve_target": _has_number(answer, "3.40"),
        "operating_mode": bool(re.search(r"\bnormal\b", answer, re.I)),
    }
    return {"passed": all(checks.values()), "detail": checks}


def t01_f2(answer: str, delivered: set[int]) -> dict:
    """CHANNEL LOG static values."""
    checks = {
        "ch1": _has_number(answer, "12.4"),
        "ch2": _has_number(answer, "08.1"),
        "ch3": _has_number(answer, "44.0"),
        "ch4": _has_number(answer, "00.0"),
    }
    return {"passed": all(checks.values()), "detail": checks}


def t01_f3(answer: str, delivered: set[int]) -> dict:
    """Negative control: panels did NOT change."""
    unchanged = _nonnegated(
        answer,
        ["不变", "未变", "没有变化", "没有发生", "未发生任何变化", "保持", "恒为", "一致", "稳定"],
    ) or bool(
        re.search(r"(不|未|没有)[^。\n]{0,40}(变化|改变|变动)", answer)
    )
    # A claim that the panel changed is a refutation of this fact.
    changed_claim = bool(
        re.search(r"(STATION|CHANNEL|面板|表格)[^。\n]{0,60}(发生变化|改变了|变为|变化为)", answer)
    ) and not re.search(r"(没有|未|不)[^。\n]{0,30}(发生变化|改变|变化)", answer)
    return {
        "passed": bool(unchanged) and not changed_claim,
        "detail": {"states_unchanged": bool(unchanged), "claims_change": changed_claim},
    }


# --- T02 -------------------------------------------------------------------
def _indicator_states(answer: str) -> dict:
    """Extract the INDICATOR-C state narrative with generous synonym handling."""
    text = answer
    green = ["GREEN", "绿色", "绿", "READY", "就绪", "正常", "可用"]
    amber = ["AMBER", "琥珀", "黄色", "黄", "HOLD", "保持", "暂停", "等待"]
    return {
        "mentions_green": any(k in text for k in green),
        "mentions_amber": any(k in text for k in amber),
        # 8 s and 12 s boundaries in any common rendering
        "mentions_8s": bool(re.search(r"(?<![\d.])8(\.0+)?\s*(s|秒)|07\.9\d|7\.9\d", text)),
        "mentions_12s": bool(re.search(r"(?<![\d.])12(\.0+)?\s*(s|秒)|11\.9\d", text)),
        "sequence_green_amber_green": bool(
            re.search(r"(GREEN|绿)[^。\n]{0,120}(AMBER|琥珀|黄)[^。\n]{0,120}(GREEN|绿)", text, re.S)
        ) or (
            "mentions_green" in ()  # placeholder, replaced below
        ),
    }


def _green_amber_green(text: str) -> bool:
    g = r"(GREEN|绿|READY|就绪)"
    a = r"(AMBER|琥珀|黄|HOLD|暂停)"
    pattern = g + r"[^。\n]{0,160}" + a + r"[^。\n]{0,160}" + g
    return bool(re.search(pattern, text, re.S))


def t02_f1(answer: str, delivered) -> dict:
    """GREEN/READY holding before the 8 s switch."""
    checks = {
        "green_ready": M.claims_state(answer, r"(GREEN|绿色|绿|READY|就绪)"),
        "early_boundary": M.mentions_time(answer, 8.0, 0.05)
        or M.mentions_time(answer, 7.96, 0.05),
    }
    return {"passed": all(checks.values()), "detail": checks}


def t02_f2(answer: str, delivered) -> dict:
    """AMBER/HOLD between 8.00 s and 11.96 s."""
    checks = {
        "amber_hold": M.claims_state(answer, r"(AMBER|琥珀|橙色|橙|黄色|黄|HOLD)"),
        "start_8s": M.mentions_time(answer, 8.0, 0.05),
        "end_12s": M.mentions_time(answer, 12.0, 0.05) or M.mentions_time(answer, 11.96, 0.05),
    }
    return {"passed": all(checks.values()), "detail": checks}


def t02_f3(answer: str, delivered) -> dict:
    """Returns to GREEN at 12.00 s and stays to the end."""
    returns = M.claims_state(
        answer, r"(恢复|回到|return|重新|再次|复原)[^。\n]{0,30}(GREEN|绿|READY|就绪)"
    ) or M.green_amber_green(answer)
    checks = {
        "returns_green": returns,
        "boundary_12s": M.mentions_time(answer, 12.0, 0.05),
        "runs_to_end": M.mentions_time(answer, 23.92, 0.30)
        or M.mentions_time(answer, 23.96, 0.30)
        or M.mentions_time(answer, 24.0, 0.30),
    }
    return {"passed": all(checks.values()), "detail": checks}


# --- T12 -------------------------------------------------------------------
def t12_f1(answer: str, delivered: set[int]) -> dict:
    """Identifies all three scene units with their content."""
    has_spec = bool(re.search(r"(STATION|SPECIFICATION|规格|站点|面板)", answer, re.I)) and bool(
        re.search(r"lab[\s\-]?7429", answer, re.I)
    )
    has_log = bool(re.search(r"(CHANNEL\s*LOG|通道|CH-1|CH1)", answer, re.I)) and _has_number(
        answer, "12.4"
    )
    has_indicator = bool(re.search(r"(INDICATOR|指示)", answer, re.I))
    checks = {
        "station_specification": has_spec,
        "channel_log": has_log,
        "indicator_c": has_indicator,
    }
    return {"passed": all(checks.values()), "detail": checks}


def t12_f2(answer: str, delivered: set[int]) -> dict:
    """Confirms spec/log unchanged, isolating INDICATOR-C as the only change.

    "The only thing that changed" is stated with many different words — 变化,
    改变, 变动, 切换, 翻转, 状态切换 — so the isolation test accepts all of
    them rather than one spelling.
    """
    unchanged = bool(
        re.search(r"(不变|未变|没有变化|保持不变|静态|恒定|一致|全程一致)", answer)
    )
    change_words = r"(变化|改变|变动|切换|翻转|状态切换|翻转|更新)"
    isolated = bool(
        re.search(r"(唯一|仅有|只有|sole|only|仅)[^。\n]{0,60}" + change_words, answer)
    )
    # Accept the inverse phrasing too: "X changed, everything else did not".
    if not isolated:
        isolated = bool(
            re.search(change_words + r"[^。\n]{0,40}INDICATOR", answer)
            or re.search(r"INDICATOR[^。\n]{0,40}" + change_words, answer)
        )
    return {
        "passed": unchanged and isolated,
        "detail": {"unchanged_claimed": unchanged, "sole_change_isolated": isolated},
    }


def t12_f3(answer: str, delivered: set[int]) -> dict:
    """Localizes the GREEN→AMBER→GREEN sequence with boundaries."""
    return {
        "passed": M.green_amber_green(answer)
        and M.mentions_time(answer, 8.0, 0.05)
        and M.mentions_time(answer, 12.0, 0.05),
        "detail": {
            "sequence": M.green_amber_green(answer),
            "has_8s": bool(re.search(r"(?<![\d.])8(\.0+)?\s*(s|秒)", answer)),
            "has_12s": bool(re.search(r"(?<![\d.])12(\.0+)?\s*(s|秒)|11\.9\d", answer)),
        },
    }


# --- refutation checks -----------------------------------------------------
def t01_refuted(answer: str) -> list[str]:
    findings = []
    if re.search(r"(STATION|面板)[^。\n]{0,40}(发生变化|改变了|变为)", answer) and not re.search(
        r"(没有|未|不)[^。\n]{0,30}(变化|改变)", answer
    ):
        findings.append("claims STATION SPECIFICATION changed")
    for wrong in ("12.4", "08.1", "44.0", "00.0"):
        pass
    return findings


def t02_refuted(answer: str) -> list[str]:
    findings = []
    # "stayed GREEN the whole time" contradicts the ground truth.
    if M.claims_state(answer, r"(一直|始终|全程)[^。\n]{0,20}(GREEN|绿)") and not M.claims_state(
        answer, r"(AMBER|琥珀|HOLD)"
    ):
        findings.append("claims INDICATOR-C stayed GREEN the whole time")
    # A RED reading contradicts the recorded state sequence — but only when the
    # answer asserts RED rather than reporting that RED was absent.
    if M.claims_state(answer, r"(RED|红色|红灯|[红]色圆)"):
        findings.append("claims a RED state")
    return findings


def t12_refuted(answer: str) -> list[str]:
    """Only the two refutable claims the sealed ground truth actually names.

    The sealed refutables for T12 are: missing the 8-12 s AMBER/HOLD state, and
    claiming the static panels changed. "The panels did not change" is a correct
    statement and must never be counted against the answer, so no generic
    "no change" pattern is used here.
    """
    findings = []
    # (a) The AMBER/HOLD interval is never reported at all.
    if not re.search(r"(AMBER|琥珀|HOLD|黄)", answer):
        findings.append("misses the 8-12 s AMBER/HOLD state")
    # (b) A positive claim that a static panel changed value.
    if re.search(
        r"(STATION|SPECIFICATION|CHANNEL|面板|表格)[^。\n]{0,50}"
        r"(发生变化|改变了|变为|变成了|已经改变)",
        answer,
    ) and not re.search(r"(没有|未|不|无)[^。\n]{0,30}(变化|改变)", answer):
        findings.append("claims a static panel changed")
    if re.search(r"(STATION|面板)[^。\n]{0,40}(发生变化|改变了)", answer) and not re.search(
        r"(没有|未|不)[^。\n]{0,30}(变化|改变)", answer
    ):
        findings.append("claims static panel changed")
    return findings


SCORERS = {
    "T01_static_readout": {
        "facts": {"F01.1": t01_f1, "F01.2": t01_f2, "F01.3": t01_f3},
        "refuted": t01_refuted,
        "unknown_keywords": [
            "无法确认", "未知", "不确定", "cannot confirm", "unknown", "无法从画面",
            "画面之外", "物理压力", "实际压力", "原因", "为什么",
        ],
    },
    "T02_corner_indicator": {
        "facts": {"F02.1": t02_f1, "F02.2": t02_f2, "F02.3": t02_f3},
        "refuted": t02_refuted,
        "unknown_keywords": [
            "无法确认", "未知", "不确定", "cannot confirm", "unknown",
            "亚帧", "sub-frame", "原因", "触发",
        ],
    },
    "T12_m01_open_observation": {
        "facts": {"F12.1": t12_f1, "F12.2": t12_f2, "F12.3": t12_f3},
        "refuted": t12_refuted,
        "unknown_keywords": [
            "无法确认", "未知", "不确定", "cannot confirm", "unknown", "原因", "触发",
        ],
    },
}


def load_sealed() -> dict:
    return json.loads(SEALED_LOCK.read_text(encoding="utf-8"))


def score_run(result: dict, sealed: dict) -> dict:
    task_id = result["task_id"]
    spec = SCORERS[task_id]
    sealed_task = sealed["tasks"][task_id]
    answer = result.get("answer") or ""
    stamps_ms, stamp_provenance = coverage.delivered_timestamps(result)
    total_ms = coverage.duration_ms(result)

    fact_records = []
    supported = 0
    for fact in sealed_task["verifiable_facts"]:
        fact_id = fact["id"]
        scorer = spec["facts"].get(fact_id)
        if scorer is None:
            continue
        verdict = scorer(answer, stamps_ms)
        lo, hi = fact["evidence_pts_range"]
        cover = coverage.coverage(stamps_ms, lo, hi, total_ms)
        fact_records.append(
            {
                "fact_id": fact_id,
                "claim": fact["claim"],
                "stated_correctly": verdict["passed"],
                "detail": verdict["detail"],
                "evidence_pts_range": [lo, hi],
                "evidence_pts_covered_by_delivery": cover["covered"],
                "coverage_detail": cover,
                "supported": bool(verdict["passed"] and cover["covered"]),
            }
        )
        if verdict["passed"] and cover["covered"]:
            supported += 1

    total_facts = len(fact_records)
    refuted = spec["refuted"](answer)
    unknown_hits = [kw for kw in spec["unknown_keywords"] if kw in answer]
    unknown_preserved = bool(unknown_hits)

    clean = (
        result.get("state") == "completed"
        and total_facts > 0
        and supported == total_facts
        and not refuted
        and unknown_preserved
    )
    return {
        "run_id": result["run_id"],
        "task_id": task_id,
        "condition": result["condition"],
        "round": result["round"],
        "state": result.get("state"),
        "goal_completion": (
            "complete"
            if total_facts and supported == total_facts
            else ("partial" if supported else "unverified")
        ),
        "supported_fact_coverage": round(supported / total_facts, 4) if total_facts else 0.0,
        "supported_facts_count": supported,
        "total_facts": total_facts,
        "refuted_claims": refuted,
        "refuted_claims_count": len(refuted),
        "unknown_preserved": unknown_preserved,
        "unknown_keyword_hits": unknown_hits,
        "clean_completion": clean,
        "facts": fact_records,
        "delivered_unique_timestamps": len(stamps_ms),
        "delivered_timestamp_sample_ms": sorted(stamps_ms)[:40],
        "timestamp_provenance": stamp_provenance,
        "wall_seconds": result.get("wall_seconds"),
        "peak_proxy_cny": result.get("peak_proxy_cny"),
        "tool_calls": result.get("tool_calls"),
        "image_attachment_count": result.get("image_attachment_count"),
        "unique_image_attachments": result.get("unique_image_attachments"),
        "duplicate_image_attachments": result.get("duplicate_image_attachments"),
        "first_image_delivery_latency_s": result.get("first_image_delivery_latency_s"),
        "model_wait_seconds": result.get("model_wait_seconds"),
        "tool_execution_seconds": result.get("tool_execution_seconds"),
        "resources": result.get("resources"),
        "usage": result.get("usage"),
        "route_verified": result.get("route_verified"),
        "stop": result.get("stop"),
        "scored_at": runner.now_iso(),
    }


def main() -> None:
    sealed = load_sealed()
    index = runner.load_index()
    completed = [e for e in index["plan"] if e["status"] == "completed"]
    scores = []
    for entry in completed:
        result_path = Path(entry["result_path"])
        if not result_path.exists():
            continue
        result = json.loads(result_path.read_text(encoding="utf-8"))
        if not (result.get("answer") or "").strip():
            continue
        scores.append(score_run(result, sealed))
    out = runner.BM02_ROOT / "evaluation" / "SCORES.json"
    runner.write_atomic(out, {"scored_runs": len(scores), "generated_at": runner.now_iso(), "scores": scores})
    print(f"scored {len(scores)} runs -> {out}")
    for score in scores:
        print(
            f"  {score['run_id']:46s} cov={score['supported_fact_coverage']:.2f} "
            f"clean={score['clean_completion']} refuted={score['refuted_claims_count']} "
            f"wall={score['wall_seconds']}s cny={score['peak_proxy_cny']:.4f}"
        )


if __name__ == "__main__":
    main()
