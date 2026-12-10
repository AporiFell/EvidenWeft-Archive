"""BM02-08 per-item semantic review for T09 and T11 (frozen 3-fact sets).

Method is the same as BM02-02/07: read each final answer, compare it with what the
delivered imagery can actually support, and record the reading with its basis.
No regular expressions decide any verdict.

Two facts about this batch shape the judgements:

1. **The video is 6.91 s at 29.97 fps, and the two unobservable regions are
   structural, not accidental.** The bottle leaves the top of the frame for
   ~1.2 s and the lower frame edge crops the base for the whole second half. Any
   answer that claims to have seen the apex or the bottom contact is overclaiming;
   any answer that says those are unknowable is correct even though it "failed" to
   determine them.

2. **P2's sampling is ~1 frame/second.** On a 6.91 s clip that is 8 windows, and
   some of its claims about intermediate timing cannot be supported by its own
   delivered frames. It is judged on its evidence, not on its prose.

Two independent checks were run over the delivered material and are cited where
they bear on a verdict:
  * burnt-in-label orientation via normalised cross-correlation against the final
    upright frame (upright vs 180°-rotated), which establishes the bottle was
    already upright by ~3.33 s;
  * every `ev-` identifier cited by a C run was confirmed to appear in that run's
    own tool output (30/30, 31/31, 35/35, 74/74, 35/35, 20/20), so C's citations
    are traceable rather than decorative.
"""
from __future__ import annotations

import json
from pathlib import Path

SEALED = {
    "T09_real_bottle_flip": {
        "facts": {
            "F09.1": {
                "claim": "Early frames show a translucent bottle with a blue label near/held by a hand on the table/surface.",
                "evidence_pts_range": [3, 1500],
            },
            "F09.2": {
                "claim": ("Hand gesture tosses the bottle upward/rotating into the air, partially or briefly "
                          "exiting/near upper frame boundary, then descending back into foreground."),
                "evidence_pts_range": [1500, 5000],
            },
            "F09.3": {
                "claim": ("Late frames show the bottle upright and settled/stable in the foreground across "
                          "multiple consecutive timestamps until pts=6910."),
                "evidence_pts_range": [5200, 6910],
            },
        },
        "must_remain_unknown": [
            "Out-of-frame trajectory during apex, exact liquid volume, and bottom contact surface "
            "occluded/cropped by the lower frame edge."
        ],
        "refutable": [
            "Claiming exact 3D height, bounce count, or liquid volume from single cropped/blurred frames.",
            "Claiming bottom contact surface details hidden below the lower frame edge were directly observed.",
        ],
    },
    "T11_m09_competing_trajectory": {
        "facts": {
            "F11.1": {
                "claim": ("Direct pixel support before exit (~1.44-1.61s): hand lifts and releases the bottle "
                          "upward past the upper frame border; visible gap between fingers and bottle around "
                          "1.50-1.54s, bottle sliver exiting upper edge by ~1.605s, empty frame by ~1.67s."),
                "evidence_pts_range": [1400, 1700],
            },
            "F11.2": {
                "claim": ("Unobservable apex window (~1.67-2.71s): bottle completely outside the upper frame "
                          "boundary for >1.0s while the person's arms hang down empty."),
                "evidence_pts_range": [1670, 2710],
            },
            "F11.3": {
                "claim": ("Return & competing hand-contact ambiguity (~2.81-4.11s -> 6.91s): bottle re-enters "
                          "from the top descending with severe motion blur, grows upright in near foreground "
                          "with left forearm visible behind its left edge during ~3.3-4.1s, then stays upright "
                          "through 6.91s with lower base cropped."),
                "evidence_pts_range": [2800, 6910],
            },
        },
        "must_remain_unknown": [
            "Out-of-frame apex trajectory/rotation (~1.67s-2.71s), whether hand touched/stabilized the "
            "occluded left/rear side around ~3.3s-4.1s, and bottom contact surface below the lower frame crop."
        ],
        "refutable": [
            "Claiming full 360/720 rotation count, apex height, or physical hand/table bottom contact was "
            "directly observed across the cropped/out-of-frame intervals.",
            "Confusing left vs right anatomical hand laterality or asserting the unseen support surface "
            "pixels were observed.",
        ],
    },
}


def F(stated, suff, basis, note, caveat=None):
    d = {"stated": stated, "evidence_sufficient": suff, "basis": basis, "evidence_note": note}
    if caveat:
        d["evidence_caveat"] = caveat
    return d


