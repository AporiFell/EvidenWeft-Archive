# ENGINEERING_PREFLIGHT.md — ECR-03 deterministic engineering verification

Task §7 verification, run **without any model call**, before the two real observations.

* Verdict: **ENGINEERING_PASS**
* Paid model calls during preflight: **0** (provider entry points replaced; any attempt throws)
* Conditions tested: A (baseline surface) and B (claim store + protocol)
* Report SHA-256: `954d29f7620eacffac7ac272f0a59582a8400963fb1ebfef67f7fa8e048aa08b`
* Machine-readable source: `preflight/ENGINEERING_PREFLIGHT.json`
* Independent module tests: **25/25** (`tests/store_tests_report.json`, sha256 `c31b089eb9bee6f091f37298156973850036d793bb94ab6606341055b352490a`)

## 1. Method

Two composed DSH profiles are booted in separate processes. In each, a probe plugin
replaces both provider entry points with a tripwire and drives the product through
`ctx.tools.execute(...)`, i.e. the same host path the observer Agent uses. The probe
therefore exercises the real tool registry, the real JSON argument validation, the real
result serialisation and the real product state — but no request can leave the process.

The unit tests separately cover the store module with an injected filesystem and clock,
so its persistence/recovery and isolation claims do not depend on the host.

## 2. Tool surface and single-variable delta

| | A (baseline) | B (claim store) |
|---|---|---|
| tool count | 11 | 16 |
| schema bytes | 12825 | 19092 |
| claim tool schema bytes | 0 | 6268 |

Tools only in B: `claim_commit, claim_dependencies, claim_get, claim_query, claim_revise`

Tools only in A: `none`

Unexpected delta beyond the five claim tools: `none`

The product row is produced by the frozen `bm02_profile._visureach_row` and is identical in
both conditions; the claim store is an extra plugin row. The model-facing difference is
therefore exactly the five claim tools plus the 2387-byte §6 addendum.

## 3. §7 coverage

| §7 requirement | case | result |
|---|---|---|
| 单命题与批量提交 | `single_and_batch_commit` | PASS — `{"single": "P02", "batch": ["P03", "P04", "P05"], "submitted": 3}` |
| 单命题与批量提交 | `wire_serialization` | PASS — `{"value_keys": ["operation", "session_key", "submitted", "accepted", "rejected", "conflicts", "warnings", "evidence_registry", "store", "elapsed_ms"], "text_chars": 908, "image_blocks": 0, "accepted": [{"claim_id": "P01", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]}` |
| ID 与字段检索 | `id_and_field_query` | PASS — `{"get_version": 1, "field_match": 1, "empty_note": "No claim matches this filter. An empty result means no record exists; it is not evidence that the proposition is false and it does not confirm the negated proposition."}` |
| 时间点和区间查询 | `time_point_and_range_query` | PASS — `{"pts": 3, "point_matches": 5, "range_matches": 5}` |
| 不存在的证据引用 | `reject_unknown_evidence` | PASS — `{"code": "E_EVIDENCE_UNKNOWN", "message": "evidence id(s) were never delivered in this session: ev-deadbeefcafe"}` |
| 错误的时间定位 | `reject_wrong_time_localisation` | PASS — `{"code": "E_TIME_LOCATOR_MISMATCH", "asserted_pts": 103, "cited_pts": [3]}` |
| 完全重复命题 | `reject_exact_duplicate` | PASS — `{"code": "E_DUPLICATE_CLAIM", "duplicate_of": "P06"}` |
| 同一范围内存在潜在冲突的命题 | `conflict_same_scope` | PASS — `{"code": "W_CONFLICT_SAME_SCOPE", "with_claim": "P07"}` |
| 不同时间点的状态不被误判为冲突 | `no_conflict_across_time_points` | PASS — `{"accepted": "P09", "conflicts": 0}` |
| 不存在的上游依赖 | `reject_unknown_dependency` | PASS — `{"code": "E_DEPENDENCY_UNKNOWN", "unknown": ["P999"]}` |
| 循环依赖 | `reject_cycle` | PASS — `{"code": "E_DEPENDENCY_CYCLE", "pair": {"upId": "P11", "downId": "P12"}}` |
| 上游修正后的下游失效 | `downstream_invalidation` | PASS — `{"invalidated": ["P12"], "dependent_lifecycle": "needs_revalidation", "blocked_new_claim": "E_DEPENDENCY_NOT_USABLE", "downstream_listing": ["P12"]}` |
| 独立会话之间的存储隔离 | `session_isolation` | PASS — `{"second_session_match_count": 0, "second_session_commit_code": "E_EVIDENCE_REGISTRY_UNAVAILABLE", "note": "the second session has no delivery journal, so evidence references fail closed instead of being trusted"}` |
| 会话内持久化与恢复 | `in_session_persistence_recovery` | PASS — `{"events": 18, "claims": 14, "versions": 18, "journal_bytes": 17094}` |
| 原图及派生证据的来源追踪 | `derived_evidence_provenance` | PASS — `{"accepted_derived": "P10", "parent": "ev-a4990483d29e", "unknown_derived_code": "E_EVIDENCE_UNKNOWN"}` |
| 工具响应的实际序列化及宿主接入 | `wire_serialization` | PASS — `{"value_keys": ["operation", "session_key", "submitted", "accepted", "rejected", "conflicts", "warnings", "evidence_registry", "store", "elapsed_ms"], "text_chars": 908, "image_blocks": 0, "accepted": [{"claim_id": "P01", "version": 1, "status": "established", "lifecycle": "active", "usable_as_premise": true}]}` |

