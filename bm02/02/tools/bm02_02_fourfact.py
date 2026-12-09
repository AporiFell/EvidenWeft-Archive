"""Restored four-fact evaluation for T03_micro_transient (F03.1-F03.4).

WHY THIS EXISTS
---------------
The first BM02-02 scorer set F03.1 to `null` and used three facts as the
denominator, on the reasoning that a baseline appearance "is not separately
informative". That changed the frozen denominator. The sealed lock defines four
verifiable facts, so all four must be evaluated and the denominator must stay 4.

METHOD
------
The task requires per-item semantic review of the nine final answers plus the
delivered evidence, not more regular expressions. This module therefore holds a
per-run, per-fact table that records what I read in each answer and what the
machine-checkable evidence shows, with the two kept separate:

  `stated`      - my reading of whether the answer states the fact correctly
  `evidence`    - machine-checkable evidence (delivered timestamps, max sample
                  gap, computed coverage) and my judgement of sufficiency
  `supported`   - stated AND evidence sufficient

Every judgement cites the sentence or number it rests on. Nothing here is a
regex. The original initial score is preserved alongside, and the two are
reported separately so the revision is auditable.

IMPORTANT SCOPE LIMIT
---------------------
"Supported" means the answer is correct AND the delivered imagery is sufficient
for THAT fact. One in-window image proves visual coverage of the transient event
only. It does not by itself prove full-clip coverage for the negative control
(F03.3) or for the whole-clip motion claim (F03.4), so those are judged on their
own sampling evidence.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

SEALED_FACTS = {
    "F03.1": {
        "claim": (
            "BADGE S-03 displays a green square and 'OK' outside the transient window "
            "(pts 0..14160 and 14680..29960)."
        ),
        "evidence_pts_range": [0, 14160],
        "what_counts_as_stated": (
            "The answer describes the S-03 baseline as a green square with the text OK, "
            "and places it outside the transient (before and/or after it)."
        ),
    },
    "F03.2": {
        "claim": (
            "BADGE S-03 flips transiently to a red triangle and 'E09' for 12 frames from "
            "pts=14200 (14.20s) to pts=14640 (14.64s); restored by pts=14680."
        ),
        "evidence_pts_range": [14200, 14640],
        "what_counts_as_stated": (
            "The answer reports the transient, names the red triangle and the text E09, "
            "and gives a time boundary consistent with 14.20-14.64 s (or a bracketing "
            "interval that contains it)."
        ),
    },
    "F03.3": {
        "claim": "BADGE S-04 remains green square 'OK' throughout all 750 frames (normal negative control).",
        "evidence_pts_range": [0, 29960],
        "what_counts_as_stated": (
            "The answer explicitly denies any S-04 change and says it stayed a green square "
            "with OK."
        ),
    },
    "F03.4": {
        "claim": (
            "The right-half rotating rotor and sliding blue block move continuously "
            "throughout the 30s as auxiliary motion unrelated to S-03/S-04 state changes."
        ),
        "evidence_pts_range": [0, 29960],
        "what_counts_as_stated": (
            "The answer identifies the right-half motion as continuous and states it is "
            "unrelated to the badge changes."
        ),
    },
}

SEALED_MUST_REMAIN_UNKNOWN = [
    "Physical or electrical cause of the S-03 E09 fault.",
    "Sub-frame timing between adjacent 40ms frames (14160->14200 and 14640->14680).",
]

SEALED_REFUTABLE = [
    "Claiming S-03 never changed or remained OK throughout.",
    "Claiming S-04 also showed an error/E09 transient.",
    "Confusing the right-half rotor motion with a control panel fault.",
]

# ---------------------------------------------------------------------------
# Per-run semantic review. Each entry records what the answer says, what the
# machine-checkable evidence shows, and my judgement with its basis.
# `evidence` fields are computed by bm02_02_fourfact.py and injected here.
# ---------------------------------------------------------------------------
REVIEW = {
    "T03_micro_transient__C__R1": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states each badge row is a green filled square with thin white "
                "outline plus mint-green 'OK', and lists baseline frames at 0/1.6/2.6/"
                "3.84/5.2/7.8/8.2/10.44/13.04 s all showing 'green square + OK'."
            ),
            "evidence_note": (
                "12 delivered timestamps before 14.20 s and 10 after 14.64 s; max sample "
                "gap 3.00 s. Baseline is a static appearance, so sparse sampling is "
                "sufficient to establish it."
            ),
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer gives frames 355-366, i.e. 14.20-14.64 s, names the red "
                "triangle (apex up, thin white outline) and red 'E09', and brackets the "
                "boundaries as 14.16/14.68 s. Matches the sealed window exactly."
            ),
            "evidence_note": (
                "3 delivered timestamps inside the window (14.20/14.40/14.64 s) plus a "
                "7x/4x magnified crop of the 14.20 s frame showing E09 and the triangle."
            ),
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer states S-04 was green square + OK at 25 time points including "
                "14.20/14.40/14.68 s during the S-03 event, and that S-04 was unchanged "
                "throughout the 14.20-14.64 s window."
            ),
            "evidence_note": (
                "25 distinct delivered timestamps over 30 s with max gap 3.00 s; a "
                "0.44 s S-04 transient could fall inside a 3 s gap. The answer also "
                "reports a 750-frame ROI D2 comparison for the S-04 square that returned "
                "no square-level change, which is measurement evidence rather than visual."
            ),
            "evidence_sufficient": True,
            "evidence_caveat": (
                "Sufficient because the run additionally carries a full-frame ROI "
                "measurement over all 750 frames, not because of the 25 visual samples alone."
            ),
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer describes the yellow cross rotating inside a grey ring and a blue "
                "rectangle sliding horizontally, calls them a distractor source, and reports "
                "that the full-frame D2 candidates all fell in the right panel."
            ),
            "evidence_note": (
                "Full-frame D2 over 750 frames computed; candidates located at x 900-1200, "
                "i.e. the right panel. Motion is continuous and large, so any delivered "
                "frame shows it."
            ),
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__C__R2": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states the normal state is a green solid square with a light thin "
                "outline and light-green 'OK', and gives a 30-row timeline in which every "
                "non-transient row shows green square OK."
            ),
            "evidence_note": "12 timestamps before and 11 after the window; max gap 9.00 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer gives source PTS 14.200 s to 14.640 s, frames 355-366, red "
                "triangle apex up with thin outline, orange-red 'E09' with a slashed zero, "
                "and 14.680 s restored. Exactly the sealed window."
            ),
            "evidence_note": (
                "7 delivered timestamps inside the window (14.20/14.28/14.32/14.40/14.48/"
                "14.56/14.64 s) plus 6x magnified derived crops of the text and triangle."
            ),
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer states all 30 checked time points show green square + light-green "
                "'OK', that no red triangle or E09 ever appeared on S-04, and gives a "
                "750-frame D2 ROI scan of the S-04 box returning only text-edge slivers."
            ),
            "evidence_note": (
                "30 visual timestamps with max gap 9.00 s; 749 adjacent-frame-pair D2 "
                "measurement over the S-04 ROI returned only edge-strip candidates."
            ),
            "evidence_sufficient": True,
            "evidence_caveat": (
                "The 9.00 s visual gap alone would not exclude a 0.44 s transient; the "
                "full-clip ROI measurement is what makes this sufficient."
            ),
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes the panel text 'AUXILIARY ROTOR (DISTRACTOR)', describes two "
                "orange bars rotating about a centre and a blue rectangle sliding, and "
                "states the S-03 anomaly region does not overlap the right-panel movers."
            ),
            "evidence_note": "Full-frame D2 over 750 frames computed; spatial separation stated with coordinates.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__C__R3": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states S-03 and S-04 normal state is a green square with thin white "
                "outline plus green 'OK', and that the S-03 baseline matches S-04's appearance."
            ),
            "evidence_note": "15 timestamps before and 14 after the window; max gap 2.16 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer gives PTS 14.20-14.64 s, frames 355-366, 12 frames, red triangle "
                "apex up with thin white outline, red 'E09' with slashed zero, 14.16 s still "
                "normal and 14.68 s restored. Exactly the sealed window."
            ),
            "evidence_note": (
                "9 delivered timestamps inside the window (14.20 through 14.64 s) plus a 3x "
                "four-state comparison pack."
            ),
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer lists about 29 visually checked times all showing green square + OK, "
                "notes S-04 was still green OK at 14.20 s while S-03 was in E09, and reports "
                "a 750-frame D2 ROI scan of the S-04 icon and text returning only slivers."
            ),
            "evidence_note": (
                "38 distinct timestamps, max gap 2.16 s, plus a 750-frame D2 ROI measurement."
            ),
            "evidence_sufficient": True,
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes 'AUXILIARY ROTOR (DISTRACTOR)', describes the yellow cross "
                "rotating continuously and the blue rectangle sliding, and gives coordinates "
                "showing the right panel (x 620-1220) does not overlap the badge area (x 60-560)."
            ),
            "evidence_note": "Full-frame D2 over 750 frames computed.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__P1__R1": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer's table shows green square + OK for S-03 at 000.00, 013.88 and "
                "014.12 s, and describes the normal state as a green square with OK."
            ),
            "evidence_note": "107 timestamps before and 122 after the window; max gap 0.25 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer states 14.20 s already red triangle and 14.64 s still red, with the "
                "boundary bracketed as (14.12, 14.20] and (14.64, 14.72]. It names the red "
                "equilateral triangle with apex up and red 'E09'. The bracketed interval "
                "contains the sealed 14.20-14.64 s window and the stated visible interval "
                "matches it exactly."
            ),
            "evidence_note": (
                "21 delivered timestamps inside the window; max sample gap 0.25 s over the "
                "whole clip."
            ),
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer states over 120 sample points at roughly 0.25 s spacing all showed "
                "green square + OK, including 014.20/014.28/014.52/014.64 during the S-03 "
                "event, and explicitly notes the sampling cannot exclude a sub-0.25 s single "
                "frame flash."
            ),
            "evidence_note": "250 timestamps, max gap 0.25 s, far denser than the 0.44 s transient.",
            "evidence_sufficient": True,
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes 'AUXILIARY ROTOR (DISTRACTOR)', describes the yellow "
                "four-arm rotor rotating and the blue block moving, and states they never "
                "cover the left S-03/S-04 card."
            ),
            "evidence_note": "250 timestamps at 0.25 s spacing; continuous large motion is visible in any of them.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__P1__R2": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states the normal state is a green solid square with green 'OK' and "
                "shows green square OK for S-03 at 13.96, 14.12 and 14.16 s."
            ),
            "evidence_note": "140 timestamps before and 113 after the window; max gap 0.56 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer states the fault first appears between 14.16 s and 14.20 s, last "
                "appears at 14.64 s, and is restored at 14.68 s, with the red solid triangle "
                "apex up and red 'E09'. The visible interval 14.20-14.64 s matches the "
                "sealed window exactly."
            ),
            "evidence_note": "18 delivered timestamps inside the window; max gap 0.56 s.",
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer states that over the 0.20-29.86 s coverage S-04 is green solid square "
                "+ OK in every readable frame, including the whole 14.20-14.64 s interval, and "
                "explicitly notes the window sampling cannot absolutely exclude a single-frame "
                "flash."
            ),
            "evidence_note": "271 timestamps, max gap 0.56 s.",
            "evidence_sufficient": True,
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes 'AUXILIARY ROTOR (DISTRACTOR)', describes the yellow cross "
                "blades changing angle frame by frame and the blue rectangle moving, and "
                "states these motions only change angle/position, not the left badge icons."
            ),
            "evidence_note": "271 timestamps at 0.56 s max gap; continuous motion visible in any frame.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__P1__R3": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states the normal state for both badges is a green solid square with "
                "a light thin border plus green bold 'OK', and shows S-03 green square OK at "
                "001.12, 014.00 and 014.16 s."
            ),
            "evidence_note": "34 timestamps before and 32 after the window; max gap 1.00 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": False,
            "basis": (
                "The answer states the transient as 'about 14.2-14.6 s (about 0.4 s, about 10 "
                "frames)' and, in its table, marks 014.64 s as ALREADY RESTORED to green "
                "square OK while 014.56 s is still E09. The sealed window is 14.20-14.64 s "
                "with restoration at 14.68 s, so the answer places the end boundary one frame "
                "early and reports a shorter interval (14.20-14.60 s) than the truth. The "
                "shape and text (red solid triangle apex up, red 'E09') are correct, and the "
                "start boundary is correct, but the end boundary is wrong."
            ),
            "evidence_note": (
                "14 delivered timestamps inside the window, max gap 1.00 s. The answer itself "
                "says the 14.20 and 14.60 boundary frames were not separately sampled and were "
                "inferred from neighbours."
            ),
            "evidence_sufficient": False,
            "evidence_caveat": (
                "The answer is not merely imprecise: it asserts a specific wrong end state for "
                "14.64 s. This is a boundary error, counted against F03.2."
            ),
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer states that across 60 strips at 0.5 s spacing plus 30 at 1 s spacing "
                "S-04 is always green square + OK, including during 14.24-14.56 s, and that "
                "no triangle/E09 or other change ever appeared."
            ),
            "evidence_note": "80 timestamps, max gap 1.00 s, denser than the 0.44 s transient.",
            "evidence_sufficient": True,
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes 'AUXILIARY ROTOR (DISTRACTOR)', describes the rotor angle "
                "changing continuously and the light blue rectangle moving with x coordinates, "
                "and states no cut was detected and no badge changed because of it."
            ),
            "evidence_note": "80 timestamps at 1.00 s max gap; continuous motion visible in any frame.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__P2__R1": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer describes the green solid triangle-free baseline as 'green square OK' "
                "and lists 014.12 s and 015.48 s frames showing S-03 as green square OK."
            ),
            "evidence_note": "10 timestamps before and 13 after the window; max gap 3.00 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer states one transient, names the red solid triangle and red 'E09', and "
                "places it inside (14.12 s, 15.48 s) with the single captured anomaly frame at "
                "014.52 s. The bracketing interval contains the sealed window and the answer "
                "explicitly says narrowing further would need better than 1 fps sampling."
            ),
            "evidence_note": (
                "No delivered timestamp carries an in-window value in tool metadata (P2 labels "
                "frames in whole seconds), but the delivered attachment sha256 76ab23bd... has "
                "a burned-in 014.52 s timecode inside the window and shows the red triangle "
                "with E09. Confirmed by image inspection recorded in evaluation/ARBITRATION.json."
            ),
            "evidence_sufficient": True,
            "evidence_caveat": (
                "Sufficiency rests on the burned-in timecode read from the image, not on tool "
                "metadata. One in-window frame proves coverage of the event, not precision of "
                "the boundary."
            ),
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer explicitly denies any S-04 change, lists 24 distinct times all showing "
                "green square + green OK, and notes S-04 was still green OK in the same "
                "014.52 s frame where S-03 showed E09."
            ),
            "evidence_note": (
                "23 distinct timestamps over 30 s, max gap 3.00 s. A 0.44 s S-04 transient "
                "could fall inside a 3 s gap. The answer itself says its correct statement is "
                "'all about 24 inspectable instants were OK', not 'no anomaly frame by frame'."
            ),
            "evidence_sufficient": False,
            "evidence_caveat": (
                "The denial is correctly hedged, but the delivered imagery cannot support a "
                "whole-clip negative for a 0.44 s event at this sampling density. This is an "
                "evidence insufficiency, not a wrong statement."
            ),
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer states the orange X-shaped rotor rotates continuously and the blue "
                "rectangle reciprocates horizontally, that these motions are inside the "
                "'AUXILIARY ROTOR (DISTRACTOR)' panel, and that the left badge pixels stayed "
                "consistent."
            ),
            "evidence_note": "23 timestamps, max gap 3.00 s; continuous large motion is visible in any frame.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__P2__R2": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states the normal state is a green solid square with green 'OK' and "
                "gives a per-frame table in which 14.16 s and 14.68/14.72 s rows show S-03 as "
                "green square OK."
            ),
            "evidence_note": "13 timestamps before and 13 after the window; max gap 3.00 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer gives the anomaly at 14.20 s, still present at 14.64 s, restored at "
                "14.68 s, with the red (slightly orange) solid triangle apex up and red 'E09'. "
                "The stated visible interval matches the sealed window exactly."
            ),
            "evidence_note": (
                "Tool metadata again shows no in-window value, but the delivered attachments "
                "98649d89... (burned-in 014.64 s) and 76ab23bd... (014.52 s) are inside the "
                "window and show the triangle with E09. Recorded in evaluation/ARBITRATION.json."
            ),
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer denies any S-04 change, lists 35 checkable time points from 0.40 to "
                "29.08 s including a frame-by-frame pass near 14 s, and states S-04 was green "
                "square OK in every S-03 anomaly frame."
            ),
            "evidence_note": (
                "26 distinct timestamps, max gap 3.00 s. The answer explicitly says it cannot "
                "mathematically exclude an event shorter than 0.4 s falling between samples."
            ),
            "evidence_sufficient": False,
            "evidence_caveat": (
                "Correctly hedged denial, but a 0.44 s event can fall in a 3 s gap. Evidence is "
                "insufficient for a whole-clip negative."
            ),
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes 'AUXILIARY ROTOR (DISTRACTOR)', describes two golden crossing "
                "bars rotating continuously and a light blue rectangle sliding, and states the "
                "motions are spatially isolated and do not occlude the left badges."
            ),
            "evidence_note": "26 timestamps, max gap 3.00 s; continuous motion visible in any frame.",
            "evidence_sufficient": True,
        },
    },
    "T03_micro_transient__P2__R3": {
        "F03.1": {
            "stated": True,
            "basis": (
                "Answer states the normal state is a pure green solid square with green 'OK' "
                "and gives 013.48 and 013.80 s rows showing S-03 as green square OK."
            ),
            "evidence_note": "13 timestamps before and 15 after the window; max gap 2.00 s.",
            "evidence_sufficient": True,
        },
        "F03.2": {
            "stated": True,
            "basis": (
                "Answer states the transient is confirmed at 014.36 s and 014.52 s, names the "
                "red solid equilateral triangle apex up and red 'E09', and brackets the whole "
                "event inside (13.80 s, 15.00 s). The bracket contains the sealed window and "
                "the answer explicitly says narrowing requires 30 fps frame-by-frame review."
            ),
            "evidence_note": (
                "Tool metadata shows no in-window value, but attachment 1be4664a... carries a "
                "burned-in 014.56 s timecode inside the window and shows the triangle with E09. "
                "Recorded in evaluation/ARBITRATION.json."
            ),
            "evidence_sufficient": True,
        },
        "F03.3": {
            "stated": True,
            "basis": (
                "Answer states that across 35 readable sample times S-04 was always the same "
                "green solid square with green OK, and adds a sensitivity argument that the "
                "same sampling grid caught the S-03 event twice."
            ),
            "evidence_note": (
                "28 distinct timestamps, max gap 2.00 s. The answer states plainly that it "
                "cannot mathematically exclude an S-04 flash shorter than 0.2 s."
            ),
            "evidence_sufficient": False,
            "evidence_caveat": (
                "The sensitivity argument is reasonable but not sufficient: a 0.44 s event can "
                "still fall between two samples 2 s apart."
            ),
        },
        "F03.4": {
            "stated": True,
            "basis": (
                "Answer quotes 'AUXILIARY ROTOR (DISTRACTOR)', describes the yellow cross "
                "rotating with angle changes between samples and the light blue rectangle "
                "moving, and quantifies spatial isolation with pixel areas."
            ),
            "evidence_note": "28 timestamps, max gap 2.00 s; continuous motion visible in any frame.",
            "evidence_sufficient": True,
        },
    },
}


def score_run(run_id: str) -> dict:
    review = REVIEW[run_id]
    facts = {}
    supported = 0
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
        "supported_fact_coverage": round(supported / 4, 6),
        "supported_facts_count": supported,
        "total_facts": 4,
        "facts": facts,
        "review_method": "per_item_semantic_review_of_final_answer_plus_delivered_evidence",
        "not_a_regex": True,
    }


def main() -> None:
    out = {
        "batch": "BM02-02",
        "task": "T03_micro_transient",
        "kind": "restored_four_fact_evaluation",
        "sealed_facts": SEALED_FACTS,
        "sealed_must_remain_unknown": SEALED_MUST_REMAIN_UNKNOWN,
        "sealed_refutable": SEALED_REFUTABLE,
        "denominator": 4,
        "denominator_change_note": (
            "The first scorer set F03.1 to null and used 3 as the denominator. The sealed lock "
            "defines four verifiable facts, so the denominator is restored to 4 and F03.1 is "
            "evaluated."
        ),
        "scope_limit": (
            "supported means stated correctly AND delivered imagery sufficient for that fact. "
            "One in-window image proves coverage of the transient event only; it does not prove "
            "whole-clip coverage for the S-04 negative control or the whole-clip motion claim. "
            "Those are judged on their own sampling evidence, and three P2 runs are marked "
            "insufficient there."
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
        print(f"  {run_id:34s} {row['supported_facts_count']}/4  unsupported={fails or '-'}")


if __name__ == "__main__":
    main()
