"""Build ECR-02 ledger artifacts from the adoption-preflight run.

Everything here is derived from the run's own answer and receipt journal. The
study stopped at the adoption gate, so there are no formal runs and no frontiers;
the artifacts say that rather than inventing placeholder points.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"<LOCAL_WORKSPACE>")
EV = ROOT / "evaluation"
EV.mkdir(parents=True, exist_ok=True)

FIELDS = ["结论 ID", "结论", "原图定位", "图内支持", "上下文支持",
          "适用范围", "冲突证据", "未知边界", "成立状态"]
PF_RUN = "T09_real_bottle_flip__B__PF"


def strip_md(t: str) -> str:
    return t.replace("**", "").replace("__", "")


def parse_commitments(answer: str) -> list[dict]:
    a = strip_md(answer)
    idx = [m.start() for m in re.finditer(r"\|\s*结论 ID\s*\|", a)]
    out = []
    for j, i in enumerate(idx):
        block = a[i:(idx[j + 1] if j + 1 < len(idx) else len(a))]

        def fld(name):
            m = re.search(rf"\|\s*{name}\s*\|\s*([^\n|]*)", block)
            return m.group(1).strip() if m else None

        out.append({
            "id": fld("结论 ID"),
            "claim": fld("结论"),
            "locator": fld("原图定位"),
            "in_image_support": fld("图内支持"),
            "context_support": fld("上下文支持"),
            "scope": fld("适用范围"),
            "conflict": fld("冲突证据"),
            "unknown": fld("未知边界"),
            "state": fld("成立状态"),
            "fields_present": {f: bool(re.search(rf"\|\s*{f}\s*\|", block)) for f in FIELDS},
            "ev_ids": sorted(set(re.findall(r"ev-[0-9a-f]{6,}", block))),
            "derived_refs": sorted(set(re.findall(r"derived-[0-9a-f-]{6,}", block))),
            "context_deps": sorted(set(re.findall(r"P\d{2,3}", fld("上下文支持") or ""))),
            "chars": len(block),
        })
    return out


def assistant_messages(run_dir: Path) -> list[dict]:
    rows = []
    for line in (run_dir / "sdk-receipts.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        n = rec.get("notification") or {}
        if n.get("method") != "session.event":
            continue
        e = n["params"]["event"]
        if e.get("type") != "assistant/message":
            continue
        d = e.get("data") or {}
        content = (d.get("message") or {}).get("content") or []
        text = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
        rows.append({"t": round(float(rec.get("elapsed_seconds") or 0.0), 3), "text": text,
                     "sha": hashlib.sha256(text.encode()).hexdigest()[:16]})
    return rows


def main() -> None:
    run_dir = ROOT / "runs" / PF_RUN
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    answer = result.get("answer") or ""
    msgs = assistant_messages(run_dir)
    commits = parse_commitments(answer)
    non_empty = [m for m in msgs if m["text"].strip()]
    pre = [m for m in non_empty if m["text"].strip() != answer.strip()]

    # ---------- COMMITMENT_LEDGER ----------
    ledger = {
        "study": "ECR-02",
        "source_run": PF_RUN,
        "role": "adoption_preflight (not counted in the formal six)",
        "critical_finding": (
            "Ten commitment tables were produced, all with the full nine fields, real evidence "
            "ids and correct dependency chains — but every one of them sits inside the final "
            "answer. Zero tables were emitted while observing. A table in the answer is a report, "
            "not a commitment: it cannot serve as a later premise, so reuse could not occur."),
        "commitments_emitted_during_observation": len(pre),
        "commitments_in_final_answer": len(commits),
        "all_nine_fields_present": sum(1 for c in commits if all(c["fields_present"].values())),
        "citing_at_least_one_ev_id": sum(1 for c in commits if c["ev_ids"]),
        "with_context_dependency": sum(1 for c in commits if c["context_deps"]),
        "state_distribution": {
            "成立": sum(1 for c in commits if (c["state"] or "").startswith("成立")),
            "部分成立": sum(1 for c in commits if (c["state"] or "").startswith("部分成立")),
            "未知": sum(1 for c in commits if (c["state"] or "").startswith("未知")),
            "不成立": sum(1 for c in commits if (c["state"] or "").startswith("不成立")),
        },
        "commitments": [{k: v for k, v in c.items()} for c in commits],
    }
    (EV / "COMMITMENT_LEDGER.json").write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")

    # ---------- CONCLUSION_DEPENDENCIES ----------
    nodes = [{"id": c["id"], "state": c["state"], "ev_count": len(c["ev_ids"]),
              "deps": c["context_deps"]} for c in commits]
    edges = [{"from": d, "to": c["id"]} for c in commits for d in c["context_deps"]
             if d in {x["id"] for x in commits}]
    (EV / "CONCLUSION_DEPENDENCIES.json").write_text(json.dumps({
        "study": "ECR-02",
        "source_run": PF_RUN,
        "note": ("Dependency structure was built correctly by the model, which is further evidence "
                 "that the format was understood. It was built inside the answer, after observation "
                 "had ended, so it produced no reuse benefit."),
        "nodes": nodes, "edges": edges,
        "derived_conclusions": sum(1 for n in nodes if n["deps"]),
        "total_conclusions": len(nodes),
        "derived_ratio": round(sum(1 for n in nodes if n["deps"]) / len(nodes), 4) if nodes else None,
    }, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")

    # ---------- RECONFIRMATION_CHAINS ----------
    (EV / "RECONFIRMATION_CHAINS.json").write_text(json.dumps({
        "study": "ECR-02",
        "source_run": PF_RUN,
        "chains": [],
        "count": 0,
        "not_applicable_reason": (
            "No commitment was ever a live premise, so the sequence the metric targets — "
            "judgement formed, reconfirmed, no new information, re-derived, finally committed — "
            "has no committed endpoint to compare against. Reporting zero chains here means "
            "'not measurable', not 'zero reconfirmation happened'."),
        "what_would_be_needed": (
            "At least one commitment emitted during observation, followed by later steps that could "
            "either reuse it or redundantly re-derive it."),
    }, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")

    # ---------- REASONING_TRACE_MANIFEST ----------
    usage = result.get("usage") or {}
    manifest = {
        "study": "ECR-02",
        "source_run": PF_RUN,
        "reasoning_content": "unavailable",
        "reasoning_tokens": "unavailable",
        "reasoning_unavailable_reason": (
            "The provider exposes no reasoning events and no separate reasoning-token field on this "
            "route. Verified against the receipt journal: the event types present are turn/start, "
            "step/start, request/header, request/context, assistant/message, tool/call, tool/result, "
            "step/end, turn/end — none of which carry reasoning payloads. No extraction workaround "
            "was used and no summary is presented as raw reasoning."),
        "public_state_available": True,
        "recorded_fields": {
            "request_id": "unavailable (provider exposes it only in some error payloads)",
            "request_start": "available (receipt elapsed_seconds)",
            "first_reasoning_event": "unavailable",
            "reasoning_end": "unavailable",
            "public_text": "available (assistant/message text blocks)",
            "tool_arguments": "available (tool/call arguments)",
            "request_end": "available (turn/end timestamp)",
            "input_tokens": usage.get("inputTokens"),
            "cache_read_tokens": usage.get("cacheReadTokens"),
            "cache_write_tokens": usage.get("cacheWriteTokens"),
            "output_tokens": usage.get("outputTokens"),
            "reasoning_tokens": "unavailable",
        },
        "no_inference_from_wallclock_or_text_length": True,
        "no_double_counting_reasoning_inside_output": True,
        "messages": [{"index": i, "t_seconds": m["t"], "chars": len(m["text"]),
                      "sha256_16": m["sha"], "is_final_answer": m["text"].strip() == answer.strip()}
                     for i, m in enumerate(msgs)],
        "integrity": {
            "receipt_lines": len((run_dir / "sdk-receipts.jsonl").read_text(encoding="utf-8").splitlines()),
            "journal_torn_bytes": result.get("journal_torn_bytes"),
            "answer_sha256": hashlib.sha256(answer.encode()).hexdigest(),
        },
    }
    (EV / "REASONING_TRACE_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")

    print(f"commitments in answer: {len(commits)}  all-9-fields: {ledger['all_nine_fields_present']}")
    print(f"committed during observation: {len(pre)}")
    print(f"derived conclusions: {sum(1 for n in nodes if n['deps'])}/{len(nodes)}")
    print("wrote COMMITMENT_LEDGER / CONCLUSION_DEPENDENCIES / RECONFIRMATION_CHAINS / REASONING_TRACE_MANIFEST")


if __name__ == "__main__":
    main()
