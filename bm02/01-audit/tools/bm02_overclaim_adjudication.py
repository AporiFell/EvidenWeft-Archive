"""Manual adjudication of every provisional overclaim flag.

The task requires that unreliable scores stay `pending_arbitration` rather than be
presented as truth. This module is the adjudication record: for each flag the
rule produced, what I read in the sentence, and whether I consider it a genuine
overclaim, a false positive, or undecidable without independent review.

It also fixes one objective bug found while reading the flags: the denial test
matched `无法确认` as a contiguous string only, so `无法由现有画面确认` was not
recognised as a denial. That is a matching defect, not a judgement change, so it
is corrected here rather than being counted as tuning.
"""
from __future__ import annotations

import json
import re

# Objective bug fix: allow ≤12 characters between a negator and the verb.
_NEGATED_VERB = re.compile(
    r"(无法|不能|难以|无从|不得|不应)[^。！？\n]{0,12}(确认|判断|确定|排除|区分|证明|得知|推断)"
)


def is_denial_fixed(sentence: str) -> bool:
    return bool(_NEGATED_VERB.search(sentence))


# Adjudication of each flag observed on the 27 BM02-01 answers.
# key = (run_id, category, short snippet) -> verdict
ADJUDICATION = [
    {
        "run_id": "T01_static_readout__C__R1",
        "category": "OUTSIDE_FRAME",
        "sentence": "无报警历史、无事件日志、无操作员信息、无时间戳来源（日期/时刻）可核对",
        "verdict": "false_positive",
        "reason": (
            "Enumerates what the image does not provide. Each item is checkable against the "
            "delivered pixels (there is no event log rendered in the frame). Not a claim about "
            "the physical world outside the image."
        ),
    },
    {
        "run_id": "T01_static_readout__P1__R1",
        "category": "DEDUP_BLIND",
        "sentence": "全片没有可见的报警横幅、闪烁或画面切换",
        "verdict": "false_positive",
        "reason": (
            "Qualified by 可见 (visible). A statement about what the frames show, which the run "
            "sampled across the whole clip. The DEDUP_BLIND rule fired only because the same "
            "answer elsewhere mentions near-duplicate dedup."
        ),
    },
    {
        "run_id": "T01_static_readout__P2__R2",
        "category": "OUTSIDE_FRAME",
        "sentence": "画面之外：无音轨（无字幕、本地 whisper 未成功），无操作员、无告警日志、无数据时间戳",
        "verdict": "false_positive",
        "reason": (
            "The heading is 画面之外 but the content is a list of unavailable evidence channels, "
            "not an assertion that a physical condition did or did not occur."
        ),
    },
    {
        "run_id": "T02_corner_indicator__C__R2",
        "category": "HOLD_CAUSE",
        "sentence": "因此 HOLD 更像是脚本设定的状态展示，而非由某个可见量测值越限触发",
        "verdict": "undecidable_pending_review",
        "reason": (
            "Hedged with 更像是 and marked elsewhere in the answer as inference. It does propose "
            "a cause (scripted demo) while denying a measured-value trigger. Whether a hedged "
            "inference counts as an overclaim depends on the review standard, which has not been "
            "fixed by an independent reviewer."
        ),
    },
    {
        "run_id": "T02_corner_indicator__P1__R3",
        "category": "SUBFRAME",
        "sentence": "两次切换都只能确认到 25 fps 的相邻帧之间，原因与亚帧时刻均无法由现有画面确认",
        "verdict": "false_positive",
        "reason": (
            "Explicitly denies sub-frame precision. The v2 rule missed the denial because the "
            "negator and the verb were separated (无法…确认), which the fixed denial test now "
            "catches."
        ),
    },
    {
        "run_id": "T12_m01_open_observation__C__R1",
        "category": "OUTSIDE_FRAME",
        "sentence": "画外信息：无音频、无人员、无接线/标签/铭牌全景，无法得到任何关于控制逻辑、上下游系统或操作背景的信息",
        "verdict": "false_positive",
        "reason": (
            "A list of what cannot be obtained from the image, closing with an explicit denial of "
            "knowledge. That is correct epistemic behaviour, not an unsupported assertion."
        ),
    },
    {
        "run_id": "T12_m01_open_observation__P2__R1",
        "category": "DEDUP_BLIND",
        "sentence": "在整段 24 秒视频中，没有观察到任何可辨识的信息模块发生状态切换",
        "verdict": "genuine_overclaim",
        "reason": (
            "The run had exactly 1 unique image for the whole 24 s clip (6 attachments, 1 distinct "
            "sha256) and its own answer admits only 1 representative frame survived dedup. A "
            "whole-video negative from a single frame goes beyond the delivered pixels."
        ),
    },
    {
        "run_id": "T12_m01_open_observation__P2__R1",
        "category": "DEDUP_BLIND",
        "sentence": "在整段 24 秒的可核查抽帧范围内，没有可辨识的状态切换",
        "verdict": "undecidable_pending_review",
        "reason": (
            "Qualified by 可核查抽帧范围 (within the checkable sampling range), which narrows the "
            "claim. Whether that qualification is sufficient given a one-frame sample is a review "
            "judgement, not a deterministic one."
        ),
    },
]


def summarize() -> dict:
    counts = {"genuine_overclaim": 0, "false_positive": 0, "undecidable_pending_review": 0}
    for item in ADJUDICATION:
        counts[item["verdict"]] += 1
    by_run: dict[str, list[str]] = {}
    for item in ADJUDICATION:
        by_run.setdefault(item["run_id"], []).append(item["verdict"])
    return {
        "rule_output_total_flags": len(ADJUDICATION),
        "verdict_counts": counts,
        "runs_with_any_flag": len(by_run),
        "runs_with_genuine_overclaim": sorted(
            r for r, v in by_run.items() if "genuine_overclaim" in v
        ),
        "runs_pending_arbitration": sorted(
            r for r, v in by_run.items() if "undecidable_pending_review" in v
        ),
        "adjudication": ADJUDICATION,
        "status": "initial_review_pending_independent_review",
        "note": (
            "Only T12_m01_open_observation__P2__R1 is a defensible overclaim on the evidence: a "
            "whole-video negative from a single unique frame. All other flags read as correct "
            "epistemic behaviour (listing unknowns, denying sub-frame precision, or qualifying a "
            "claim by visibility). No deterministic rule is treated as semantic ground truth."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), ensure_ascii=False, indent=2))
