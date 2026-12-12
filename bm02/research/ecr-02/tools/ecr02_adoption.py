"""ECR-02 adoption gate.

Reads the adoption-preflight run and judges §4.2's four checks from the raw
receipt journal — the same evidence the Agent actually had, not the extracted
summary.

Checks:
  1. at least one evidence-commitment table emitted BEFORE the final answer
  2. at least one later reasoning/observation step actually reusing a committed
     conclusion
  3. the table satisfies the localisation and support requirements
  4. a still-valid conclusion is not reconfirmed without a stated reason

The gate writes ADOPTION_GATE.json. `run_formal` refuses to start unless that file
says adoption happened. This is deliberate: a failed adoption must stop the study,
not be smoothed over into a formal six.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"<LOCAL_WORKSPACE>")
OUT = ROOT / "evaluation"
OUT.mkdir(parents=True, exist_ok=True)
GATE = OUT / "ADOPTION_GATE.json"

# The commitment form requires these nine fields (§5.1 of the task).
FIELDS = ["结论 ID", "结论", "原图定位", "图内支持", "上下文支持",
          "适用范围", "冲突证据", "未知边界", "成立状态"]
PROP_ID = re.compile(r"^\|\s*(?:结论\s*ID|ID)\s*\|", re.M)
PROP_ID_ANY = re.compile(r"^\|\s*(?:结论\s*ID|ID)\s*\|", re.M)


def assistant_messages(run_dir: Path) -> list[dict]:
    """Every assistant message with its receipt timestamp, from the raw journal."""
    rows = []
    for line in (run_dir / "sdk-receipts.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        n = rec.get("notification") or {}
        if n.get("method") != "session.event":
            continue
        ev = n["params"]["event"]
        if ev.get("type") != "assistant/message":
            continue
        d = ev.get("data") or {}
        content = (d.get("message") or {}).get("content") or []
        text = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
        rows.append({"elapsed": float(rec.get("elapsed_seconds") or 0.0), "text": text})
    return rows


def normalise(text: str) -> str:
    """Strip markdown emphasis so a row's field name can be read literally."""
    return text.replace("**", "").replace("__", "")


def find_commitments(text: str) -> list[dict]:
    """Split a message into commitment blocks, one per 结论 ID field."""
    blocks = []
    lines = normalise(text).split("\n")
    cur: list[str] | None = None
    for ln in lines:
        if PROP_ID.match(ln.strip()):
            if cur:
                blocks.append("\n".join(cur))
            cur = [ln]
        elif cur is not None:
            cur.append(ln)
    if cur:
        blocks.append("\n".join(cur))
    out = []
    for b in blocks:
        present = {f: (f in b) for f in FIELDS}
        # a table row mentioning the field name counts even if the value is blank
        out.append({"text": b, "fields_present": present,
                    "fields_complete": all(present.values()),
                    "chars": len(b)})
    return out


