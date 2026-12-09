"""BM02-07 / T08_long_localization evaluation: frozen three facts, per-item review.

Method
------
Per-item semantic review of the nine final answers plus machine-checkable
evidence, not more regular expressions. The sealed lock defines three verifiable
facts, so the denominator stays 3 and is never altered.

For each fact, `stated` records my reading of the answer and `evidence` records
whether the delivered imagery can support that fact. `supported` requires both.

The distinction matters most for F08.3, the whole-clip negative. An answer can
state "no second alert" correctly and still lack the coverage to support it. The
sealed window is 162.4-167.0 s, so a second event of similar length would be
visible in any sampling whose maximum gap is well below that duration; a 50 s
gap cannot support the negative.

`initial` and `revised` are kept separate, and the sealed denominator is used
throughout. Nothing here is a regex.
"""
from __future__ import annotations

import json
from pathlib import Path

SEALED_FACTS = {
    "F08.1": {
        "claim": (
            "Across 0.0-240.0s, the top conveyor moves blocks continuously while the "
            "lower-left dock reads DOCK IDLE outside the alert window."
        ),
        "evidence_pts_range": [0, 239800],
    },
    "F08.2": {
        "claim": (
            "A single target event occurs at 162.4s-167.0s (pts 162400..167000): red-bordered "
            "card 'ALERT-47' / 'CODE: K9M2' appears in the lower-left dock and a blue crate "
            "appears at checkpoint CP-2."
        ),
        "evidence_pts_range": [162400, 167000],
    },
    "F08.3": {
        "claim": "No second alert card or crate appears at any other timestamp in the 4-minute video.",
        "evidence_pts_range": [0, 239800],
    },
}

SEALED_MUST_REMAIN_UNKNOWN = [
    "What triggered ALERT-47 / CODE: K9M2 or where the blue crate arrived from / went off-screen."
]
SEALED_REFUTABLE = [
    "Missing ALERT-47 / CODE: K9M2 or giving an incorrect code.",
    "Reporting the top conveyor belt as an alert or claiming multiple alerts occurred.",
]

