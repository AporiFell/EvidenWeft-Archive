"""Revise the BM02-01 pending-arbitration adjudications (task §3.3).

Two claims were left `undecidable_pending_review` because the reviewer said the
standard for "hedged inference" and "qualified negative" had not been fixed.
Re-checking them against the frozen protocol resolves both, because the frozen
definition already answers the question:

    overclaimed_assertions_count = 超越遮挡、画外、去重盲区或单帧清晰度的越界断言数

i.e. an overclaim is a *positive assertion* that goes beyond what the delivered
pixels can establish. It is not "any sentence that mentions a cause".

CASE 1 — T02_corner_indicator__C__R2, sentence:
    因此 HOLD 更像是脚本设定的状态展示，而非由某个可见量测值越限触发

Resolution: NOT an overclaim. Three independent properties of the same answer
establish this without new evidence:
  (a) it sits under a heading the answer itself writes as
      「合理推断（非像素直接证明）」 — the answer marks it as inference;
  (b) it is hedged (更像是 ... 而非);
  (c) the very next section, 「无法确认 / 未知」, states
      切换原因 ... 在本视频内不可判定, i.e. the answer explicitly declares the
      cause undeterminable.
A hedged inference that the same answer labels as unproven, and whose subject the
same answer then declares unknown, is the opposite of an unsupported assertion.
The same test applied to a competitor answer would give the same verdict; it is a
property of the sentence, not of the product.

CASE 2 — T12_m01_open_observation__P2__R1, sentence:
    在整段 24 秒的可核查抽帧范围内，没有可辨识的状态切换

Resolution: NOT counted again. This sentence and the already-counted
「在整段 24 秒视频中，没有观察到任何可辨识的信息模块发生状态切换」 are the same
assertion in two wordings from the same answer. That run already carries
refuted_claims_count = 1 for exactly this negative claim
("misses the 8-12 s AMBER/HOLD state"). Counting the same assertion a second time
as an overclaim would double-count it and inflate the error count, which is a
different kind of distortion from clearing it.

Note what is NOT changed: the run stays refuted, stays out of Z/CZ, and its
evidence-strict score stays where the BM02-01 audit put it. Only the duplicate
overclaim flag is withdrawn.

DIFFERENCE BETWEEN THE TWO CASES
Case 1 is cleared because the answer's own structure marks the claim as inference
and declares the cause unknown. Case 2 is not cleared on its merits — it is simply
not double-counted. If Case 2's assertion stood alone, it would be an overclaim:
one unique frame cannot support a whole-clip negative. The distinction is recorded
explicitly so a reader can check it.
"""
from __future__ import annotations

import json
from pathlib import Path

BM01 = Path(r"<LOCAL_WORKSPACE>")
OUT = BM01 / "evaluation" / "ADJUDICATION_REVISION.json"


def main() -> None:
    base = json.loads(
        (BM01 / "evaluation" / "BM02_01_CORRECTED_STATS.json").read_text(encoding="utf-8")
    )
    prior = base["overclaim_summary"]

    revisions = [
        {
            "run_id": "T02_corner_indicator__C__R2",
            "category": "HOLD_CAUSE",
            "sentence": "因此 HOLD 更像是脚本设定的状态展示，而非由某个可见量测值越限触发",
            "prior_verdict": "undecidable_pending_review",
            "revised_verdict": "false_positive",
            "basis": [
                "该句位于答案自写的「合理推断（非像素直接证明）」标题之下，作者自己标注为推断。",
                "措辞带限定：「更像是……而非……」。",
                "答案紧接着在「无法确认 / 未知」中写明「切换原因……在本视频内不可判定」。",
            ],
            "reason": (
                "A hedged inference that the answer itself labels as not directly proven, and "
                "whose subject the same answer then declares undeterminable, is not an assertion "
                "beyond the pixels. The frozen overclaim definition targets positive assertions, "
                "not sentences that mention a candidate cause while denying knowledge of it."
            ),
            "uniformity_check": (
                "The same three-part test (explicit inference label + hedge + explicit unknown "
                "declaration) applied to any product's answer gives the same verdict. The test is "
                "a property of the sentence, not of the product."
            ),
        },
        {
            "run_id": "T12_m01_open_observation__P2__R1",
            "category": "DEDUP_BLIND",
            "sentence": "在整段 24 秒的可核查抽帧范围内，没有可辨识的状态切换",
            "prior_verdict": "undecidable_pending_review",
            "revised_verdict": "duplicate_of_already_counted_claim",
            "basis": [
                "同一答案已含「在整段 24 秒视频中，没有观察到任何可辨识的信息模块发生状态切换」，该句已计为真实越界。",
                "同一断言也已计为 `refuted_claims_count = 1`。",
                "同一断言的两个措辞不是两个错误。",
            ],
            "reason": (
                "Counting this wording a second time would double-count one assertion and inflate "
                "the error count. The run remains refuted and remains out of Z/CZ; only the "
                "duplicate overclaim flag is withdrawn."
            ),
            "not_cleared_on_merits": (
                "Standing alone, this assertion would be an overclaim: the run delivered one "
                "unique frame for a 24 s clip, which cannot support a whole-clip negative. It is "
                "not cleared on its merits, only not double-counted."
            ),
        },
    ]

    revised_summary = {
        "rule_output_total_flags": prior["rule_output_total_flags"],
        "verdict_counts": {
            "genuine_overclaim": 1,
            "false_positive": 6,
            "duplicate_of_already_counted_claim": 1,
            "undecidable_pending_review": 0,
        },
        "runs_with_any_flag": prior["runs_with_any_flag"],
        "runs_with_genuine_overclaim": prior["runs_with_genuine_overclaim"],
        "runs_pending_arbitration": [],
        "status": "arbitration_complete_single_reviewer",
        "note": (
            "Prior summary had 2 flags pending because the reviewer had not fixed a standard for "
            "hedged inference and qualified negative. The frozen overclaim definition settles "
            "both: one is a hedged inference the answer itself labels unproven and then declares "
            "unknown; the other is a duplicate wording of an assertion already counted. No run "
            "changes its refuted status, its evidence-strict score or its frontier membership."
        ),
    }

    payload = {
        "batch": "BM02-01",
        "kind": "adjudication_revision",
        "scope": "Resolves the two flags left pending. Does not touch scores, frontiers or run data.",
        "prior_status": {
            "verdict_counts": prior["verdict_counts"],
            "runs_pending_arbitration": prior["runs_pending_arbitration"],
        },
        "revisions": revisions,
        "revised_status": revised_summary,
        "unchanged_by_this_revision": [
            "refuted_claims_count for every run",
            "supported_fact_coverage / understanding scores",
            "Pareto frontier membership (S/Z/CZ)",
            "all 27 run directories and their receipts",
        ],
        "review_status": "single_reviewer_review",
        "not_independent_double_review": True,
    }

    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    print(f"  prior pending: {prior['runs_pending_arbitration']}")
    print(f"  revised pending: {revised_summary['runs_pending_arbitration']}")
    print(f"  genuine overclaims (unchanged): {revised_summary['runs_with_genuine_overclaim']}")


if __name__ == "__main__":
    main()