## 4. Mechanism simulation (§7 final paragraph)

```
commit P01 → claim_get P01 → commit P02 with context_support=[P01]
→ claim_revise P01 retract → claim_get P02
```

Result: `{"p01": "P13", "p02": "P14", "revoke_invalidated": ["P14"], "p02_lifecycle": "needs_revalidation"}`

P02 is retained (not deleted, not rewritten), flagged `lifecycle: needs_revalidation` and
`usable_as_premise: false`, and a new claim that tries to depend on it is rejected with
`E_DEPENDENCY_NOT_USABLE`. This is exactly the required behaviour.

## 5. Additional deterministic evidence

### 5.1 Fail-closed evidence verification and session isolation

Second session query count `0`, commit code `E_EVIDENCE_REGISTRY_UNAVAILABLE`.
A session with no delivery journal of its own cannot verify evidence references, so the
commit is rejected instead of trusted. That is the required fail-closed direction.

### 5.2 Persistence and recovery

A fresh `ClaimStore` over the same journal replayed **18 events**, recovering **14 claims / 18 versions**, and still saw the invalidation state.

### 5.3 Host wire form

`claim_commit` returned structured keys `operation, session_key, submitted, accepted, rejected, conflicts, warnings, evidence_registry, store, elapsed_ms`; the rendered text block was 908 chars of JSON equal to the structured value; image blocks: 0.
Every later case asserts a structured `value`; the store's own test `responses are lossless JSON`
fails if any response contains `undefined`, `NaN` or `Infinity`, which is what the host rejects.

### 5.4 Preflight-only overhead (not the model's cost)

| tool | calls | ms | response chars |
|---|---|---|---|
| `claim_commit` | 19 | 41 | 19397 |
| `claim_dependencies` | 3 | 4 | 937 |
| `claim_get` | 4 | 8 | 6254 |
| `claim_query` | 5 | 19 | 4372 |
| `claim_revise` | 3 | 6 | 2174 |
| vision tools (video_open, delivery_request, observer_guide, evidence_crop, evidence_list) | 6 | 1983 | — |

Claim store journal: 17094 bytes for 14 claims / 18 versions.

These numbers describe the *engine*, not a model session: the probe drove the tools directly,
so they are an upper bound on tool latency and a lower bound on the context the model must spend
per call. The model-incurred overhead is measured separately in PERFORMANCE_BREAKDOWN.json.

## 6. What this preflight does not prove

* It does not prove any proposition is atomic, true or correctly scoped: structure passing is
  not semantic correctness, and no program decides atomicity here.
* It does not prove the B model will adopt the tool. That is measured by the real runs and
  reported separately; a non-adopted B run is a valid result, not an engineering failure.
* It cannot test the model's naming discipline: exact matching means the model's own alias
  variation can miss in `claim_query`, which is visible in the query trace rather than hidden.

## 7. Gate

`engineering_preflight_passed = True` and the runner refuses
to dispatch any paid observation unless this is true. No paid call was made before this gate
was green.
