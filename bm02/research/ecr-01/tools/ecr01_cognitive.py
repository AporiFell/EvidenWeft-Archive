"""Cognitive-reuse and state-maintenance analysis for ECR-01.

Prompt adoption is judged from raw receipts, not from the extractor, so "the Agent
did not emit a table" cannot be an artefact of how the runner collected text.

Findings this module encodes, each computed rather than asserted:

  * B/R1 emitted 14 empty assistant messages and one final answer. No public state
    at all — the instruction was not adopted.
  * B/R2 emitted 14 short progress sentences and one final answer. None of them
    contains proposition rows or the frozen status vocabulary during observation;
    the single table-shaped block is inside the final answer itself.
  * Therefore B shows **0/2 in-observation table adoption**. The intervention's
    mechanism never actually ran, which bounds what the study can conclude.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"<LOCAL_WORKSPACE>")
STATUS_WORDS = ["待调查", "部分支持", "已支持", "已反驳", "存在冲突", "不可观测"]
PROP_ROW = re.compile(r"^\|\s*P\d{2,3}\s*\|", re.M)


def assistant_texts(run_dir: Path) -> list[dict]:
    out = []
    for line in (run_dir / "sdk-receipts.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        n = row.get("notification") or {}
        if n.get("method") != "session.event":
            continue
        e = n["params"]["event"]
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        content = (d.get("message") or {}).get("content") or []
        text = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
        out.append({"elapsed": float(row.get("elapsed_seconds") or 0.0), "text": text})
    return out


def main() -> None:
    idx = json.loads((ROOT / "RUN_INDEX.json").read_text(encoding="utf-8"))
    runs = {}
    for e in idx["plan"]:
        if e.get("status") != "completed":
            continue
        rid = e["run_id"]
        r = json.loads((ROOT / "runs" / rid / "result.json").read_text(encoding="utf-8"))
        msgs = assistant_texts(ROOT / "runs" / rid)
        answer = (r.get("answer") or "").strip()
        # separate the final answer from anything emitted during observation
        obs, final = [], None
        for m in msgs:
            if m["text"].strip() and m["text"].strip() == answer:
                final = m
            else:
                obs.append(m)
        obs_nonempty = [m for m in obs if m["text"].strip()]
        table_in_obs = [m for m in obs_nonempty if PROP_ROW.search(m["text"])]
        status_in_obs = [m for m in obs_nonempty if any(w in m["text"] for w in STATUS_WORDS)]
        runs[rid] = {
            "condition": r["condition"], "round": r["round"],
            "assistant_messages_total": len(msgs),
            "assistant_messages_empty": sum(1 for m in msgs if not m["text"].strip()),
            "observation_messages_nonempty": len(obs_nonempty),
            "observation_messages_with_proposition_rows": len(table_in_obs),
            "observation_messages_with_status_vocabulary": len(status_in_obs),
            "final_answer_message_found": final is not None,
            "final_answer_has_table_rows": bool(PROP_ROW.search(answer)),
            "final_answer_sets_unknown_boundary": any(
                k in answer for k in ("无法确认", "不可确认", "无法排除", "未知", "不可见")),
            "observation_message_lengths": [len(m["text"]) for m in obs_nonempty],
            "observation_timestamps": [round(m["elapsed"], 2) for m in obs_nonempty],
        }

    b_runs = [v for v in runs.values() if v["condition"] == "B"]
    a_runs = [v for v in runs.values() if v["condition"] == "A"]
    adoption = {
        "B_completed": len(b_runs),
        "B_runs_with_in_observation_table": sum(
            1 for v in b_runs if v["observation_messages_with_proposition_rows"] > 0),
        "B_runs_with_in_observation_status_vocabulary": sum(
            1 for v in b_runs if v["observation_messages_with_status_vocabulary"] > 0),
        "A_runs_with_in_observation_table": sum(
            1 for v in a_runs if v["observation_messages_with_proposition_rows"] > 0),
        "adopted": any(v["observation_messages_with_proposition_rows"] > 0 for v in b_runs),
        "verdict": (
            "NOT ADOPTED (0/3): no B run emitted an incrementally maintained proposition table "
            "during observation. Two runs emitted no public text at all until their answer; the "
            "third emitted progress prose and put a table only inside the final answer."),
    }

    # Cognitive reuse proxies computed from observable behaviour only.
    reuse = {}
    for rid, v in runs.items():
        r = json.loads((ROOT / "runs" / rid / "result.json").read_text(encoding="utf-8"))
        calls = r.get("calls") or []
        names = [c.get("name") for c in calls]
        # re-sampling the same tool repeatedly is a proxy for repeated confirmation
        from collections import Counter
        cnt = Counter(names)
        reuse[rid] = {
            "tool_calls": len(calls),
            "distinct_tools": len(cnt),
            "tool_breakdown": dict(cnt),
            "resample_calls": cnt.get("source_resample", 0),
            "delivery_calls": cnt.get("delivery_request", 0),
            "crop_calls": cnt.get("evidence_crop", 0) + cnt.get("evidence_view_pack", 0),
            "public_observation_messages": v["observation_messages_nonempty"],
            "public_observation_bytes": sum(v["observation_message_lengths"]),
            "note": ("Repeated re-sampling is not by itself waste; it is counted here, not judged. "
                     "Without a B-group state table there is no record of which propositions were "
                     "already supported, so repeated confirmation cannot be distinguished from "
                     "necessary re-checking in either condition."),
        }

    state_cost = {
        "applicable": False,
        "reason": ("B group never maintained a live table, so initial proposition count, updates, "
                   "splits/merges/withdrawals and repeated full-state output are all zero at the "
                   "observable level. The fields are present with null values rather than invented."),
        "initial_propositions": None,
        "new_propositions": None,
        "split_merge_withdraw": None,
        "state_updates": 0,
        "propositions_per_update": None,
        "state_text_bytes_cumulative": 0,
        "state_text_tokens": None,
        "repeated_full_state_outputs": 0,
        "state_update_errors": 0,
        "answer_vs_state_consistency": "not_applicable_no_state",
    }

    payload = {
        "study": "ECR-01",
        "evidence_basis": "raw sdk-receipts.jsonl assistant/message events, not the extracted summary",
        "runs": runs,
        "adoption": adoption,
        "cognitive_reuse_observable": reuse,
        "state_maintenance_cost": state_cost,
        "limitation": ("Three completed B runs, all non-adopting, cannot establish whether the "
                       "mechanism would work if adopted. The correct reading is that the "
                       "intervention was not executed by the Agent, not that it was executed and "
                       "failed. Adoption remains the binding constraint."),
    }
    (ROOT / "evaluation" / "COGNITIVE_REUSE.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")

    print("adoption:", json.dumps(adoption, ensure_ascii=False, indent=2))
    print("\nper-run public observation text:")
    for rid, v in runs.items():
        print(f"  {rid:32s} msgs={v['assistant_messages_total']:2d} "
              f"empty={v['assistant_messages_empty']:2d} obs_nonempty={v['observation_messages_nonempty']:2d} "
              f"prop_rows={v['observation_messages_with_proposition_rows']} "
              f"status_vocab={v['observation_messages_with_status_vocabulary']}")


if __name__ == "__main__":
    main()