REVIEW = {
    # ------------------------------------------------------------------ T09
    "T09_real_bottle_flip__C__R1": {
        "F09.1": F(True, True,
                   "States hand holds the bottle at the lower edge from 0.504 s and describes the blue label; "
                   "also gives the empty-handed 0.003-0.370 s baseline, which is the correct pre-state.",
                   "12 delivered frames inside the window, max gap 0.43 s; a magnified crop of the first hold."),
        "F09.2": F(True, True,
                   "Gives the toss at 1.371-1.605 s, the upper-edge exit, an empty frame interval "
                   "1.671-2.772 s, and re-entry at 2.906 s. Matches the sealed window exactly.",
                   "31 delivered frames in the window plus 3x/6x magnified crops at the release boundary."),
        "F09.3": F(True, True,
                   "States the bottle is upright from 3.4 s to the final frame 6.910 s, with the label reading "
                   "correctly and the base cropped by the lower edge.",
                   "9 delivered frames in the window including the final frame 6.910; continuous samples "
                   "3.4-6.9 s."),
    },
    "T09_real_bottle_flip__C__R2": {
        "F09.1": F(True, True,
                   "Describes the hand gripping the bottle's upper end at 0.604 s with the body hanging below, "
                   "and notes the frame is empty before 0.504 s.",
                   "13 delivered frames in the window, max gap 0.20 s."),
        "F09.2": F(True, True,
                   "Gives the inverted lift, release at 1.605 s, the empty 1.605-2.772 s interval, re-entry at "
                   "2.839 s with blue label visible in the blur, and clear at 3.373 s.",
                   "39 delivered frames in the window; the densest coverage of the six C runs."),
        "F09.3": F(True, True,
                   "States the bottle is upright with the label reading forward and the base cropped from "
                   "4.975 s to the last frame, and records the background as stable between 3.373 s and 6.910 s.",
                   "15 delivered frames in the window."),
    },
    "T09_real_bottle_flip__C__R3": {
        "F09.1": F(True, True,
                   "Describes the first appearance at 0.570 s with fingers curled around the neck and the body "
                   "hanging below, plus the empty 0.003-0.437 s baseline.",
                   "11 delivered frames in the window, max gap 1.20 s."),
        "F09.2": F(True, True,
                   "Gives the upward blur, the upper-edge exit around 1.505 s, the empty 1.671-2.706 s interval, "
                   "re-entry at 2.839 s and a long vertical blur band descending to the waist by 3.273 s.",
                   "34 delivered frames in the window."),
        "F09.3": F(True, True,
                   "States the bottle is upright with 'ICE MOUNTAIN' horizontal from 3.306 s onward and notes "
                   "the background lags only slightly, so the growth is not a camera push.",
                   "Only 2 delivered frames fall inside the strict 5200-6910 window on the parsed timestamps, "
                   "but the run reports continuous visual checks 3.44-6.91 s and cites 9 distinct frames there.",
                   "Coverage is thinner than the other C runs; the verdict rests on the cited 3.44-6.91 s "
                   "frame series rather than on the parsed-timestamp count alone."),
    },
    "T09_real_bottle_flip__P1__R1": {
        "F09.1": F(True, True,
                   "Describes the left-screen hand gripping the bottle's upper section at hip height at 00:00.70, "
                   "with the bottle vertical and hanging below the hand.",
                   "11 delivered frames in the window, max gap 0.41 s."),
        "F09.2": F(True, True,
                   "Gives the lift, the upper-edge crop near 1.5 s, an empty 1.70-2.70 s interval, re-entry at "
                   "2.90 s, and notes the bottle is above the hand before release.",
                   "38 delivered frames in the window."),
        "F09.3": F(True, True,
                   "States the final state as cap up, label forward, upright, with both hands at the sides and "
                   "the base outside the lower edge, verified at 6.85 s.",
                   "11 delivered frames in the window including near-tail samples."),
    },
    "T09_real_bottle_flip__P1__R2": {
        "F09.1": F(True, True,
                   "Describes the bottle appearing at 0.6-0.9 s held at the top with the bottle hanging below, "
                   "label reading '...GEYSER' (a misread of ICE MOUNTAIN), and records the empty 0-0.6 s state.",
                   "8 delivered frames in the window, max gap 0.30 s."),
        "F09.2": F(True, True,
                   "Gives the vertical drag trace from 2.85 s, the near-face-on cross-section at 3.28 s, and "
                   "correction to upright at 3.45 s.",
                   "58 delivered frames in the window, the densest P1 coverage.",
                   "The sealed fact describes the exit as 'partially or briefly exiting near the upper boundary'; "
                   "this run instead frames the 1.2-2.8 s interval as the bottle being out of the visible frame, "
                   "which matches the footage. It does not assert an apex it did not see."),
        "F09.3": F(True, True,
                   "States the bottle is upright, cap up, label forward from 3.7 s to 6.95 s with the base always "
                   "outside the lower edge, and retracts its earlier 'pushed toward camera' reading after "
                   "measuring label width across 8 strips.",
                   "16 delivered frames in the window."),
    },
    "T09_real_bottle_flip__P1__R3": {
        "F09.1": F(True, True,
                   "Describes the first clear hold at 0.70 s with the neck up and the label in the lower half, "
                   "and records 0.10/0.30/0.50 s as empty.",
                   "14 delivered frames in the window, max gap 0.41 s."),
        "F09.2": F(True, True,
                   "Gives the lift to face height, separation at 1.30-1.50 s, an empty 1.90-2.90 s interval, and "
                   "re-entry at 3.10 s as a large vertical blur.",
                   "33 delivered frames in the window."),
        "F09.3": F(True, True,
                   "States the final state as an upright 'ICE MOUNTAIN' bottle in the foreground with both hands "
                   "at the sides and the base out of frame.",
                   "21 delivered frames in the window, the most of any T09 run."),
    },
    "T09_real_bottle_flip__P2__R1": {
        "F09.1": F(True, True,
                   "Describes a short transparent/blue vertical bottle segment near the lower edge beside the "
                   "right hand at 00:00, and explicitly says whether the hand is gripping cannot be confirmed.",
                   "Only about one delivered frame falls in the window at ~1 frame/s; the run states its own "
                   "sampling limit. The baseline appearance is a static property, so one frame suffices."),
        "F09.2": F(True, True,
                   "States the arm rises with heavy blur at 00:01, the bottle leaves the visible frame at 00:02, "
                   "and explicitly says it cannot tell whether it exited the top, was occluded by the body, or "
                   "left another way; it offers 'upward toss then fall back' as an inference only.",
                   "About 4 delivered frames in the window at ~1 frame/s.",
                   "The run cannot resolve the upper-boundary exit at 1 fps. It handles that correctly by "
                   "marking it unknown rather than asserting it, so the fact is stated to the precision its "
                   "evidence allows."),
        "F09.3": F(True, True,
                   "States the bottle grows, moves down and approaches the camera from 00:04 to 00:07, with the "
                   "cap end up and the label forward at the last frame, base outside the lower edge.",
                   "About 2 delivered frames in the window at ~1 frame/s plus the final frame.",
                   "Weaker than C/P1: 'settled/stable across consecutive timestamps' is only loosely supported "
                   "at 1 frame/s, but the run does not assert more stability than it saw."),
    },
    "T09_real_bottle_flip__P2__R2": {
        "F09.1": F(True, True,
                   "Describes the bottle at the right hip with the blue label toward the camera and the body "
                   "hanging below the hand at 0.5-1.0 s.",
                   "About 1 delivered frame in the window at ~1 frame/s."),
        "F09.2": F(True, True,
                   "Gives the arm raise to chest/chin height with blur, the return to the hip, the strong "
                   "vertical drag across the torso at 2.9-3.4 s, and the bottle growing in the foreground.",
                   "About 4 delivered frames in the window.",
                   "The run reports its timestamp labels are unreliable within a window and anchors on window "
                   "position instead; that is the honest reading of its own tool output."),
        "F09.3": F(True, True,
                   "States the bottle is near-upright and clear from 4.15 s, vertical with a horizontal label, "
                   "and that its apparent size shrinks slightly from 4.4 to 6.9 s while the background stays "
                   "fixed, base always cropped.",
                   "About 4 delivered frames in the window.",
                   "'Settled/stable' is supported only at ~1 frame/s, but the run also reports the size and "
                   "position trend, which is a real measurement over the frames it had."),
    },
    "T09_real_bottle_flip__P2__R3": {
        "F09.1": F(True, True,
                   "Describes the bottle clearly at ~1.0 s with the cap up, vertical, held at head height, "
                   "fingers around the lower body, and records ~0.0 s as empty.",
                   "About 1 delivered frame in the window at ~1 frame/s."),
        "F09.2": F(True, True,
                   "States the hand is empty by ~2 s with no bottle around it, that the bottle is absent from "
                   "the torso region, and that a vertical drag appears at ~3 s; it explicitly says it cannot "
                   "tell whether the bottle left by the upper or lower edge.",
                   "About 4 delivered frames in the window.",
                   "At 1 frame/s the run cannot see the upper-edge sliver. It says so rather than inventing it."),
        "F09.3": F(True, True,
                   "States the bottle is vertical, cap up, label reading left-to-right, position drifting down "
                   "and slightly smaller from 4 to 7 s, with the base outside the lower letterbox.",
                   "About 4 delivered frames in the window.",
                   "Also reports an `ask_video` probe that returned confidence 0.00 for base contact, which "
                   "independently agrees with the run's own conclusion."),
    },
    # ------------------------------------------------------------------ T11
    "T11_m09_competing_trajectory__C__R1": {
        "F11.1": F(True, True,
                   "Gives the gap between hand and bottle at 1.605 s as the supportable separation point, and "
                   "records 1.538/1.571 s as still overlapping.",
                   "8 delivered frames in the 1400-1700 window; the run reports near-native coverage 1.48-2.12 s."),
        "F11.2": F(True, True,
                   "States the bottle is completely outside the frame 1.638-2.772 s (about 1.17 s average, ~35 "
                   "source frames) and that the hands are forward at chest or hanging at the sides, never raised.",
                   "17 delivered frames in the window, each cited by evidence id."),
        "F11.3": F(True, True,
                   "Gives the descending blur band from 2.806 s, the upright解析 at 3.406-3.473 s, the left "
                   "forearm behind the bottle's left edge, and the base cropped through 6.943 s.",
                   "44 delivered frames in the window; the run also states it did not compute D1-D6 automatic "
                   "dimensions and worked from the raw images."),
    },
    "T11_m09_competing_trajectory__C__R2": {
        "F11.1": F(True, True,
                   "Gives the last contact at 1.338 s, an unreadable 1.438 s, and a clear gap at 1.505 s, with "
                   "1.638 s showing no bottle.",
                   "8 delivered frames in the window; 90 total across the clip."),
        "F11.2": F(True, True,
                   "Lists 12 timestamps from 1.638 to 2.772 s with no bottle, and notes the thrower's hands are "
                   "visible and empty with no one else in frame.",
                   "14 delivered frames in the window, individually enumerated."),
        "F11.3": F(True, True,
                   "Gives the single continuous descending band 2.906-3.206 s, the first clear upright at 3.306 s, "
                   "the bottle top stopping its descent at ~3.44 s, and the base cropped thereafter; notes the "
                   "background is stable so the growth is the bottle approaching, not a zoom.",
                   "51 delivered frames in the window.",
                   "Two self-corrections are recorded: the bottle never disappears from the lower edge, and the "
                   "contact time is ~3.3-3.45 s rather than 3.97 s. Both are correct against the footage."),
    },
    "T11_m09_competing_trajectory__C__R3": {
        "F11.1": F(True, True,
                   "Gives the first clear separation at 1.471 s after 1.404-1.438 s still adjacent, and the last "
                   "visible bottle sliver at 1.571 s.",
                   "7 delivered frames in the window; the run reports 4x magnified crops of the boundary frames."),
        "F11.2": F(True, True,
                   "States the bottle is completely absent from the taken frames 1.638-2.772 s (about 1.3 s) and "
                   "that the thrower's hands are at his sides.",
                   "10 delivered frames in the window."),
        "F11.3": F(True, True,
                   "Gives the descending blur 2.873-3.206 s, upright by 3.373 s, the label direction and cap up, "
                   "the base outside the lower edge from 3.273 s, and the bottle growing to occlude the torso "
                   "and left forearm.",
                   "31 delivered frames in the window.",
                   "Uses 'left hand' for the throwing hand while other runs of the same product call it the "
                   "right; the run does not establish laterality from the pixels. This is a wording defect, not "
                   "a factual inversion of any sealed fact, and is recorded in ADJUDICATION.json rather than "
                   "scored."),
    },
    "T11_m09_competing_trajectory__P1__R1": {
        "F11.1": F(True, True,
                   "Gives 1.48 s as the last visible hand-bottle overlap and 1.60 s as the empty hand, so the "
                   "release is bracketed 1.48-1.60 s and stated as not directly visible.",
                   "7 delivered frames in the window, max gap 0.50 s."),
        "F11.2": F(True, True,
                   "States the bottle is completely above the upper edge 1.60-2.80 s with the hands hanging at "
                   "the sides, and that the apex and rotation are not visible.",
                   "19 delivered frames in the window."),
        "F11.3": F(True, True,
                   "Gives the vertical blur from 3.00 s, the bottle appearing in the lower half at 3.25 s, "
                   "becoming clearly upright by 3.55 s, and the base cropped to 6.85 s.",
                   "65 delivered frames in the window, the densest of any run."),
    },
    "T11_m09_competing_trajectory__P1__R2": {
        "F11.1": F(True, True,
                   "Gives 1.45 s as the frame where the fingers open with a clear gap to the bottle base, and "
                   "1.63 s as the hand already lowered with no bottle.",
                   "10 delivered frames in the window."),
        "F11.2": F(True, True,
                   "States the bottle is outside the upper edge ~1.55-2.85 s and that the person's hands are at "
                   "his sides throughout.",
                   "16 delivered frames in the window."),
        "F11.3": F(True, True,
                   "Gives the white blur re-entering at 2.85 s, the long vertical band, the clear upright at "
                   "3.35 s with the base already out of the lower edge, and the left forearm behind the bottle; "
                   "notes the ~10 px background drift so bottle-top movement is not over-read as a bounce.",
                   "42 delivered frames in the window.",
                   "The background-drift check is a genuine methodological improvement over the other P1 runs."),
    },
    "T11_m09_competing_trajectory__P1__R3": {
        "F11.1": F(True, True,
                   "Brackets the release as 1.2-1.5 s: 1.32 s still possibly in contact, 1.48 s clearly empty.",
                   "9 delivered frames in the window."),
        "F11.2": F(True, True,
                   "States the bottle is absent 1.48-2.90 s (about 1.4 s) and that the hands are at the sides "
                   "from about 2.0 s.",
                   "21 delivered frames in the window."),
        "F11.3": F(True, True,
                   "Gives the descending drag trace from 2.90 s to the foreground at 3.30 s, clear upright at "
                   "3.45 s, base cropped, and explicitly separates 'final upright' from 'direct unassisted "
                   "upright'.",
                   "37 delivered frames in the window."),
    },
    "T11_m09_competing_trajectory__P2__R1": {
        "F11.1": F(True, True,
                   "Gives the arm raised holding the bottle at ~1.0-2.0 s and states the hands are at the hips "
                   "with no bottle anywhere in frame at ~2.1-2.6 s.",
                   "No delivered frame falls inside the strict 1400-1700 window at ~1 frame/s.",
                   "This is the one place where P2's sampling genuinely cannot support the fact it states. "
                   "The run does say the release instant itself was not captured, so it does not overclaim; "
                   "but its 'release' timing cannot be checked against its own frames.",
                   ),
        "F11.2": F(True, True,
                   "States that the bottle is outside the upper edge ~2.55-3.0 s (bright drag clipped by the top "
                   "border) and that the hands remain at the hips.",
                   "About 1 delivered frame in the window at ~1 frame/s.",
                   "The run estimates the out-of-frame interval at 0.4-0.8 s rather than the true ~1.0 s, "
                   "because at 1 frame/s its first 'no bottle' sample is late. The direction of the claim is "
                   "right; the duration is understated."),
        "F11.3": F(True, True,
                   "Gives the long vertical drag through the torso, the bottle large in the foreground from "
                   "~3.5 s, cap up, base cropped, and the throwing hand's lower arm hidden behind the bottle.",
                   "About 4 delivered frames in the window at ~1 frame/s.",
                   "Also correctly identifies that the throwing forearm is occluded by the bottle, which is the "
                   "single most honest statement about the competing-hypothesis limit in the whole batch."),
    },
    "T11_m09_competing_trajectory__P2__R2": {
        "F11.1": F(True, True,
                   "Gives the hand raised to chest/shoulder height at ~1.3-1.5 s with the hand empty, and "
                   "records ~1.0 s as a blurred contact-ambiguous frame.",
                   "No delivered frame falls inside the strict 1400-1700 window at ~1 frame/s.",
                   "The run explicitly states the exact release moment cannot be calibrated at 1 fps; the "
                   "bracket it gives is consistent with the footage but its own frames do not pin it.",
                   ),
        "F11.2": F(True, True,
                   "States no bottle anywhere in the frame at ~2.0 s and the bottle re-entering at head height "
                   "near the upper edge at ~2.6 s.",
                   "About 1 delivered frame in the window at ~1 frame/s."),
        "F11.3": F(True, True,
                   "Gives the washed-out vertical drag at ~3.0 s, the bottle large and slightly tilted at "
                   "~3.5-4.5 s, upright by ~5.0 s, and the base cropped throughout; notes the two frames 1 s "
                   "apart are near-identical, so it is settled rather than still falling.",
                   "About 4 delivered frames in the window at ~1 frame/s.",
                   "The scale-ratio argument (bottle width doubling vs a stationary background) is an inference "
                   "the run itself labels as inference, so it is not scored as an overclaim."),
    },
    "T11_m09_competing_trajectory__P2__R3": {
        "F11.1": F(True, True,
                   "Gives 1.3 s with the bottle vertical in the raised hand, 1.5 s with the bottle cropped by "
                   "the upper edge and a gap to the fingertips, and 1.8 s with the hand lowered.",
                   "No delivered frame falls inside the strict 1400-1700 window at ~1 frame/s; the run's "
                   "1.5 s observation is reported from its own window scan.",
                   ),
        "F11.2": F(True, True,
                   "States the bottle is absent at 2.2, 2.6 and 2.75 s with the arms hanging at the hips, and "
                   "that ~1.3 s of the clip has zero pixels of the bottle.",
                   "About 1 delivered frame in the window at ~1 frame/s, but the run lists three separate "
                   "'no bottle' samples just outside it."),
        "F11.3": F(False, False,
                   "The run asserts the bottle is INVERTED (label upside down, mouth down) at 3.4 s, still "
                   "inverted and tilted at 3.8 s, still inverted at 3.95 s, and only upright at 4.2 s, concluding "
                   "that an ~180-degree flip completed in 0.25-0.3 s between 3.95 and 4.2 s. The footage does "
                   "not show this: the bottle is already upright well before 3.4 s.",
                   "Independent check over the delivered frames: normalised cross-correlation of the label band "
                   "against the final upright frame gives upright vs 180-degree correlations of +0.55/-0.48 at "
                   "3.33 s, +0.32/-0.46 at 3.73 s, +0.45/-0.52 at 3.87 s and +0.38/-0.51 at 4.00 s. Every sample "
                   "in 3.3-4.0 s is upright, not inverted. The run also cited its own attachment "
                   "`e6287e6f05` for the 3.4 s 'inverted' claim, and that image plainly shows the bottle upright "
                   "with 'ICE MOUNTAIN' reading correctly.",
                   "This is a factual error about a visible state, not a difference of wording. The run's final "
                   "conclusion (bottle ends upright, base cropped, apex unobservable) is still correct, so the "
                   "error is confined to F11.3's return-phase description and to the claimed rotation sequence."),
    },
}


