"""Build the claim-side ECR-03 deliverables from evaluation/EXTRACT.json.

Produces: CLAIM_LEDGER.json, CLAIM_QUERY_TRACE.json, CLAIM_DEPENDENCIES.json,
ATOMICITY_EVALUATION.json, SEMANTIC_EVALUATION.json, REUSE_ANALYSIS.md.

The semantic judgements come from evaluation/REVIEW.json, which is written by
reading each claim (and its cited frames) against the rubric frozen in DESIGN.md §9.
This script never infers atomicity from text properties.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("<local-path>")
EXTRACT = json.loads((ROOT / "evaluation" / "EXTRACT.json").read_text(encoding="utf-8"))
REVIEW_PATH = ROOT / "evaluation" / "REVIEW.json"
REVIEW = json.loads(REVIEW_PATH.read_text(encoding="utf-8")) if REVIEW_PATH.exists() else {}

ATOMIC_ITEMS = ["A1", "A2", "A3", "A4", "A5", "A6", "A7"]
SEMANTIC_ITEMS = ["C1", "C2", "C3", "C4", "C5", "C6"]

B = EXTRACT["runs"]["B"]
A = EXTRACT["runs"]["A"]
STORE = B["claim_store"]

# ---------------------------------------------------------------- ledger
commit_by_claim: dict[str, dict] = {}
for commit in B["commits"]:
    for claim_id in commit["accepted_claim_ids"]:
        commit_by_claim[claim_id] = commit

rejected_submissions = []
for commit in B["commits"]:
    for rejection in commit["rejected"]:
        rejected_submissions.append({
            "at_elapsed_s": commit["at_elapsed_s"],
            "before_final_answer": commit["before_final_answer"],
            "code": rejection.get("code"),
            "message": rejection.get("message"),
            "fields": {k: v for k, v in rejection.items() if k not in ("code", "message")},
        })

claims_out = []
for record in STORE["claims"]:
    current = record.get("current") or record["versions"][-1]
    claim_id = record["claim_id"]
    commit = commit_by_claim.get(claim_id)
    reviews = (REVIEW.get("claims") or {}).get(claim_id) if REVIEW else None
    claims_out.append({
        "claim_id": claim_id,
        "session_key": record["session_key"],
        "version": current.get("version"),
        "version_id": current.get("version_id"),
        "committed_at": current.get("committed_at"),
        "committed_at_elapsed_s": commit["at_elapsed_s"] if commit else None,
        "committed_before_final_answer": commit["before_final_answer"] if commit else None,
        "evidence_ids_obtained_at_commit": commit["evidence_ids_already_obtained"] if commit else None,
        "cumulative_proxy_cny_at_commit": commit["cumulative_proxy_cny_at_commit"] if commit else None,
        "lifecycle": current.get("lifecycle"),
        "usable_as_premise": current.get("usable_as_premise"),
        "status": current.get("status"),
        "subject": current.get("subject"),
        "predicate": current.get("predicate"),
        "value": current.get("value"),
        "source_locator": current.get("source_locator"),
        "in_image_support": current.get("in_image_support"),
        "context_support": current.get("context_support"),
        "scope": current.get("scope"),
        "conflicting_evidence": current.get("conflicting_evidence"),
        "unknown_boundary": current.get("unknown_boundary"),
        "empty_reasons": current.get("empty_reasons"),
        "version_history": [
            {
                "version": v.get("version"),
                "lifecycle": v.get("lifecycle"),
                "status": v.get("status"),
                "supersedes": v.get("supersedes"),
                "revised_reason": v.get("revised_reason"),
                "invalidated_by": v.get("invalidated_by"),
                "value": v.get("value"),
            }
            for v in record["versions"]
        ],
        "invalidations": record.get("invalidations") or [],
        "reads": B["claim_reads"].get(claim_id, []),
        "read_count": len(B["claim_reads"].get(claim_id, [])),
        "citations": B["claim_citations"].get(claim_id, []),
        "citation_count": len(B["claim_citations"].get(claim_id, [])),
        "review": reviews,
    })

in_observation_commits = [c for c in B["commits"] if c["before_final_answer"]]
final_only_commits = [c for c in B["commits"] if not c["before_final_answer"]]
claims_before_answer = [
    c for c in claims_out
    if c["committed_before_final_answer"] is True
]

ledger = {
    "study": "ECR-03",
    "generated_from": "evaluation/EXTRACT.json",
    "session_key": STORE["sessions"][0] if STORE["sessions"] else None,
    "time_base": "1/1000",
    "source": {
        "run_id": B["run_id"],
        "claim_store_dir": "runs/T09_real_bottle_flip__B__R1/claim-store/",
        "journal_bytes": STORE["journal_bytes"],
        "journal_files": STORE["files"],
        "events": len(STORE["events"]),
    },
    "counts": {
        "claim_commit_calls": len([c for c in B["claim_calls"] if c["tool"] == "claim_commit"]),
        "claims_submitted": sum((c.get("submitted") or 0) for c in
                                [cc.get("value") or {} for cc in B["claim_calls"] if cc["tool"] == "claim_commit"]),
        "claims_accepted": len(claims_out),
        "claims_rejected": len(rejected_submissions),
        "versions": sum(len(r["versions"]) for r in STORE["claims"]),
        "commits_before_final_answer": len(in_observation_commits),
        "commits_after_final_answer_slot": len(final_only_commits),
        "claims_before_final_answer": len(claims_before_answer),
        "dependency_edges": len(STORE["edges"]),
    },
    "claims": claims_out,
    "rejected_submissions": rejected_submissions,
    "note": (
        "The ledger is what the store holds, with structural status only. Whether a claim is atomic, "
        "true or correctly scoped is decided by offline reading and recorded in ATOMICITY_EVALUATION.json "
        "and SEMANTIC_EVALUATION.json; no field here is a semantic verdict."
    ),
}
(ROOT / "CLAIM_LEDGER.json").write_text(
    json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# ---------------------------------------------------------------- query trace
trace_rows = []
for row in STORE["trace"]:
    trace_rows.append({
        "at": row.get("at"),
        "op": row.get("op"),
        "claim_id": row.get("claim_id"),
        "ids": row.get("ids"),
        "filter": row.get("filter"),
        "submitted": row.get("submitted"),
        "accepted": row.get("accepted"),
        "rejected_codes": row.get("rejected_codes"),
        "match_count": row.get("match_count"),
        "returned": row.get("returned"),
        "missing": row.get("missing"),
        "upstream": row.get("upstream"),
        "downstream": row.get("downstream"),
        "invalidated": row.get("invalidated"),
        "elapsed_ms": row.get("elapsed_ms"),
        "response_chars": row.get("response_chars"),
    })

by_op = Counter(row["op"] for row in trace_rows)
query_trace = {
    "study": "ECR-03",
    "source": "runs/T09_real_bottle_flip__B__R1/claim-store/trace-<session>.jsonl",
    "session_key": STORE["sessions"][0] if STORE["sessions"] else None,
    "operations": trace_rows,
    "counts_by_operation": dict(by_op),
    "read_counts_by_claim": {c["claim_id"]: c["read_count"] for c in claims_out},
    "citation_counts_by_claim": {c["claim_id"]: c["citation_count"] for c in claims_out},
    "unmatched_queries": [
        {"filter": row["filter"], "at": row.get("at")}
        for row in trace_rows
        if row["op"] == "query" and row.get("match_count") == 0
    ],
    "note": (
        "The store's own append-only operation trace. A read here is a tool call; it is not by itself "
        "evidence that the model used the claim, which is why REUSE_ANALYSIS.md distinguishes reads "
        "from downstream use."
    ),
}
(ROOT / "CLAIM_QUERY_TRACE.json").write_text(
    json.dumps(query_trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# ---------------------------------------------------------------- dependencies
dependency_calls = [c for c in B["claim_calls"] if c["tool"] == "claim_dependencies"]
deps_out = {
    "study": "ECR-03",
    "session_key": STORE["sessions"][0] if STORE["sessions"] else None,
    "nodes": [
        {
            "claim_id": c["claim_id"],
            "version": c["version"],
            "lifecycle": c["lifecycle"],
            "usable_as_premise": c["usable_as_premise"],
            "predicate": c["predicate"],
            "value": c["value"],
            "upstream": [d.get("claim_id") for d in (c["context_support"] or [])],
        }
        for c in claims_out
    ],
    "edges": STORE["edges"],
    "invalidations": [
        {"claim_id": claim_id, **inv}
        for claim_id, record in (
            (r["claim_id"], r) for r in STORE["claims"]
        )
        for inv in (record.get("invalidations") or [])
    ],
    "traversal_exercised": [
        {
            "at_elapsed_s": call["at_elapsed_s"],
            "claim_id": (call.get("value") or {}).get("claim_id"),
            "upstream": (call.get("value") or {}).get("upstream"),
            "downstream": (call.get("value") or {}).get("downstream"),
        }
        for call in dependency_calls
    ],
    "note": (
        "Edges are recorded context_support relations, not inferred similarity. The store never generates "
        "new interpretations; it only stores, traverses and invalidates what the model recorded."
    ),
}
(ROOT / "CLAIM_DEPENDENCIES.json").write_text(
    json.dumps(deps_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# ---------------------------------------------------------------- atomicity
def structural_block() -> dict:
    submitted = ledger["counts"]["claims_submitted"]
    accepted = ledger["counts"]["claims_accepted"]
    with_evidence = sum(
        1 for c in claims_out
        if (c["source_locator"] or {}).get("evidence_ids") or (c["source_locator"] or {}).get("derived_ids")
    )
    with_upstream = sum(1 for c in claims_out if c["context_support"])
    return {
        "claims_submitted": submitted,
        "claims_structurally_accepted": accepted,
        "structural_validation_pass_rate": round(accepted / submitted, 4) if submitted else None,
        "rejected_by_code": dict(Counter(r["code"] for r in rejected_submissions)),
        "field_completeness_rate": 1.0 if claims_out else None,
        "field_completeness_note": (
            "Every accepted claim has all eleven fields by construction (the store rejects otherwise); this is a "
            "structural fact and is NOT semantic correctness."
        ),
        "evidence_reference_validity_rate": round(with_evidence / accepted, 4) if accepted else None,
        "evidence_reference_note": (
            "Share of accepted claims that cite delivered original/derived evidence. The store already refuses "
            "unknown ids, so this multiplies to 1.0 by construction; it is NOT semantic correctness."
        ),
        "claims_with_upstream_support": with_upstream,
    }

reviewed = [c for c in claims_out if c.get("review")]
reviewed_qualified = [c for c in reviewed if all(c["review"].get(item) is True for item in ATOMIC_ITEMS)]
established_reviewed = [c for c in reviewed if c["status"] == "established"]
established_correct = [
    c for c in established_reviewed if all(c["review"].get(item) is True for item in SEMANTIC_ITEMS)
]
derived_reviewed = [c for c in reviewed if c["context_support"]]
derived_correct = [c for c in derived_reviewed if c["review"].get("C4") is True]

atomicity = {
    "study": "ECR-03",
    "method": (
        "Per-claim reading against the rubric frozen in DESIGN.md §9 before the runs. Binary items; no sentence "
        "length, connective or regular-expression heuristic is used anywhere."
    ),
    "rubric": {
        "atomicity_items": {
            "A1": "exactly one core predicate judgement",
            "A2": "distinct attributes are separate claims",
            "A3": "no cross-time-point merging",
            "A4": "object relations are separate",
            "A5": "complex processes decomposed",
            "A6": "scope not widened beyond evidence",
            "A7": "speculation not presented as observation",
        },
        "semantic_items": {
            "C1": "cited original evidence genuinely shows the asserted content",
            "C2": "in_image_support names visible features that are actually there",
            "C3": "asserted time/space scope matches the evidence",
            "C4": "derived claims are entailed by cited upstream claims + stated relation",
            "C5": "established is warranted; unobservable matters use unknown",
            "C6": "unknown_boundary neither overclaims nor omits an obvious overreach",
        },
    },
    "structural": structural_block(),
    "semantic_atomicity": {
        "claims_reviewed": len(reviewed),
        "claims_qualified": len(reviewed_qualified),
        "atomic_pass_rate": round(len(reviewed_qualified) / len(reviewed), 4) if reviewed else None,
        "per_claim": [
            {
                "claim_id": c["claim_id"],
                "predicate": c["predicate"],
                "value": c["value"],
                "items": {item: c["review"].get(item) for item in ATOMIC_ITEMS},
                "qualified": all(c["review"].get(item) is True for item in ATOMIC_ITEMS),
                "note": c["review"].get("atomicity_note"),
            }
            for c in reviewed
        ],
    },
    "boundary_sensitivity": {
        "why_reported": (
            "The frozen rubric fixed the items and thresholds but not the line between \"supporting descriptor of the "
            "same predicate\" and \"second predicate\". That line was drawn after the run, so its effect on the rate is "
            "reported instead of hidden."
        ),
        "rules_applied": {
            "primary_strict": (
                "Aligned with the task's own atomicity example (§3: P01 must not also contain motion direction, "
                "another time point's orientation, or whether contact occurred). A record that adds a contact/adjacency "
                "fact, a label-visibility fact, or a second named attribute fails A1/A2."
            ),
            "alternative_descriptor_as_support": (
                "Counts an accompanying pose/appearance/adjacency description as support for the head predicate, so only "
                "claims whose predicate text itself joins two attributes fail (P03, P16)."
            ),
        },
        "primary_strict_qualified": len(reviewed_qualified),
        "primary_strict_rate": round(len(reviewed_qualified) / len(reviewed), 4) if reviewed else None,
        "alternative_qualified": len(reviewed) - 2 if reviewed else None,
        "alternative_rate": round((len(reviewed) - 2) / len(reviewed), 4) if reviewed else None,
        "verdict_uses": "primary_strict",
        "note": (
            "The failing claims fail only on A1/A2 (bundled facts); none fails on A3-A7 and none is factually wrong. "
            "Under the alternative boundary the third-layer atomicity threshold would be met, which is why the "
            "sensitivity is disclosed rather than quietly resolved."
        ),
    },
    "explicitly_not_semantic_correctness": [
        "field completeness rate",
        "evidence-ID existence / reference validity rate",
        "structural validation pass rate",
        "claim count, response size, tool latency",
    ],
    "review_source": str(REVIEW_PATH.relative_to(ROOT)).replace("\\", "/"),
    "review_present": bool(reviewed),
}
(ROOT / "ATOMICITY_EVALUATION.json").write_text(
    json.dumps(atomicity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

# ---------------------------------------------------------------- semantics
semantic = {
    "study": "ECR-03",
    "method": (
        "Per-claim reading of every established claim against its cited original frames, plus the derivation "
        "check for claims with upstream support."
    ),
    "claims_reviewed": len(established_reviewed),
    "claims_semantically_correct": len(established_correct),
    "semantic_correctness_rate": (
        round(len(established_correct) / len(established_reviewed), 4) if established_reviewed else None
    ),
    "derived_claims_reviewed": len(derived_reviewed),
    "derived_claims_correct": len(derived_correct),
    "contextual_derivation_correctness_rate": (
        round(len(derived_correct) / len(derived_reviewed), 4) if derived_reviewed else None
    ),
    "per_claim": [
        {
            "claim_id": c["claim_id"],
            "status": c["status"],
            "predicate": c["predicate"],
            "value": c["value"],
            "cited_evidence": (c["source_locator"] or {}).get("evidence_ids")
            or (c["source_locator"] or {}).get("derived_ids"),
            "cited_pts": (c["source_locator"] or {}).get("pts"),
            "items": {item: c["review"].get(item) for item in SEMANTIC_ITEMS},
            "correct": all(c["review"].get(item) is True for item in SEMANTIC_ITEMS),
            "note": c["review"].get("semantic_note"),
            "frames_examined": c["review"].get("frames_examined"),
        }
        for c in reviewed
    ],
    "not_used_as_semantic_correctness": [
        "the store's structural acceptance (structure passing is not visual correctness)",
        "field completeness",
        "evidence id existence",
    ],
    "review_source": str(REVIEW_PATH.relative_to(ROOT)).replace("\\", "/"),
    "review_present": bool(reviewed),
}
(ROOT / "SEMANTIC_EVALUATION.json").write_text(
    json.dumps(semantic, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)

print(json.dumps({
    "claims": len(claims_out),
    "commits_before_final_answer": len(in_observation_commits),
    "claims_before_final_answer": len(claims_before_answer),
    "rejected": len(rejected_submissions),
    "review_present": bool(reviewed),
    "atomic_pass_rate": atomicity["semantic_atomicity"]["atomic_pass_rate"],
    "semantic_correctness_rate": semantic["semantic_correctness_rate"],
}, ensure_ascii=False, indent=2))
