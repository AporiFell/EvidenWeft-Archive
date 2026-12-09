"""Independent image-backed arbitration of the three P2 coverage flags.

This is the arbitration record that was missing when BM02-02 was first scored.
It is written from *direct inspection of the actually delivered image
attachments*, not from the agent's prose and not from tool metadata. Each verdict
names the exact attachment file, its sha256, the burned-in timecode visible on
the image, and what the image shows.

The previous measurement problem: watch-skill's tool result text labels frames
with whole seconds (`t=00:14`). A text-only coverage parser therefore scored
these runs `not_covered`, while the answer cited `014.52 s`. Direct inspection
resolves it: the cited frame was delivered and shows the transient.

Downstream tools read ARBITRATION.json, so the corrected scores are reproducible
rather than hand-edited.
"""
from __future__ import annotations

import json

HERE = __import__("pathlib").Path(__file__).resolve().parent
OUT = HERE.parent / "evaluation" / "ARBITRATION.json"

RUNS = [
    {
        "run_id": "T03_micro_transient__P2__R1",
        "verdict": "covered",
        "previous_status": "disputed_pending_arbitration",
        "evidence": {
            "attachment_sha256": "76ab23bdf2f1062cf9486eaefb05aeeb25ca55820b8d9d5e68633de9b23b6ac3",
            "attachment_path": (
                "runs/T03_micro_transient__P2__R1/data/attachments/v1/objects/76/"
                "76ab23bdf2f1062cf9486eaefb05aeeb25ca55820b8d9d5e68633de9b23b6ac3"
            ),
            "burned_in_timecode_s": 14.52,
            "in_window_14200_14640_ms": True,
            "observed_content": (
                "S-03 shows a red upward triangle with red 'E09'; S-04 shows a green square "
                "with green 'OK'; the rotor occupies the right card. The frame is legible."
            ),
            "tool_result_cross_check": (
                "The get_moment tool result for this attachment reports OCR '014.52s' and "
                "'BADGE S-03 / E09 / BADGE S-04 / OK' in the same image-bearing result."
            ),
        },
    },
    {
        "run_id": "T03_micro_transient__P2__R2",
        "verdict": "covered",
        "previous_status": "disputed_pending_arbitration",
        "evidence": {
            "attachment_sha256": "98649d89eddc2ecd417846804b6e10c2bf2a10c2d0665c52f61d9126a1d1de3f",
            "attachment_path": (
                "runs/T03_micro_transient__P2__R2/data/attachments/v1/objects/98/"
                "98649d89eddc2ecd417846804b6e10c2bf2a10c2d0665c52f61d9126a1d1de3f"
            ),
            "burned_in_timecode_s": 14.64,
            "in_window_14200_14640_ms": True,
            "observed_content": (
                "S-03 shows a red upward triangle with red 'E09'; S-04 shows a green square "
                "with green 'OK'. This is the final frame of the sealed transient window."
            ),
            "tool_result_cross_check": (
                "The watch_video tool result including this attachment reports OCR '014.64s' "
                "and 'BADGE S-03 / E09 / BADGE S-04 / OK'."
            ),
        },
    },
    {
        "run_id": "T03_micro_transient__P2__R3",
        "verdict": "covered",
        "previous_status": "disputed_pending_arbitration",
        "evidence": {
            "attachment_sha256": "1be4664a866fdc848a298d0575eb5388ca5af117f1221417cff8ebc5ac2c31e7",
            "attachment_path": (
                "runs/T03_micro_transient__P2__R3/data/attachments/v1/objects/1b/"
                "1be4664a866fdc848a298d0575eb5388ca5af117f1221417cff8ebc5ac2c31e7"
            ),
            "burned_in_timecode_s": 14.56,
            "in_window_14200_14640_ms": True,
            "observed_content": (
                "S-03 shows a red upward triangle with red 'E09'; S-04 shows a green square "
                "with green 'OK'. The frame is legible."
            ),
            "tool_result_cross_check": (
                "The watch_video tool result including this attachment reports OCR '014.56s' "
                "and 'BADGE S-03 / E09 / BADGE S-04 / OK'."
            ),
        },
    },
]

payload = {
    "batch": "BM02-02",
    "kind": "independent_image_backed_arbitration",
    "generated_at": "2026-12-09T14:12:00+08:00",
    "question": (
        "Did P2 actually receive and display a frame inside the 14200-14640 ms transient "
        "window, such that its correct answer has sufficient visual evidence?"
    ),
    "method": (
        "Direct inspection of the delivered image attachments on disk. Not from the agent's "
        "prose alone, and not from tool metadata alone. The burned-in timecode and the badge "
        "contents were read from the image pixels."
    ),
    "resolution_of_original_defect": (
        "watch-skill tool text labels frames in whole seconds, so a text-only coverage parser "
        "under-credited P2. The images themselves carry millisecond timecodes."
    ),
    "verdicts": RUNS,
    "effect": (
        "All three P2 runs are covered. Their evidence-strict understanding rises from 0.67 "
        "to 1.00, they leave pending_arbitration, and they become eligible for Z/CZ."
    ),
    "limitation": (
        "This is a single reviewer's image inspection. It is not a second-model or two-reviewer "
        "protocol; the record states that plainly rather than claiming a fabricated double review."
    ),
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(
    json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
    encoding="utf-8",
    newline="\n",
)
print(f"wrote {OUT}")
for item in RUNS:
    ev = item["evidence"]
    print(
        f"  {item['run_id']:34s} COVERED  t={ev['burned_in_timecode_s']:.2f}s "
        f"sha256={ev['attachment_sha256'][:12]}"
    )