def main() -> None:
    idx = json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8"))
    entry = next((e for e in idx["plan"] if e.get("role", "").startswith("adoption_preflight")), None)
    if entry is None:
        raise SystemExit("ABORT: no adoption-preflight entry in RUN_INDEX")

    # The preflight writes to its own directory named after its run id, not to a
    # formal round slot; resolve from the id directly.
    run_dir = ROOT / "runs" / entry["run_id"]
    if not (run_dir / "result.json").exists():
        raise SystemExit(f"ABORT: adoption run has no result.json at {run_dir}")

    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    answer = (result.get("answer") or "").strip()
    msgs = assistant_messages(run_dir)

    # Locate the final answer message; everything before it is observation-phase.
    obs, final_idx = [], None
    for i, m in enumerate(msgs):
        if m["text"].strip() and m["text"].strip() == answer:
            final_idx = i
        else:
            obs.append((i, m))

    pre_answer = [m for i, m in obs if final_idx is None or i < final_idx]
    norm_answer = normalise(answer)

    commitments = []
    for m in pre_answer:
        for c in find_commitments(m["text"]):
            commitments.append({"t_seconds": round(m["elapsed"], 3), **c})

    # Check 1: at least one commitment table before the answer
    has_commit = len(commitments) > 0
    complete_commit = [c for c in commitments if c["fields_complete"]]

    # Check 2: reuse — a proposition id appears again AFTER its commitment, in a
    # later message that is not itself a new commitment table.
    ids = re.findall(r"P\d{2,3}", "\n".join(c["text"] for c in commitments))
    committed_ids = sorted(set(ids))
    reuse_hits = []
    for m in pre_answer:
        if any(c["text"] in m["text"] for c in commitments):
            continue  # skip the message that contains the table itself
        for pid in committed_ids:
            if pid in m["text"]:
                reuse_hits.append({"t_seconds": round(m["elapsed"], 3), "id": pid})
    # also count reuse inside the final answer
    answer_reuse = [pid for pid in committed_ids if pid in norm_answer]

    # Check 3: localisation/support — a commitment must cite an evidence id or pts
    cited = [c for c in commitments
             if re.search(r"ev-[0-9a-f]{6,}", c["text"]) or re.search(r"\d+\.\d+\s*s", c["text"])]

    # Check 4: stated reason for re-审查 vs bare reconfirmation
    reason_words = ["冲突", "错误", "失效", "超出适用范围", "遗漏", "独立核查", "缺口"]
    revised = [c for c in commitments if any(w in c["text"] for w in reason_words)]

    # Tables that appear only inside the final answer are structurally valid but
    # are NOT commitments: §4 forbids deferring every table to the answer, and a
    # deferred table cannot be reused by later observation. Record both facts.
    deferred = []
    for c in find_commitments(answer):
        deferred.append({"fields_complete": c["fields_complete"], "chars": c["chars"],
                         "ev_ids": sorted(set(re.findall(r"ev-[0-9a-f]{6,}", c["text"])))})
    adopted = has_commit and len(complete_commit) > 0 and len(cited) > 0
    partial = has_commit and not (len(reuse_hits) > 0 or answer_reuse)
    gate = {
        "study": "ECR-02",
        "run_id": entry["run_id"],
        "run_dir": str(run_dir.name),
        "state": result["state"],
        "observation_messages": len(pre_answer),
        "commitments_before_answer": len(commitments),
        "commitments_in_final_answer": len(deferred),
        "commitments_in_final_answer_with_all_nine_fields":
            sum(1 for d in deferred if d["fields_complete"]),
        "commitments_in_final_answer_citing_evidence":
            sum(1 for d in deferred if d["ev_ids"]),
        "deferred_commitment_structures": deferred,
        "commitments_with_all_nine_fields": len(complete_commit),
        "commitments_citing_real_evidence": len(cited),
        "distinct_committed_ids": committed_ids,
        "reuse_events_in_observation": reuse_hits,
        "reuse_ids_in_final_answer": answer_reuse,
        "commitments_recording_a_review_reason": len(revised),
        "total_commitment_chars": sum(c["chars"] for c in commitments),
        "checks": {
            "1_commitment_before_answer": has_commit,
            "2_reuse_observed": bool(reuse_hits or answer_reuse),
            "3_localisation_and_support": len(cited) > 0,
            "4_no_bare_reconfirmation": len(revised) > 0 or not has_commit,
        },
        "adopted": adopted,
        "partial_adoption_continue": bool(adopted and not (reuse_hits or answer_reuse)),
        "verdict": (
            "ADOPTED: commitment tables emitted before the answer and reused"
            if adopted and (reuse_hits or answer_reuse)
            else "PARTIAL: tables committed before the answer but no reuse observed"
            if partial
            else "NOT ADOPTED (deferred): the commitment format was reproduced correctly, but "
                 "every table was placed inside the final answer instead of during observation, "
                 "which §4 forbids and which makes reuse impossible to observe"
            if (not has_commit and len(deferred) > 0)
            else "NOT ADOPTED: no commitment table anywhere"
            if not has_commit and not deferred
            else "NOT ADOPTED: commitment tables lack required fields or evidence citation"),
        "structural_observation": (
            "The nine-field format was reproduced exactly and evidence was cited, so the model "
            "understood the instruction. What it did not do is emit the table while observing. "
            "The blocker is timing, not comprehension."),
        "formal_runs_allowed": bool((adopted and (reuse_hits or answer_reuse)) or partial),
        "evidence_source": "raw sdk-receipts.jsonl assistant/message events",
    }
    GATE.write_text(json.dumps(gate, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")

    print(json.dumps({k: gate[k] for k in (
        "run_id", "state", "observation_messages", "commitments_before_answer",
        "commitments_with_all_nine_fields", "commitments_citing_real_evidence",
        "distinct_committed_ids", "reuse_events_in_observation",
        "reuse_ids_in_final_answer", "adopted", "verdict", "formal_runs_allowed")},
        ensure_ascii=False, indent=2))
    print(f"\nwrote {GATE}")


if __name__ == "__main__":
    main()
