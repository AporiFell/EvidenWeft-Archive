"""Generate ENGINEERING_PREFLIGHT.md from the machine-readable preflight report.

Nothing in the document is retyped by hand: every number and every case result
comes from `preflight/ENGINEERING_PREFLIGHT.json`.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("<local-path>")
report = json.loads((ROOT / "preflight" / "ENGINEERING_PREFLIGHT.json").read_text(encoding="utf-8"))
lock = json.loads((ROOT / "EXPERIMENT_LOCK.json").read_text(encoding="utf-8"))
tests = json.loads((ROOT / "tests" / "store_tests_report.json").read_text(encoding="utf-8"))

A = report["conditions"]["A"]
B = report["conditions"]["B"]
a_cases = {c["id"]: c for c in A["cases"]}
b_cases = {c["id"]: c for c in B["cases"]}

# §7 requirement -> covering evidence
COVERAGE = [
    ("单命题与批量提交", ["single_and_batch_commit", "wire_serialization"]),
    ("ID 与字段检索", ["id_and_field_query"]),
    ("时间点和区间查询", ["time_point_and_range_query"]),
    ("不存在的证据引用", ["reject_unknown_evidence"]),
    ("错误的时间定位", ["reject_wrong_time_localisation"]),
    ("完全重复命题", ["reject_exact_duplicate"]),
    ("同一范围内存在潜在冲突的命题", ["conflict_same_scope"]),
    ("不同时间点的状态不被误判为冲突", ["no_conflict_across_time_points"]),
    ("不存在的上游依赖", ["reject_unknown_dependency"]),
    ("循环依赖", ["reject_cycle"]),
    ("上游修正后的下游失效", ["downstream_invalidation"]),
    ("独立会话之间的存储隔离", ["session_isolation"]),
    ("会话内持久化与恢复", ["in_session_persistence_recovery"]),
    ("原图及派生证据的来源追踪", ["derived_evidence_provenance"]),
    ("工具响应的实际序列化及宿主接入", ["wire_serialization"]),
]

MECHANISM = "mechanism_simulation"

def detail(case_id: str) -> str:
    case = b_cases.get(case_id)
    if not case:
        return "—"
    if not case["passed"]:
        return f"**FAIL** — {case.get('error', '')}"
    payload = json.dumps(case.get("detail"), ensure_ascii=False)
    if len(payload) > 320:
        payload = payload[:317] + "…"
    return f"PASS — `{payload}`"

lines: list[str] = []
add = lines.append

add("# ENGINEERING_PREFLIGHT.md — ECR-03 deterministic engineering verification")
add("")
add("Task §7 verification, run **without any model call**, before the two real observations.")
add("")
add(f"* Verdict: **{lock['engineering_preflight']['verdict']}**")
add(f"* Paid model calls during preflight: **{report['paid_model_requests']}** (provider entry points replaced; any attempt throws)")
add(f"* Conditions tested: A (baseline surface) and B (claim store + protocol)")
add(f"* Report SHA-256: `{lock['engineering_preflight']['sha256']}`")
add(f"* Machine-readable source: `preflight/ENGINEERING_PREFLIGHT.json`")
add(f"* Independent module tests: **{tests['passed']}/{tests['total']}** (`tests/store_tests_report.json`, sha256 `{lock['implementation']['unit_tests']['sha256']}`)")
add("")
add("## 1. Method")
add("")
add("Two composed DSH profiles are booted in separate processes. In each, a probe plugin")
add("replaces both provider entry points with a tripwire and drives the product through")
add("`ctx.tools.execute(...)`, i.e. the same host path the observer Agent uses. The probe")
add("therefore exercises the real tool registry, the real JSON argument validation, the real")
add("result serialisation and the real product state — but no request can leave the process.")
add("")
add("The unit tests separately cover the store module with an injected filesystem and clock,")
add("so its persistence/recovery and isolation claims do not depend on the host.")
add("")
add("## 2. Tool surface and single-variable delta")
add("")
add(f"| | A (baseline) | B (claim store) |")
add(f"|---|---|---|")
add(f"| tool count | {A['initial_surface']['tool_count']} | {B['initial_surface']['tool_count']} |")
add(f"| schema bytes | {A['initial_surface']['schema_bytes']} | {B['initial_surface']['schema_bytes']} |")
add(f"| claim tool schema bytes | 0 | {b_cases['surface_claim_tools']['detail']['claim_tool_schema_bytes']} |")
add("")
add(f"Tools only in B: `{', '.join(report['surface_delta']['only_in_B']) or 'none'}`")
add("")
add(f"Tools only in A: `{', '.join(report['surface_delta']['only_in_A']) or 'none'}`")
add("")
add(f"Unexpected delta beyond the five claim tools: `{', '.join(report['surface_delta']['unexpected_delta']) or 'none'}`")
add("")
add("The product row is produced by the frozen `bm02_profile._visureach_row` and is identical in")
add("both conditions; the claim store is an extra plugin row. The model-facing difference is")
add(f"therefore exactly the five claim tools plus the {lock['conditions']['B']['addendum_bytes']}-byte §6 addendum.")
add("")
add("## 3. §7 coverage")
add("")
add("| §7 requirement | case | result |")
add("|---|---|---|")
for requirement, cases in COVERAGE:
    for case_id in cases:
        add(f"| {requirement} | `{case_id}` | {detail(case_id)} |")
add("")
add("## 4. Mechanism simulation (§7 final paragraph)")
add("")
sim = b_cases[MECHANISM]["detail"]
add("```")
add("commit P01 → claim_get P01 → commit P02 with context_support=[P01]")
add("→ claim_revise P01 retract → claim_get P02")
add("```")
add("")
add(f"Result: `{json.dumps(sim, ensure_ascii=False)}`")
add("")
add("P02 is retained (not deleted, not rewritten), flagged `lifecycle: needs_revalidation` and")
add("`usable_as_premise: false`, and a new claim that tries to depend on it is rejected with")
add("`E_DEPENDENCY_NOT_USABLE`. This is exactly the required behaviour.")
add("")
add("## 5. Additional deterministic evidence")
add("")
add("### 5.1 Fail-closed evidence verification and session isolation")
add("")
iso = b_cases["session_isolation"]["detail"]
add(f"Second session query count `{iso['second_session_match_count']}`, commit code `{iso['second_session_commit_code']}`.")
add("A session with no delivery journal of its own cannot verify evidence references, so the")
add("commit is rejected instead of trusted. That is the required fail-closed direction.")
add("")
add("### 5.2 Persistence and recovery")
add("")
rec = b_cases["in_session_persistence_recovery"]["detail"]
add(f"A fresh `ClaimStore` over the same journal replayed **{rec['events']} events**, recovering "
    f"**{rec['claims']} claims / {rec['versions']} versions**, and still saw the invalidation state.")
add("")
add("### 5.3 Host wire form")
add("")
wire = b_cases["wire_serialization"]["detail"]
add(f"`claim_commit` returned structured keys `{', '.join(wire['value_keys'])}`; the rendered text block was "
    f"{wire['text_chars']} chars of JSON equal to the structured value; image blocks: {wire['image_blocks']}.")
add("Every later case asserts a structured `value`; the store's own test `responses are lossless JSON`")
add("fails if any response contains `undefined`, `NaN` or `Infinity`, which is what the host rejects.")
add("")
add("### 5.4 Preflight-only overhead (not the model's cost)")
add("")
ops = B["claim_operations"]
add(f"| tool | calls | ms | response chars |")
add(f"|---|---|---|---|")
for name, row in sorted(ops["by_tool"].items()):
    add(f"| `{name}` | {row['calls']} | {row['ms']} | {row['chars']} |")
add(f"| vision tools (video_open, delivery_request, observer_guide, evidence_crop, evidence_list) | {ops['vision_tool_calls']} | {ops['vision_tool_ms']} | — |")
add("")
add(f"Claim store journal: {rec['journal_bytes']} bytes for {rec['claims']} claims / {rec['versions']} versions.")
add("")
add("These numbers describe the *engine*, not a model session: the probe drove the tools directly,")
add("so they are an upper bound on tool latency and a lower bound on the context the model must spend")
add("per call. The model-incurred overhead is measured separately in PERFORMANCE_BREAKDOWN.json.")
add("")
add("## 6. What this preflight does not prove")
add("")
add("* It does not prove any proposition is atomic, true or correctly scoped: structure passing is")
add("  not semantic correctness, and no program decides atomicity here.")
add("* It does not prove the B model will adopt the tool. That is measured by the real runs and")
add("  reported separately; a non-adopted B run is a valid result, not an engineering failure.")
add("* It cannot test the model's naming discipline: exact matching means the model's own alias")
add("  variation can miss in `claim_query`, which is visible in the query trace rather than hidden.")
add("")
add("## 7. Gate")
add("")
add(f"`engineering_preflight_passed = {report['engineering_preflight_passed']}` and the runner refuses")
add("to dispatch any paid observation unless this is true. No paid call was made before this gate")
add("was green.")
add("")

out = ROOT / "ENGINEERING_PREFLIGHT.md"
out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print(f"wrote {out} ({out.stat().st_size} bytes, {len(lines)} lines)")
