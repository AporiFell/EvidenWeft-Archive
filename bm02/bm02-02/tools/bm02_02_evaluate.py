"""Evaluate the 9 BM02-02 runs.

Reads the raw `result.json` files and produces:
  * `evaluation/SCORES.json`   — initial deterministic score per run
  * `evaluation/BEHAVIOUR.json`— evidence / autonomy / reliability metrics
  * `evaluation/TIMING.json`   — interval-union wall-clock decomposition

Reuses the BM02-01 corrected tooling (`bm02_timing`, `bm02_overclaim_v2`) after
rebinding the batch root, so BM02-02 is scored with exactly the statistics the
BM02-01 audit established.

Coverage of the transient window needs THREE measures, because the products
report frame times in different places:

  `by_tool_metadata`   — timestamps parsed from tool-result text. Conservative.
                          Under-credits any product that does not emit a
                          per-frame timecode in its tool output.
  `by_answer_citation` — the answer cites a time inside the window and that
                          product delivered at least one image. Weaker: it trusts
                          the agent's own reading of the burned-in timecode.
  `status`             — `covered` only when the strict measure agrees; when the
                          strict measure says no but the answer cites an in-window
                          time with images available, the status is
                          `disputed_pending_arbitration`, never silently False.

This distinction exists because P2 (watch-skill) labels frames with whole seconds
(`t=00:14`) while the frame images themselves carry a burned-in `014.52`
timecode. A strict text-only parser therefore cannot see that P2 actually looked
at 14.52 s, even though its answer reports it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bm02_02_refuted_v3 as refuted_mod  # noqa: E402
import bm02_02_runner as R  # noqa: E402  (rebinds batch paths)
import bm02_02_score as scorer  # noqa: E402
import bm02_coverage as coverage  # noqa: E402
import bm02_overclaim_v2 as overclaim  # noqa: E402
import bm02_runner as runner  # noqa: E402
import bm02_timing as timing  # noqa: E402

GRID = re.compile(r"(\d+)\s*frames on\s*(\d+)\s*image")
TRANSIENT_START_MS = 14200
TRANSIENT_END_MS = 14640


def image_composition(result: dict) -> dict:
    composite = native = embedded = 0
    for tr in result.get("tool_results") or []:
        if not tr.get("images"):
            continue
        m = GRID.search(tr.get("text") or "")
        if m:
            composite += tr["images"]
            embedded += int(m.group(1))
        else:
            native += tr["images"]
    total = result["image_attachment_count"]
    return {
        "image_attachments": total,
        "unique_attachments": result["unique_image_attachments"],
        "duplicate_attachments": result["duplicate_image_attachments"],
        "native_frame_attachments": native,
        "composite_sheet_attachments": composite,
        "embedded_frames_in_composites": embedded,
        "composite_share": round(composite / total, 4) if total else 0.0,
    }


def transient_coverage(result: dict, answer: str, verdict: dict | None = None) -> dict:
    stamps_ms, prov = coverage.delivered_timestamps(result)
    total_ms = coverage.duration_ms(result)
    strict = coverage.coverage(stamps_ms, TRANSIENT_START_MS, TRANSIENT_END_MS, total_ms)

    # Did the answer itself cite a time inside the window?
    cited_in_window = any(
        TRANSIENT_START_MS - 300 <= v * 1000 <= TRANSIENT_END_MS + 300
        for v in scorer.times_seconds(answer)
    )
    has_images = result["image_attachment_count"] > 0

    if strict["covered"]:
        status = "covered"
    elif verdict and verdict.get("verdict") == "covered":
        status = "covered_by_arbitration"
    elif cited_in_window and has_images:
        status = "disputed_pending_arbitration"
    else:
        status = "not_covered"

    return {
        "by_tool_metadata": strict,
        "answer_cites_in_window": cited_in_window,
        "images_available": has_images,
        "distinct_delivered_timestamps": len(stamps_ms),
        "status": status,
        "timestamp_provenance": prov,
        "arbitration": (
            {
                "sha256": verdict["evidence"]["attachment_sha256"],
                "burned_in_timecode_s": verdict["evidence"]["burned_in_timecode_s"],
                "observed_content": verdict["evidence"]["observed_content"],
            }
            if verdict
            else None
        ),
        "note": (
            "P2 labels frames with whole seconds while the images carry a burned-in "
            "timecode, so a strict text-only parser under-credits it. Direct inspection "
            "of the delivered attachment resolves the coverage question."
        ),
    }


def main() -> None:
    arbitration_path = runner.BM02_ROOT / "evaluation" / "ARBITRATION.json"
    arbitration = {
        v["run_id"]: v
        for v in json.loads(arbitration_path.read_text(encoding="utf-8"))["verdicts"]
    } if arbitration_path.exists() else {}

    index = runner.load_index()
    runs = []
    for entry in index["plan"]:
        if entry["status"] != "completed":
            continue
        run_id = entry["run_id"]
        result = json.loads((runner.RUNS_ROOT / run_id / "result.json").read_text(encoding="utf-8"))
        runs.append((run_id, result))
    assert len(runs) == 9, f"expected 9 completed runs, found {len(runs)}"

    scores, behaviour, timings = [], [], []
    for run_id, result in runs:
        answer = result.get("answer") or ""
        score = scorer.score(answer)
        refuted = refuted_mod.refuted_claims_v3(answer)
        over = overclaim.count_overclaims(answer)
        cov = transient_coverage(result, answer, arbitration.get(run_id))

        # Understanding: statement correctness, plus two evidence-aware variants.
        statement_coverage = score["supported_fact_coverage"]
        supported = score["supported_facts_count"]
        total = score["total_scored_facts"]

        # F03.2 is the only fact whose evidence coverage is genuinely in question;
        # F03.3 and F03.4 are full-clip statements satisfied by any delivered frame.
        f032_stated = bool(score["facts"]["F03.2_s03_transient"]["passed"])
        if cov["status"] in ("covered", "covered_by_arbitration"):
            f032_supported = f032_stated
        else:
            f032_supported = False
        understanding_strict = round(
            (supported - (1 if f032_stated else 0) + (1 if f032_supported else 0)) / total, 6
        )
        if cov["status"] == "disputed_pending_arbitration" and f032_stated:
            understanding_lenient = statement_coverage
        else:
            understanding_lenient = understanding_strict

        scores.append(
            {
                "run_id": run_id,
                "task_id": result["task_id"],
                "condition": result["condition"],
                "round": result["round"],
                "state": result["state"],
                "route_verified": result["route_verified"],
                "understanding_statement_only": statement_coverage,
                "understanding_evidence_strict": understanding_strict,
                "understanding_evidence_disputed_as_covered": understanding_lenient,
                "understanding_primary": (
                    understanding_strict
                    if cov["status"] != "disputed_pending_arbitration"
                    else None
                ),
                "understanding_status": (
                    "pending_arbitration"
                    if cov["status"] == "disputed_pending_arbitration"
                    else (
                        "resolved_by_arbitration"
                        if cov["status"] == "covered_by_arbitration"
                        else "initial_rule_match"
                    )
                ),
                "facts": score["facts"],
                "scoreable_facts_mapping": score["scoreable_facts_mapping"],
                "refuted_claims": refuted,
                "refuted_claims_count": len(refuted),
                "refuted_rule_version": "v3",
                "refuted_rule_history": refuted_mod.REVISION_HISTORY,
                "overclaimed_assertions_count_rule": over["overclaimed_assertions_count"],
                "overclaims_rule": over["overclaims"],
                "overclaim_rule_version": over["rule_version"],
                "overclaim_arbitration_status": over["arbitration_status"],
                "transient_coverage": cov,
                "wall_seconds": result["wall_seconds"],
                "peak_proxy_cny": result["peak_proxy_cny"],
                "usage": result["usage"],
                "tool_calls": result["tool_calls"],
                "image_attachment_count": result["image_attachment_count"],
                "unique_image_attachments": result["unique_image_attachments"],
            }
        )

        timings.append(
            {
                "run_id": run_id,
                "condition": result["condition"],
                "round": result["round"],
                **timing.measure_run_dir(runner.RUNS_ROOT / run_id),
            }
        )

        tool_results = result.get("tool_results") or []
        seen: set[str] = set()
        recheck_with_new = 0
        recheck_total = 0
        for tr in tool_results:
            name = tr.get("tool") or ""
            if any(
                token in name
                for token in (
                    "delivery_request", "source_resample", "evidence_crop",
                    "change_recheck", "amr_", "evidence_detail", "video_zoom",
                    "get_moment", "ask_video",
                )
            ):
                recheck_total += 1
                new = sum(
                    1
                    for a in (tr.get("image_attachments") or [])
                    if a.get("attachmentId") and a["attachmentId"] not in seen
                )
                if new:
                    recheck_with_new += 1
            for a in tr.get("image_attachments") or []:
                if a.get("attachmentId"):
                    seen.add(a["attachmentId"])
        behaviour.append(
            {
                "run_id": run_id,
                "condition": result["condition"],
                "round": result["round"],
                "images": image_composition(result),
                "autonomy": {
                    "tool_calls_total": len(result.get("calls") or []),
                    "recheck_attempts": recheck_total,
                    "recheck_yield_with_new_images": recheck_with_new,
                    "recheck_yield_ratio": round(recheck_with_new / recheck_total, 4)
                    if recheck_total
                    else 0.0,
                },
                "reliability": {
                    "natural_completion": result["state"] == "completed",
                    "tool_errors": sum(1 for tr in tool_results if tr.get("is_error")),
                    "journal_torn_bytes": result.get("journal_torn_bytes"),
                    "route_verified": result["route_verified"],
                    "in_flight_llm_on_close": result.get("in_flight_llm_on_close"),
                },
                "resources": result.get("resources"),
                "answer_bytes": len(answer.encode("utf-8")),
            }
        )

    runner.write_atomic(
        runner.BM02_ROOT / "evaluation" / "SCORES.json",
        {"generated_at": runner.now_iso(), "runs": len(scores), "scores": scores},
    )
    runner.write_atomic(
        runner.BM02_ROOT / "evaluation" / "BEHAVIOUR.json",
        {"generated_at": runner.now_iso(), "runs": len(behaviour), "records": behaviour},
    )
    runner.write_atomic(
        runner.BM02_ROOT / "evaluation" / "TIMING.json",
        {"generated_at": runner.now_iso(), "runs": len(timings), "timings": timings},
    )

    print(f"scored {len(scores)} runs")
    for s in scores:
        print(
            f"  {s['run_id']:34s} stmt={s['understanding_statement_only']:.2f} "
            f"strict={s['understanding_evidence_strict']:.2f} "
            f"cov={s['transient_coverage']['status']:32s} "
            f"refuted={s['refuted_claims_count']} "
            f"wall={s['wall_seconds']:.0f}s cny={s['peak_proxy_cny']:.4f}"
        )


if __name__ == "__main__":
    main()