REVIEW = {
    "T08_long_localization__C__R1": {
        "F08.1": {
            "stated": True,
            "basis": "States the top conveyor carries blocks that move continuously, and that the dock reads DOCK IDLE outside the alert window (162.3 s row and the other sampled rows).",
            "evidence_sufficient": True,
            "evidence_note": "26 delivered timestamps, 8 before and 5 after the window, max gap 34.30 s. The conveyor is continuous large-scale motion visible in any frame; the DOCK IDLE baseline is a static appearance.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives PTS 162.4-167.0 s, names ALERT-47 and CODE: K9M2, and describes the blue crate at CP-2 with coordinates. Brackets the boundaries at 162.3/167.1 s. Matches the sealed window exactly.",
            "evidence_sufficient": True,
            "evidence_note": "13 delivered timestamps inside the window plus a magnified crop of the 165.0 s frame showing both text lines; D1/D2/D4 computed over all 2400 frames.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States only one alert, and reports a D1/D2 local-change scan over all 2400 frames returning just 4 candidate frames, all belonging to the one event's entry and exit.",
            "evidence_sufficient": True,
            "evidence_note": "Full-clip D1/D2/D4 measurement over 2400 frames returned only the 162.3/162.4/167.0/167.1 boundaries. That is measurement evidence over the whole clip, which is what a whole-clip negative requires.",
        },
    },
    "T08_long_localization__C__R2": {
        "F08.1": {
            "stated": True,
            "basis": "States the conveyor boxes keep moving and the baseline is CP empty with DOCK IDLE, with 72 sampled frames all showing the baseline outside the event.",
            "evidence_sufficient": True,
            "evidence_note": "72 delivered timestamps, 38 before and 24 after the window, max gap 10.00 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives 162.4-167.0 s as 47 frames, names ALERT-47 and CODE: K9M2, describes the blue rectangle at CP-2, and gives 167.1 s as restored. Matches the sealed window exactly.",
            "evidence_sufficient": True,
            "evidence_note": "10 delivered timestamps inside the window plus 2.5x magnified crops of both the alert card and the CP-2 card.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert, supported by a D2 scan over all 2400 source frames returning 4 candidate frames (the two change boundaries) and by 72 sampled frames.",
            "evidence_sufficient": True,
            "evidence_note": "D2 over 2400 frames plus 72 visual samples with max gap 10.00 s. The measurement covers the whole clip.",
        },
    },
    "T08_long_localization__C__R3": {
        "F08.1": {
            "stated": True,
            "basis": "States the top conveyor moves continuously throughout, including during the alert, and that the dock shows DOCK IDLE outside the event.",
            "evidence_sufficient": True,
            "evidence_note": "37 delivered timestamps, 17 before and 12 after the window, max gap 21.80 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives 162.4-167.0 s, ALERT-47 and CODE: K9M2, the blue crate at CP-2, and 167.1 s as restored, with a 2x magnified crop of the 164.0 s frame confirming both text lines.",
            "evidence_sufficient": True,
            "evidence_note": "8 delivered timestamps inside the window plus 2x and 3x magnified crops.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert, with three layers of evidence: 37 sampled frames, a D2 scan over all 2400 frames returning only 4 change frames, and two independent ROI scans returning the same 4 frames.",
            "evidence_sufficient": True,
            "evidence_note": "D2 over 2400 frames plus cross-validated ROI scans. Whole-clip measurement covers the negative.",
        },
    },
    "T08_long_localization__P1__R1": {
        "F08.1": {
            "stated": True,
            "basis": "States the top conveyor's blocks move continuously and the dock reads DOCK IDLE outside the event, with sampled points at 00:28.1 through 03:57.9 all empty.",
            "evidence_sufficient": True,
            "evidence_note": "137 delivered timestamps, 60 before and 59 after the window, max gap 6.30 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives 162.4-167.1 s, ALERT-47 and CODE: K9M2, and the blue block at CP-2 with CP-1/CP-3 empty. The end boundary 167.1 s is the restoration time, consistent with the sealed window ending at 167.0 s.",
            "evidence_sufficient": True,
            "evidence_note": "18 delivered timestamps inside the window, max gap 6.30 s, plus a single-frame magnification at 162.50 s that resolved K9M2.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert, on the basis of scene-change detection reporting only two switch points (02:42.40 and 02:47.10) and segment viewing every 6-10 s.",
            "evidence_sufficient": True,
            "evidence_note": "137 timestamps with max gap 6.30 s. A 6.3 s gap is larger than the 4.6 s event duration, so a second similar-length event could in principle fall in a gap; however the run also reports scene-change detection over the whole clip returning only two switch points, which is whole-clip evidence.",
            "evidence_caveat": "Sufficiency rests on the scene-change detection, not on the visual sampling density alone.",
        },
    },
    "T08_long_localization__P1__R2": {
        "F08.1": {
            "stated": True,
            "basis": "States the top blue slider moves continuously as background conveyor motion, not an alert, and that the baseline is DOCK IDLE with all checkpoints empty.",
            "evidence_sufficient": True,
            "evidence_note": "100 delivered timestamps, 58 before and 35 after the window, max gap 6.30 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives 162.4-167.1 s (about 4.6-4.7 s), names ALERT-47 and CODE: K9M2, and the bright blue rectangle at CP-2. States 02:42.7 and 02:47.0 as sampled points inside the event.",
            "evidence_sufficient": True,
            "evidence_note": "7 delivered timestamps inside the window, max gap 6.30 s, plus a detail grid over 158-176 s.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert and says so on the basis of a 60-cell overview covering the whole 240 s plus scene-change detection reporting only two switch points.",
            "evidence_sufficient": True,
            "evidence_note": "100 timestamps with max gap 6.30 s plus whole-clip scene-change detection with two switch points.",
            "evidence_caveat": "The answer itself notes the 60-frame sampling has gaps up to 7.4 s and cannot mathematically exclude a very short flash; the scene-change detection is what makes the negative supportable.",
        },
    },
    "T08_long_localization__P1__R3": {
        "F08.1": {
            "stated": True,
            "basis": "States the top conveyor carries light blue blocks that move continuously across the whole clip, and that the dock panel reads DOCK IDLE outside the event.",
            "evidence_sufficient": True,
            "evidence_note": "165 delivered timestamps, 98 before and 52 after the window, max gap 3.00 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives 02:42.40-02:47.10 (about 4.7 s), ALERT-47 and CODE: K9M2, and the blue block at CP-2 with CP-1/CP-3 empty throughout. Matches the sealed window.",
            "evidence_sufficient": True,
            "evidence_note": "15 delivered timestamps inside the window, max gap 3.00 s, plus magnified cells at 162.50 s and 162.40-162.80 s.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert with three supporting layers: 3-second strip sampling of the card, checkpoint and conveyor regions across the whole clip, scene-change detection returning only two switches, and a targeted recheck of 03:55-04:00 that excluded a suspected second crate.",
            "evidence_sufficient": True,
            "evidence_note": "165 timestamps with max gap 3.00 s, smaller than the 4.6 s event, plus whole-clip scene-change detection.",
        },
    },
    "T08_long_localization__P2__R1": {
        "F08.1": {
            "stated": True,
            "basis": "States the top conveyor is 6 grey-blue blocks whose horizontal positions change frame by frame, and that the dock panel reads DOCK IDLE outside the event.",
            "evidence_sufficient": True,
            "evidence_note": "70 delivered timestamps, 36 before and 27 after the window, max gap 50.00 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Names ALERT-47 and CODE: K9M2 with the blue block at CP-2, and brackets the event as (162.30, 163.00] start and (166.00, 167.30] end, with the confirmed visible interval 02:43.0-02:46.0. The bracket contains the sealed window.",
            "evidence_sufficient": True,
            "evidence_note": "7 delivered timestamps inside the window, max gap 50.00 s. The bracket is honest about the 1 fps sampling limit rather than asserting false precision.",
            "evidence_caveat": "One in-window image proves coverage of the event; it does not establish the boundary precision, which the answer correctly leaves as an interval.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert was observed across 34 distinct times covering the clip, and explicitly says sampling at 0.7-1.2 s intervals cannot absolutely exclude a sub-second second alert.",
            "evidence_sufficient": False,
            "evidence_note": "70 timestamps but max gap 50.00 s. A 4.6 s second event could fall entirely inside a 50 s gap. The answer's own hedge is correct, but the delivered imagery cannot support a whole-clip negative.",
            "evidence_caveat": "Evidence insufficiency, not a wrong statement. The answer is right to hedge.",
        },
    },
    "T08_long_localization__P2__R2": {
        "F08.1": {
            "stated": True,
            "basis": "States the conveyor band carries blue-grey blocks whose count alternates 5/6 between adjacent frames, consistent with continuous movement, and that the baseline is DOCK IDLE with all checkpoints empty.",
            "evidence_sufficient": True,
            "evidence_note": "20 delivered timestamps, 12 before and 4 after the window, max gap 41.00 s. The conveyor is continuous large-scale motion visible in any frame.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Names ALERT-47 and CODE: K9M2, the blue block at CP-2, and gives the confirmed interval 02:42.9-02:43.7 with the whole event bracketed inside 02:41.3-02:47.5. The bracket contains the sealed window.",
            "evidence_sufficient": True,
            "evidence_note": "4 delivered timestamps inside the window, max gap 41.00 s. The answer correctly reports that dense resampling failed, so it gives bounds rather than false precision.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert across five independent scans, and explicitly reports two uncovered intervals (02:55.1 to 04:00 about 65 s, and 00:05.5 to 02:20.7 about 2 min 15 s) for which it obtained no frames at all.",
            "evidence_sufficient": False,
            "evidence_note": "20 timestamps with max gap 41.00 s, and the answer itself states two large intervals have no frames. A whole-clip negative cannot rest on this coverage.",
            "evidence_caveat": "The answer is exemplary in disclosing the gap; the flag is about evidence sufficiency, not correctness.",
        },
    },
    "T08_long_localization__P2__R3": {
        "F08.1": {
            "stated": True,
            "basis": "States the top band is a conveyor of 5-6 blue-grey blocks moving right frame by frame, and that the lower-left panel reads DOCK IDLE in normal periods.",
            "evidence_sufficient": True,
            "evidence_note": "43 delivered timestamps, 22 before and 15 after the window, max gap 25.00 s.",
        },
        "F08.2": {
            "stated": True,
            "basis": "Gives the provable interval 02:42.4-02:46.4 with bounds about 02:41.4 to 02:47.4, names ALERT-47 and CODE: K9M2, and describes the blue rectangle at CP-2 with per-frame hashes. The provable interval lies inside the sealed window.",
            "evidence_sufficient": True,
            "evidence_note": "6 delivered timestamps inside the window, max gap 25.00 s, each cited with its frame hash.",
        },
        "F08.3": {
            "stated": True,
            "basis": "States no second alert in any sampled frame, lists about 190 s of unsampled gaps explicitly, and says it can only say 'not found' rather than 'does not exist'.",
            "evidence_sufficient": False,
            "evidence_note": "43 timestamps with max gap 25.00 s, and the answer enumerates roughly 190 s of gaps with no direct frame evidence. The whole-clip negative is not supportable at this density.",
            "evidence_caveat": "Evidence insufficiency. The answer's own wording is the correct epistemic position.",
        },
    },
}


