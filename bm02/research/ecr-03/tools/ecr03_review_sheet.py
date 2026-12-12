"""Generate a readable per-claim review sheet for the offline semantic review.

Reads CLAIM_LEDGER.json plus the run's own VisReach delivery journal (read-only) to
resolve every cited evidence id to its frozen source PTS, and writes
evaluation/REVIEW_SHEET.md. The review itself is authored by hand in
evaluation/REVIEW.json; this file only prepares the material.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("<local-path>")
LEDGER = json.loads((ROOT / "CLAIM_LEDGER.json").read_text(encoding="utf-8"))
EXTRACT = json.loads((ROOT / "evaluation" / "EXTRACT.json").read_text(encoding="utf-8"))
B = EXTRACT["runs"]["B"]

RUN_DIR = ROOT / "runs" / "T09_real_bottle_flip__B__R1"
JOURNAL_DIR = RUN_DIR / "cache" / "active-journal-v3"

# evidence id -> provenance, straight from the product's own delivery journal
frames: dict[str, dict] = {}
derived: dict[str, dict] = {}
order: list[str] = []
for path in sorted(JOURNAL_DIR.glob("*.jsonl")):
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        event = json.loads(line)
        for frame in event.get("frames") or []:
            evidence_id = frame.get("evidence_id")
            if not evidence_id or evidence_id in frames:
                continue
            frames[evidence_id] = {
                "pts": frame.get("pts"),
                "seconds": frame.get("seconds"),
                "source_frame": frame.get("source_frame"),
                "via": event.get("event"),
            }
            order.append(evidence_id)
        if event.get("event") == "derived_image" and event.get("derived_id"):
            derived[event["derived_id"]] = {
                "parent": event.get("parent_evidence_id"),
                "pts": event.get("pts"),
                "native_xywh": event.get("native_xywh"),
                "scale": event.get("scale"),
            }
        if event.get("event") == "derived_view_pack" and event.get("pack_id"):
            for tile in event.get("tiles") or []:
                if tile.get("derived_id"):
                    derived[tile["derived_id"]] = {
                        "parent": tile.get("parent_evidence_id"),
                        "pts": tile.get("pts"),
                        "native_xywh": tile.get("native_xywh"),
                        "scale": tile.get("scale"),
                        "pack": event["pack_id"],
                    }

lines: list[str] = []
add = lines.append
add("# ECR-03 review sheet — condition B claims")
add("")
add(f"Run: `{B['run_id']}` · session `{B['claim_store']['sessions'][0]}`")
add(f"Claims: {len(LEDGER['claims'])} · commits before final answer: {LEDGER['counts']['commits_before_final_answer']}")
add(f"Final answer event index: {B['answer_event_index']} · tool calls: {B['tool_calls']} · wall {B['wall_seconds']}s")
add("")
add("## Delivery timeline (evidence the model actually held before answering)")
add("")
add("| # | evidence id | pts | s | source frame | via |")
add("|---|---|---|---|---|---|")
for index, evidence_id in enumerate(order, start=1):
    frame = frames[evidence_id]
    add(f"| {index} | `{evidence_id}` | {frame['pts']} | {frame['seconds']} | {frame['source_frame']} | `{frame['via']}` |")
add("")
if derived:
    add("Derived evidence:")
    add("")
    add("| derived id | parent | pts | native xywh | scale |")
    add("|---|---|---|---|---|")
    for derived_id, info in derived.items():
        add(f"| `{derived_id}` | `{info['parent']}` | {info['pts']} | {info['native_xywh']} | {info['scale']} |")
    add("")

add("## Claim tool calls in order")
add("")
for call in B["claim_calls"]:
    value = call.get("value") or {}
    accepted = value.get("accepted")
    accepted_text = json.dumps(accepted, ensure_ascii=False) if not isinstance(accepted, bool) else str(accepted)
    add(
        f"* t={call['at_elapsed_s']:.1f}s `{call['tool']}` event#{call['call_event_index']} "
        f"({call['duration_s']}s, {call['result_chars']} chars) accepted={accepted_text}"
    )
    if value.get("rejected"):
        add(f"  * rejected: `{json.dumps(value['rejected'], ensure_ascii=False)[:400]}`")
    if call["tool"] == "claim_revise":
        add(f"  * args: `{json.dumps(call['arguments'], ensure_ascii=False)[:400]}`")
add("")

add("## Claims, in order")
add("")
for claim in LEDGER["claims"]:
    locator = claim["source_locator"] or {}
    cited = []
    for evidence_id in (locator.get("evidence_ids") or []):
        frame = frames.get(evidence_id)
        cited.append(f"`{evidence_id}`(pts={frame['pts'] if frame else '?'})")
    for derived_id in (locator.get("derived_ids") or []):
        info = derived.get(derived_id)
        cited.append(f"`{derived_id}`(parent={info['parent'] if info else '?'}, pts={info['pts'] if info else '?'})")
    support = ", ".join(
        f"`{dep['claim_id']}`" + (f"({dep['relation']})" if dep.get("relation") else "")
        for dep in (claim["context_support"] or [])
    ) or "(none)"
    add(f"### {claim['claim_id']} — v{claim['version']} · {claim['status']} · {claim['lifecycle']}")
    add("")
    add(f"* subject: {claim['subject']}")
    add(f"* predicate: {claim['predicate']}")
    add(f"* value: {claim['value']}")
    add(f"* evidence: {', '.join(cited) if cited else '(none — derived)'} · locator pts={locator.get('pts')} region={locator.get('region')}")
    add(f"* in-image support: {claim['in_image_support']}")
    add(f"* context support: {support}")
    add(f"* scope: {json.dumps(claim['scope'], ensure_ascii=False)}")
    add(f"* conflicting evidence: {claim['conflicting_evidence']}")
    add(f"* unknown boundary: {claim['unknown_boundary']}")
    if claim.get("empty_reasons"):
        add(f"* empty reasons: {json.dumps(claim['empty_reasons'], ensure_ascii=False)}")
    if len(claim["version_history"]) > 1:
        add(f"* version history: {json.dumps(claim['version_history'], ensure_ascii=False)}")
    if claim.get("invalidations"):
        add(f"* invalidations: {json.dumps(claim['invalidations'], ensure_ascii=False)}")
    add(f"* reads: {claim['read_count']} {json.dumps(claim['reads'], ensure_ascii=False)[:200]}")
    add(f"* citations: {claim['citation_count']} {json.dumps(claim['citations'], ensure_ascii=False)[:300]}")
    add("")

add("## Vision tool sequence")
add("")
for call in B["vision_calls"]:
    add(f"* t={call['at_elapsed_s']:.1f}s `{call['name']}` ({call['duration_s']}s, {call['result_chars']} chars, error={call['is_error']})")
add("")
add("## Final answer")
add("")
add(B["answer"])
add("")

out = ROOT / "evaluation" / "REVIEW_SHEET.md"
out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print(f"wrote {out} ({out.stat().st_size} bytes, {len(lines)} lines); evidence ids={len(frames)} derived={len(derived)}")
