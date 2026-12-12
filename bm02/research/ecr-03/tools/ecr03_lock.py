"""Write EXPERIMENT_LOCK.json before the first paid observation.

Everything frozen here is read from the files that will be used by the runs, not
retyped from memory: prompt bytes/SHA, module SHA, preflight report SHA, route,
pricing, pins, deliverable list (from the recovered spec §14).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path("<local-path>")
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path("<local-path>")))

import bm02_runner as runner  # noqa: E402
import ecr03_profile as profile_mod  # noqa: E402
import ecr03_runner as ecr03  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


tasks, common = runner.load_tasks()
task = tasks["T09_real_bottle_flip"]
prompt_a = runner.build_prompt(task, common)
prompt_b = prompt_a + "\n\n" + ecr03.ADDENDUM

preflight_report = ROOT / "preflight" / "ENGINEERING_PREFLIGHT.json"
preflight = json.loads(preflight_report.read_text(encoding="utf-8"))
assert preflight["engineering_preflight_passed"] is True, "cannot freeze: engineering preflight did not pass"

modules = {
    str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p)
    for p in (
        ROOT / "claimstore" / "claim_store.mjs",
        ROOT / "claimstore" / "evidence_registry.mjs",
        ROOT / "claimstore" / "claim_tools.mjs",
    )
}
tools = {
    str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p)
    for p in (
        ROOT / "tools" / "ecr03_preflight_probe.mjs",
        ROOT / "tools" / "ecr03_runner.py",
        ROOT / "tools" / "ecr03_profile.py",
        ROOT / "tools" / "ecr03_store_tests.mjs",
        ROOT / "protocols" / "condition_b_addendum.md",
        ROOT / "tools" / "ecr03_tasks.json",
    )
}

lock = {
    "lock_version": "ecr-03.1.0.0",
    "benchmark": "ECR-03",
    "status": "frozen_before_first_paid_run",
    "frozen_at": "2026-12-12T18:20:00+08:00",
    "frozen_note": (
        "Written after the deterministic engineering preflight passed and before any paid observation "
        "of this batch. Does not modify any BM02 sealed score or any public main."
    ),
    "study": {
        "type": "tool_intervention",
        "counts_toward_bm02_official_benchmark": False,
        "modifies_bm02_frozen_scores": False,
        "follows": ["ECR-01 (INCONCLUSIVE)", "ECR-02 (INCONCLUSIVE, NOT_ADOPTED deferred)"],
        "mechanism_change": "publication of an atomic proposition becomes a tool call instead of prose, so the moment of publication is a host-observable event",
        "hypothesis": (
            "exteriorising already-established atomic propositions reduces repeated confirmation and re-derivation of the same facts"
        ),
        "hypothesis_assumed": False,
    },
    "conditions": {
        "A": {
            "role": "unmodified baseline",
            "product": "VisReach CP04",
            "profile": "stock VisReach row only; original prompt and tool contract; no claim tool",
            "prompt_bytes": len(prompt_a.encode()),
            "prompt_sha256": hashlib.sha256(prompt_a.encode()).hexdigest(),
        },
        "B": {
            "role": "atomic claim store + commit protocol",
            "product": "VisReach CP04 (identical row)",
            "profile": "stock VisReach row + one experimental claim-store row",
            "prompt": "A prompt plus the frozen §6 submission/reuse protocol",
            "addendum_file": "protocols/condition_b_addendum.md",
            "addendum_bytes": len(ecr03.ADDENDUM.encode()),
            "prompt_bytes": len(prompt_b.encode()),
            "prompt_sha256": hashlib.sha256(prompt_b.encode()).hexdigest(),
            "tools": profile_mod.CLAIM_TOOL_NAMES,
            "base_operations_mapping": {
                "claim_commit": "claim_commit",
                "claim_query": "claim_query",
                "claim_get": "claim_get",
                "claim_revise": "claim_revise",
                "claim_dependencies": "claim_dependencies",
            },
        },
    },
    "single_variable_enforcement": {
        "mechanism": (
            "both conditions mount the same VisReach row produced by bm02_profile._visureach_row; composed with an "
            "identical run directory the profiles differ by exactly one row (the claim-store row) and the VisReach row "
            "is byte-identical"
        ),
        "verified_in_preflight": True,
        "preflight_surface_delta": preflight["surface_delta"],
        "no_visual_algorithm_change": True,
        "no_new_visual_tools": True,
        "claim_tool_imports_product_code": False,
        "product_code_touched": [],
        "intervention_is_one_unit": (
            "tool availability and the §6 protocol are introduced together; this study cannot separate their effects"
        ),
    },
    "implementation": {
        "modules": modules,
        "tools": tools,
        "store_design": {
            "storage": "append-only JSONL journal per session",
            "retrieval": "exact field matching, deterministic range matching, direct id access",
            "embedding": False,
            "llm_retrieval": False,
            "semantic_similarity": False,
            "extra_model_calls": False,
            "prediloom_participation": False,
            "atomicity_decided_by_program": False,
            "atomicity_decided_by": "model + offline review",
        },
        "unit_tests": {
            "file": "tools/ecr03_store_tests.mjs",
            "report": "tests/store_tests_report.json",
            "sha256": sha256(ROOT / "tests" / "store_tests_report.json"),
        },
    },
    "environment": {
        "visureach_commit": "6466eebe6b618598b6e1a8c33a34f2d33ed62dbe",
        "evidenweft_commit": "323df669bb806984e18c25b3a75756504d646491",
        "prediloom_commit": "9e212088c930bce2e02d24ef74dbc337ab0a0726",
        "product_version": "0.7.0-rc.3 / EvidenWeft 0.7.0rc3 / PrediLoom 0.4.0rc1",
        "route": runner.ROUTE,
        "pricing_usd_per_1m_tokens": {k: str(v) for k, v in runner.PRICE.items()},
        "fx_cny_per_usd": "7.50",
        "cost_note": "peak proxy cost only; actual billed amount unknown",
        "reasoning_content": "unavailable on this SDK route (no reasoning events, no reasoning-token field)",
        "watchdog_seconds": runner.RUN_WATCHDOG_SECONDS,
    },
    "batch": {
        "media": "M09_real_bottle_flip",
        "media_sha256": runner.MEDIA_SHA256,
        "media_duration_seconds": runner.MEDIA_DURATION_S,
        "media_source_frames": runner.MEDIA_FRAME_COUNT,
        "media_first_pts": runner.MEDIA_FIRST_PTS,
        "media_last_pts": profile_mod.MEDIA_LAST_PTS,
        "task": "T09_real_bottle_flip",
        "planned_real_observation_runs": 2,
        "planned_adoption_preflight_runs": 0,
        "planned_engineering_preflight_model_calls": 0,
        "order": ["A", "B"],
        "run_ids": ecr03.RUN_IDS,
        "replacement_runs_allowed": False,
        "third_observation_allowed": False,
        "prompt_retuned_after_first_run_allowed": False,
    },
    "isolation": {
        "one_process_per_run": True,
        "one_session_per_run": True,
        "cold_application_cache": True,
        "independent_claim_store": True,
        "praxifold_loaded": False,
        "shares_other_experiments_claims_answers_experience": False,
        "history_trimming": False,
        "visual_evidence_deletion": False,
    },
    "evaluation": {
        "rubric_frozen_in": "DESIGN.md §9 (atomicity A1-A7, semantic correctness C1-C6)",
        "rubric_sha256": sha256(ROOT / "DESIGN.md"),
        "adoption_criteria_frozen_in": "DESIGN.md §10",
        "quality_thresholds": {"atomic_pass_rate_min": 0.8, "semantic_correctness_min": 0.8},
        "structural_metrics_are_not_semantic_correctness": True,
        "atomicity_judged_by": "per-claim reading; never sentence length, connectives or regex",
        "n_per_condition": 1,
        "performance_statements": "descriptive only; no significance claim",
    },
    "engineering_preflight": {
        "report": "preflight/ENGINEERING_PREFLIGHT.json",
        "sha256": sha256(preflight_report),
        "verdict": "ENGINEERING_PASS",
        "zero_paid_model_calls": True,
        "conditions_tested": ["A", "B"],
        "b_cases": len(preflight["conditions"]["B"]["cases"]),
        "b_cases_passed": sum(1 for c in preflight["conditions"]["B"]["cases"] if c["passed"]),
        "a_cases": len(preflight["conditions"]["A"]["cases"]),
        "a_cases_passed": sum(1 for c in preflight["conditions"]["A"]["cases"] if c["passed"]),
    },
    "deliverables_required_by_spec_section_14": [
        "DESIGN.md",
        "TOOL_CONTRACT.md",
        "EXPERIMENT_LOCK.json",
        "ENGINEERING_PREFLIGHT.md",
        "EXPERIMENT_RESULTS.md",
        "CLAIM_LEDGER.json",
        "CLAIM_QUERY_TRACE.json",
        "CLAIM_DEPENDENCIES.json",
        "ATOMICITY_EVALUATION.json",
        "SEMANTIC_EVALUATION.json",
        "REUSE_ANALYSIS.md",
        "REASONING_TRACE_MANIFEST.json",
        "PERFORMANCE_BREAKDOWN.json",
        "RESEARCH_STATE.json",
        "raw archived run receipts",
        "reproducible engineering tests and experiment runner",
    ],
    "archive": {
        "repository": "AporiFell/EvidenWeft-Archive",
        "branch": "research/ecr-03-atomic-claim-store",
        "path": "bm02/research/ecr-03/",
        "product_repository": "AporiFell/dsh-visureach",
        "product_branch": "research/ecr-03-atomic-claim-store",
        "public_main_modified": False,
    },
}
(ROOT / "EXPERIMENT_LOCK.json").write_text(
    json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(json.dumps({
    "frozen_at": lock["frozen_at"],
    "prompt_a_bytes": lock["conditions"]["A"]["prompt_bytes"],
    "prompt_b_bytes": lock["conditions"]["B"]["prompt_bytes"],
    "prompt_b_sha256": lock["conditions"]["B"]["prompt_sha256"],
    "preflight_sha256": lock["engineering_preflight"]["sha256"],
}, ensure_ascii=False, indent=2))