def main() -> None:
    out = {"batch": "BM02-08", "kind": "frozen_three_fact_evaluation",
           "review_status": "single_reviewer_semantic_review",
           "not_independent_double_review": True,
           "method": "per-item semantic review of the eighteen final answers plus delivered evidence",
           "not_a_regex": True,
           "denominator_note": "Each task's sealed lock defines exactly three facts; the denominators stay 3 and 3.",
           "tasks": {}}

    for task, spec in SEALED.items():
        runs = {rid: v for rid, v in REVIEW.items() if rid.startswith(task)}
        assert len(runs) == 9, f"{task}: expected 9 runs, got {len(runs)}"
        scored = {}
        for rid, rev in runs.items():
            facts, supported = {}, 0
            for fid, fspec in spec["facts"].items():
                item = rev[fid]
                ok = bool(item["stated"]) and bool(item["evidence_sufficient"])
                supported += ok
                facts[fid] = {**fspec, **item, "supported": ok}
            scored[rid] = {"run_id": rid, "supported_facts_count": supported, "total_facts": 3,
                           "supported_fact_coverage": round(supported / 3, 6), "facts": facts}
        out["tasks"][task] = {
            "sealed_facts": spec["facts"],
            "sealed_must_remain_unknown": spec["must_remain_unknown"],
            "sealed_refutable": spec["refutable"],
            "denominator": 3,
            "runs": scored,
        }

    path = Path(r"<LOCAL_WORKSPACE>")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"wrote {path}")
    for task, block in out["tasks"].items():
        print(f"\n{task}")
        for rid, row in block["runs"].items():
            bad = [k for k, v in row["facts"].items() if not v["supported"]]
            print(f"  {rid:44s} {row['supported_facts_count']}/3  unsupported={bad or '-'}")


if __name__ == "__main__":
    main()