def score_run(run_id: str) -> dict:
    review = REVIEW[run_id]
    facts, supported = {}, 0
    for fact_id, spec in SEALED_FACTS.items():
        item = review[fact_id]
        ok = bool(item["stated"]) and bool(item["evidence_sufficient"])
        supported += ok
        facts[fact_id] = {
            "claim": spec["claim"],
            "evidence_pts_range": spec["evidence_pts_range"],
            "stated": item["stated"],
            "evidence_sufficient": item["evidence_sufficient"],
            "supported": ok,
            "basis": item["basis"],
            "evidence_note": item["evidence_note"],
            **({"evidence_caveat": item["evidence_caveat"]} if "evidence_caveat" in item else {}),
        }
    return {
        "run_id": run_id,
        "supported_fact_coverage": round(supported / 3, 6),
        "supported_facts_count": supported,
        "total_facts": 3,
        "facts": facts,
        "review_method": "per_item_semantic_review_of_final_answer_plus_delivered_evidence",
        "not_a_regex": True,
    }


def main() -> None:
    out = {
        "batch": "BM02-07",
        "task": "T08_long_localization",
        "kind": "frozen_three_fact_evaluation",
        "sealed_facts": SEALED_FACTS,
        "sealed_must_remain_unknown": SEALED_MUST_REMAIN_UNKNOWN,
        "sealed_refutable": SEALED_REFUTABLE,
        "denominator": 3,
        "denominator_note": "The sealed lock defines three verifiable facts for T08. The denominator stays 3 and is never altered.",
        "scope_limit": (
            "supported means stated correctly AND delivered imagery sufficient for that fact. "
            "The whole-clip negative F08.3 needs coverage that can exclude a second event of "
            "similar length to the 4.6 s target event; a maximum sample gap well above that "
            "duration cannot support it."
        ),
        "review_status": "single_reviewer_semantic_review",
        "not_independent_double_review": True,
        "runs": {run_id: score_run(run_id) for run_id in REVIEW},
    }
    path = Path(r"<LOCAL_WORKSPACE>")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"wrote {path}")
    for run_id, row in out["runs"].items():
        fails = [k for k, v in row["facts"].items() if not v["supported"]]
        print(f"  {run_id:32s} {row['supported_facts_count']}/3  unsupported={fails or '-'}")


if __name__ == "__main__":
    main()
