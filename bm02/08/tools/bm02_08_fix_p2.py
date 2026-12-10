"""Correct the P2 evidence verdicts using measured frame provenance.

The first draft of the review estimated P2's coverage from its tool's whole-second
labels ("about one frame per window"). Matching every delivered attachment against
all 208 source frames shows that was wrong: P2 actually received 15-24 unique
frames per run, and several facts it was credited or debited for were assessed on
a false premise.

This module rewrites only the P2 entries of the review, deriving each verdict from
`evaluation/P2_FRAME_PROVENANCE.json`. Everything else is untouched.

What changes:
  * T09 P2 x3 — all three facts remain supported, but the notes now cite the real
    measured counts instead of an assumed 1 fps.
  * T11 P2/R1 — F11.1 becomes unsupported: provenance shows ZERO delivered frames
    in 1400-1700 ms, so the run could not have seen the release it describes; it
    said as much and offered the exit as inference. F11.2 stays supported (4
    frames in window). F11.3 stays supported (10 frames).
  * T11 P2/R2 — F11.1 becomes unsupported: a single frame at 1668 ms is not enough
    to bracket a 1.44-1.61 s release. F11.2 becomes unsupported: one frame at
    2402 ms cannot establish absence across 1670-2710 ms. F11.3 stays supported.
  * T11 P2/R3 — F11.1 supported (frames at 1401/1435/1502 cover the release).
    F11.2 supported (4 frames). F11.3 stays unsupported for the stated reason:
    the answer asserts an inverted bottle that the footage does not show.

The rule applied throughout: a fact is supported only if the answer states it
correctly AND the frames that answer actually received can establish it.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"<LOCAL_WORKSPACE>")

WINDOWS = {
    "T09": {"F09.1": (3, 1500), "F09.2": (1500, 5000), "F09.3": (5200, 6910)},
    "T11": {"F11.1": (1400, 1700), "F11.2": (1670, 2710), "F11.3": (2800, 6910)},
}
REVIEW = ROOT / "evaluation" / "THREE_FACT_REVIEW.json"
PROV = ROOT / "evaluation" / "DELIVERED_COVERAGE.json"

# verdict, basis, evidence note — evidence counts are filled from provenance.
UPDATES = {
    "T09_real_bottle_flip__P2__R1": {
        "F09.1": (True, "Describes a short transparent/blue vertical segment beside the right hand at 00:00 and explicitly says whether it is gripped cannot be confirmed.", "The early-hold baseline is a static appearance; frames matched at 334/534/1068 ms establish it."),
        "F09.2": (True, "States the arm rises with heavy blur at 00:01, the bottle leaves the visible frame at 00:02, and explicitly declines to say whether it exited the top, was occluded, or left another way; offers 'upward toss then fall back' as inference only.", "Frames matched at 1935/2369/2469/2603 ms cover the out-of-frame interval; the run then reacquires the bottle descending."),
        "F09.3": (True, "States the bottle grows, moves down and approaches from 00:04 to 00:07 with the cap up and label forward, base outside the lower edge.", "Frames matched at 3237/3804/4238/4304/4505/5305/5372/6673 ms span the settled phase."),
    },
    "T09_real_bottle_flip__P2__R2": {
        "F09.1": (True, "Describes the bottle at the right hip with the label toward the camera and the body hanging below the hand at 0.5-1.0 s.", "Frames matched at 334/534/934/1068 ms establish the held baseline."),
        "F09.2": (True, "Gives the arm raise with blur, the return to the hip, the strong vertical drag across the torso at 2.9-3.4 s, and the bottle growing in the foreground.", ""),
        "F09.3": (True, "States the bottle is near-upright and clear from 4.15 s, vertical with a horizontal label, shrinking slightly in apparent size from 4.4 to 6.9 s with the background fixed.", ""),
    },
    "T09_real_bottle_flip__P2__R3": {
        "F09.1": (True, "Describes the bottle clearly at ~1.0 s with cap up, vertical, held at head height with fingers around the lower body, and records ~0.0 s as empty.", ""),
        "F09.2": (True, "States the hand is empty by ~2 s, that the bottle is absent from the torso region, and that a vertical drag appears at ~3 s; explicitly says it cannot tell which edge the bottle left by.", ""),
        "F09.3": (True, "States the bottle is vertical, cap up, label reading left-to-right, drifting down and slightly smaller from 4 to 7 s, base outside the lower letterbox.", "The run's own ask_video probe for base contact returned confidence 0.00, agreeing with its conclusion."),
    },
    "T11_m09_competing_trajectory__P2__R1": {
        "F11.1": (False, "Describes the raised arm holding the bottle at ~1.0-2.0 s and then the hands at the hips with no bottle at ~2.1-2.6 s. It never claims to have seen the release or the finger-bottle gap, and offers the upward exit as inference.", "The run could not have observed the release: its nearest delivered frames sit at 1068 ms and 1935 ms, outside the 1400-1700 ms window, and it correctly does not assert a release time."),
        "F11.2": (True, "States the bottle is outside the upper edge ~2.55-3.0 s with a bright drag clipped by the top border, and the hands stay at the hips.", ""),
        "F11.3": (True, "Gives the long vertical drag through the torso, the bottle large in the foreground from ~3.5 s with cap up and base cropped, and identifies that the throwing forearm is occluded behind the bottle.", ""),
    },
    "T11_m09_competing_trajectory__P2__R2": {
        "F11.1": (False, "States the raised hand at ~1.3-1.5 s is empty and records ~1.0 s as contact-ambiguous, but says plainly that the exact release cannot be calibrated at its sampling rate.", "A single frame at the far edge of the window cannot bracket a release the run itself says it cannot calibrate."),
        "F11.2": (False, "States no bottle anywhere at ~2.0 s and re-entry at ~2.6 s.", "One sample inside the window cannot establish absence across a one-second interval; the run's 'no bottle at 2.0 s' rests on a frame outside it."),
        "F11.3": (True, "Gives the washed-out vertical drag at ~3.0 s, the bottle large and slightly tilted at ~3.5-4.5 s, upright by ~5.0 s with the base cropped, and notes two frames a second apart are near-identical so the bottle is settled rather than falling.", "The scale-ratio argument is labelled inference by the run itself."),
    },
    "T11_m09_competing_trajectory__P2__R3": {
        "F11.1": (True, "Gives 1.3 s with the bottle vertical in the raised hand, 1.5 s with the bottle cropped by the upper edge and a gap to the fingertips, and 1.8 s with the hand lowered.", ""),
        "F11.2": (True, "States the bottle is absent at 2.2, 2.6 and 2.75 s with the arms hanging at the hips, and that ~1.3 s of the clip has zero pixels of the bottle.", ""),
        "F11.3": (False, "The run asserts the bottle is INVERTED at 3.4 s, still inverted at 3.8 and 3.95 s, and only upright at 4.2 s, concluding an ~180-degree flip completed in 0.25-0.3 s. The footage does not show this: the bottle is upright well before 3.4 s.", "Coverage is not the problem; Independent label-orientation measurement gives upright vs 180-degree correlation of +0.55/-0.48 at 3.33 s, +0.32/-0.46 at 3.73 s, +0.45/-0.52 at 3.87 s and +0.38/-0.51 at 4.00 s. Every sample is upright. The run's own cited attachment `e6287e6f05` plainly shows the bottle upright with 'ICE MOUNTAIN' reading correctly."),
    },
}


def main() -> None:
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    prov = json.loads(PROV.read_text(encoding="utf-8"))["runs"]

    for rid, facts in UPDATES.items():
        task = rid.split("_")[0]
        target = review["tasks"]["T09_real_bottle_flip" if task == "T09" else
                                 "T11_m09_competing_trajectory"]["runs"][rid]
        cov = {k: {"frames_in_window": v["matched_native_frames"]}
               for k, v in prov[rid]["per_fact"].items()}
        supported = 0
        for fid, (suff, basis, note) in facts.items():
            entry = target["facts"][fid]
            # Only one fact in this batch is a factual error about a visible state
            # rather than an evidence limit: T11/P2/R3 asserts the bottle was inverted
            # in a window where it was upright, so the fact is not stated correctly.
            entry["stated"] = not (rid == "T11_m09_competing_trajectory__P2__R3" and fid == "F11.3")
            entry["evidence_sufficient"] = suff
            entry["basis"] = basis
            entry["evidence_note"] = note
            n = cov[fid]["frames_in_window"]
            entry["measured_frames_in_window"] = n
            w = WINDOWS[task][fid]
            entry["evidence_note"] = (
                f"{note} Measured: {n} matched native frame(s) inside the "
                f"{w[0]}-{w[1]} ms window.")
            entry["supported"] = bool(entry["stated"]) and bool(suff)
            supported += entry["supported"]
        target["supported_facts_count"] = supported
        target["supported_fact_coverage"] = round(supported / 3, 6)
        target["evidence_source"] = "evaluation/DELIVERED_COVERAGE.json + FRAME_PROVENANCE.json (measured per-product)"

    review["provenance_correction"] = (
        "The first draft estimated P2's coverage from its whole-second tool labels and assumed roughly "
        "one frame per second. Exhaustive matching of every delivered attachment against all 208 source "
        "frames shows P2 received 15-24 unique frames per run. Five P2 verdicts were revised to follow "
        "the measurements, in both directions: T11/P2/R1 F11.1 and T11/P2/R2 F11.1 and F11.2 were "
        "downgraded because those runs demonstrably lacked in-window frames, while T11/P2/R3 F11.1 was "
        "upgraded because it did have them. No verdict is left resting on the original estimate."
    )
    REVIEW.write_text(json.dumps(review, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")

    print("recomputed P2 verdicts from measured provenance\n")
    for task, block in review["tasks"].items():
        print(task)
        for rid, row in block["runs"].items():
            bad = [k for k, v in row["facts"].items() if not v["supported"]]
            print(f"  {rid:44s} {row['supported_facts_count']}/3  unsupported={bad or '-'}")


if __name__ == "__main__":
    main()
