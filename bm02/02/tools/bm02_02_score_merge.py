"""Fold the restored four-fact review into BM02-02 scores, side by side.

The initial three-fact result is preserved, not overwritten. Every run carries
both blocks and the report shows the difference, so the revision is auditable.

The initial score stays the Pareto-frontier basis on purpose: those frontiers
were published under the initial rule, and re-deriving them under a post-hoc rule
would present a revision as if it were the original result.
"""
from __future__ import annotations

import json
from pathlib import Path

BM02 = Path(r"<LOCAL_WORKSPACE>")
SCORES = BM02 / "evaluation" / "SCORES.json"
REVIEW = BM02 / "evaluation" / "FOUR_FACT_REVIEW.json"
OUT = BM02 / "evaluation" / "SCORES_WITH_FOUR_FACT.json"


def main() -> None:
    scores = json.loads(SCORES.read_text(encoding="utf-8"))["scores"]
    review = json.loads(REVIEW.read_text(encoding="utf-8"))["runs"]

    rows = []
    for score in scores:
        run_id = score["run_id"]
        four = review.get(run_id)
        if not four:
            continue
        # The evaluator stores the three-fact result as understanding fields
        # rather than as supported_facts_count, so read what actually exists.
        initial_coverage = float(score["understanding_evidence_strict"])
        rows.append({
            "run_id": run_id,
            "product": score["condition"],
            "round": score["round"],
            "state": score["state"],
            "initial_three_fact": {
                "denominator": 3,
                "supported_fact_coverage": initial_coverage,
                "statement_only_coverage": float(score["understanding_statement_only"]),
                "status": score["understanding_status"],
                "note": (
                    "F03.1 was set to null in the first scorer, so the denominator was 3. "
                    "This is the published figure and remains the frontier basis."
                ),
            },
            "restored_four_fact": {
                "denominator": four["total_facts"],
                "supported_facts_count": four["supported_facts_count"],
                "supported_fact_coverage": four["supported_fact_coverage"],
                "unsupported_facts": [k for k, v in four["facts"].items() if not v["supported"]],
                "facts": four["facts"],
                "review_status": "single_reviewer_semantic_review",
                "not_independent_double_review": True,
            },
            "coverage_delta": round(
                four["supported_fact_coverage"] - initial_coverage, 6
            ),
            "wall_seconds": score["wall_seconds"],
            "peak_proxy_cny": score["peak_proxy_cny"],
        })

    payload = {
        "batch": "BM02-02",
        "task": "T03_micro_transient",
        "kind": "initial_and_restored_scores_side_by_side",
        "generated_note": (
            "The initial three-fact result is preserved as the published figure. The restored "
            "four-fact review uses the sealed denominator of 4 and records per-fact reasoning "
            "with its basis and its evidence note."
        ),
        "frontier_basis": "initial_three_fact",
        "frontier_basis_reason": (
            "Pareto frontiers were published under the initial rule. Re-deriving them under a "
            "post-hoc rule would present a revision as the original result."
        ),
        "runs": rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    print(f"{'run':34s} {'initial':>9s} {'restored':>9s} {'delta':>8s}  unsupported")
    for row in rows:
        i = row["initial_three_fact"]["supported_fact_coverage"]
        r = row["restored_four_fact"]["supported_fact_coverage"]
        print(f"{row['run_id']:34s} {i:9.4f} {r:9.4f} {row['coverage_delta']:+8.4f}  "
              f"{row['restored_four_fact']['unsupported_facts'] or '-'}")


if __name__ == "__main__":
    main()
