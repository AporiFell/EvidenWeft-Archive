# 离线工具能力参考

冻结的 34 个插件工具。评价方使用的事实勘误仅纠正已核验职责。DSH 自带的 `exit_plan_mode` 和独立实时工具不属于本表。
每项列出工具存在理由、实际输入和返回、来源与邻近工具边界。完整签名和初始说明见 [原始 surface](original_surface.json)。执行例与依赖状态来自 [本轮实际宿主验收](engineering-retry/result.json)。

Round 6 预先生成双锚点计划。打开视频时，通用粗目录可能重用缓存，也可能重新构建。研究计划内具备计算根的部分是保存证据，是否已解码/交付的记录仍按会话区分。
与早期架构表的差异包括语义和文字依赖是可选的、自动化物理身份未实现、图中关系是投影、变化触发与多尺度变化树是两条已有路径。

## `observer_guide`

Look up original help, no source need Existing docs by tool or topic; no visual calculation Schema for required fields; AMR guide is in amr_query on the frozen baseline

输入字段 `tool`, `topic`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `tool`, `when`, `example`, `recovery`, `related`, `boundary`, `example_parameters`, `why`, `result_example`, `skip_when`。
[guide.js L6](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L6)

## `evidence_detail`

Use a complete same-source same-session vo- plus 64 hex saved result reference and an optional data path/pagination. Reads stored fields without calculating new comparisons. This is separate from an ev- media citation.

输入字段 `result_ref`, `path`, `cursor`, `page_size`。必需字段 `result_ref`。
本轮实际返回 `returned`，附件 0，字段 `result_ref`, `source_sha256`, `channel`, `path`, `entries`, `total`, `next_cursor`。
[guide.js L16](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L16) · [integration.js L138](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L138)

## `evidence_reference`

Resolve exact IDs to provenance type, scope and parent roots Original, derived, text, calculation and external have distinct boundaries claim_verify rereads eligible source citations; metadata inspection alone not semantic verification

输入字段 `ids`。必需字段 `ids`。
本轮实际返回 `returned`，附件 0，字段 `items`。
[guide.js L17](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L17) · [integration.js L148](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L148)

## `relation_figure2`

Inspect Figure 1 regions and measured Figure 2 image-plane relations at a sample Read prepared result where available; incremental requires original for uncatalogued PTS and can index new measurements Native ROIs and exact context PTS; projected closeness cannot show contact/3D topology

输入字段 `pts`, `incremental`, `context_pts`, `regions_native`。必需字段 `pts`。
本轮实际返回 `completed`，附件 0，字段 `status`, `index_layer`, `pts`, `seconds`, `time_base`, `frame_id`, `evidence_id`, `source_originals`, `summary`, `scope`, `nomination_observations`, `coordinates`, `result_ref`, `optional_related_evidence`。
[guide.js L18](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L18) · [integration.js L157](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L157)

## `change_triggers`

Retrieve bracket candidates and abstentions from change comparison Saved/current calculation refs plus trigger IDs; no images; brackets not events Pair trigger_result_ref and trigger_id from same list before recheck; not pause/resume timestamps

输入字段 `start`, `end`, `cursor`, `page_size`。必需字段 视模式而定，详见契约。
本轮实际返回 `completed`，附件 0，字段 `status`, `scope`, `candidate_count`, `supported_for_investigation`, `items`, `candidates`, `outside_catalogue`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`。
[guide.js L19](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L19) · [integration.js L183](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L183)

## `change_recheck`

Internally re-decodes real interior source samples, excluding observed outer trigger ticks, and runs the P2-17 feedback calculation. Returns local measurement/PTS and pagination only, zero attached images. Use delivery_request or source_resample separately for pictures.

输入字段 `trigger_result_ref`, `trigger_id`, `start`, `end`, `cursor`, `page_size`, `fps`。必需字段 `trigger_result_ref`, `trigger_id`, `start`, `end`, `fps`。
本轮实际返回 `completed`，附件 0，字段 `status`, `trigger_id`, `scope`, `recheck`, `actual_source_pts`, `next_cursor`, `eligible_sampled_frames`, `requested_range`, `requested_fps`, `result_ref`。
[guide.js L20](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L20) · [integration.js L189](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L189)

## `appearance_search`

Retrieve coarse direct correspondences from a known visual anchor PTS Searches candidate matches; broad image/background can dominate; new or cached comparisons, no images Does not identify objects, and a missed pair is support insufficiency; use local views to examine foreground

输入字段 `pts`, `start`, `end`, `cursor`, `page_size`。必需字段 `pts`。
本轮实际返回 `completed`，附件 0，字段 `status`, `scope`, `examined`, `verified_matches`, `items`, `comparisons`, `anchor`, `coordinates`, `all_verified_matches`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`。
[guide.js L21](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L21) · [integration.js L215](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L215)

## `evidence_search`

Find coarse nominations/evidence roots and indexed region/relation roles Read measured candidate metadata and analysis-pixel box; no original delivery Use evidence_routes for incremental/crops/records/text; don't send analysis coordinates as native

输入字段 `start`, `end`, `cursor`, `page_size`, `dimension`, `root`, `region`, `relationship`, `role`, `xywh_analysis`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `coordinates`, `metadata_only`, `result_ref`, `returned_in_full_result`, `scope`, `optional_related_evidence`。
[guide.js L22](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L22) · [integration.js L225](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L225)

## `evidence_graph`

Navigate stored direct map or shared-root links starting at exact catalog frame ID Edges preserve dependence; no transfer of physical identity For noncatalog exact PTS use evidence_routes; overlapping parents aren't independent support

输入字段 `frame_id`, `cursor`, `page_size`。必需字段 `frame_id`。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `anchor`, `metadata_only`, `scope`, `result_ref`, `returned_in_full_result`。
[guide.js L23](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L23) · [integration.js L242](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L242)

## `change_search`

Filter coarse D2–D5 local/relationship/view/ambiguity measurements Stored candidates/uncertainty, endpoints need direct originals D1/D6 invalid; change_triggers returns actionable result and trigger IDs

输入字段 `start`, `end`, `cursor`, `page_size`, `dimension`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `metadata_only`, `interpretation`, `result_ref`, `returned_in_full_result`, `scope`。
[guide.js L24](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L24) · [integration.js L272](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L272)

## `visual_compare`

Measure two exact originals for motion, similarity and photometric/registered change hypotheses New pair calculation/bound reference and optional full matches; applicability and residual matter For local isolated target use compare_object_views; global result not physical pose or object identity

输入字段 `pts_a`, `pts_b`, `include_matches`。必需字段 `pts_a`, `pts_b`。
本轮实际返回 `completed`，附件 0，字段 `channels`, `judgements`, `coordinate_space`, `unsupported_claims`, `provenance`, `root`, `source_sha256`, `original`, `status`, `result_ref`, `scope`。
[guide.js L25](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L25) · [integration.js L287](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L287)

## `semantic_search`

Relate natural-language query to coarse visual candidate views via optional CLIP Ranked suggestions with source refs; optional assets required, no new observable fact established A missed/relevant suggestion is not proof/absence/action/physical identity

输入字段 `start`, `end`, `cursor`, `page_size`, `query`。必需字段 `query`。
本轮实际返回 `dependency_missing`，附件 0，字段 `status`, `reason`, `result_ref`, `scope`。
[guide.js L26](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L26) · [integration.js L302](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L302)

## `frame_ocr`

Run/query OCR at an exact source sample for printed text Optional language/dependency, boxes/text clues with source scope; verify with received original/crop Different from embedded subtitle or ASR, missing OCR result isn't absence of visible text

输入字段 `pts`, `language`, `query`。必需字段 `pts`。
本轮实际返回 `completed`，附件 0，字段 `status`, `channel`, `engine`, `items`, `video_sha256`, `source_frame`, `png_sha256`, `metadata_only`, `result_ref`, `returned_in_full_result`, `scope`。
[guide.js L27](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L27) · [integration.js L317](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L317)

## `video_text_search`

Search timed subtitle or optional ASR source channels Track/segment provenance with time, no frame depiction proof; dependency can be missing frame_ocr for visual inscriptions; quoted text doesn't establish visual execution of action

输入字段 `start`, `end`, `cursor`, `page_size`, `channel`, `query`。必需字段 `channel`。
本轮实际返回 `unavailable`，附件 0，字段 `status`, `channel`, `reason`, `source_sha256`, `metadata_only`, `result_ref`, `track_ref`, `scope`。
[guide.js L28](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L28) · [integration.js L327](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L327)

## `observation_record`

Append, list, revise source-scoped statements and dependencies Immutable old revisions, reason/current supersedes/ids; explicit semantics come from observer Observation mutation not semantic adjudication; support exact receipts and keep unknowns

输入字段 `action`, `observation_id`, `supersedes_revision`, `content`, `kind`, `evidence_ids`, `claim_scope`, `reason`, `depends_on_revisions`, `cursor`, `page_size`。必需字段 `action`。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`, `scope`。
[guide.js L29](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L29) · [integration.js L337](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L337)

## `claim_verify`

Re-decode eligible cited original or crop parent to test media integrity Reports hashes/size/source, separates derived scope; pass evidence IDs or revision; can compute new decode Integrity is not proof the prose is true or a crop is an independent original

输入字段 `revision_id`, `evidence_ids`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `event`, `revision_id`, `items`, `source_integrity`, `semantic_support`, `video_sha256`, `at`, `result_ref`, `returned_in_full_result`, `scope`。
[guide.js L30](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L30) · [integration.js L377](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L377)

## `evidence_crop`

Expose localized pixels of previously delivered original via native box/scale Fresh derived attachment preserves original parent and box; not a new PTS/independent root Use delivered evidence_id not frame ID; cropping doesn't regain hidden detail or change source resolution

输入字段 `evidence_id`, `native_xywh`, `scale`, `reason`。必需字段 `evidence_id`, `native_xywh`, `reason`。
本轮实际返回 `returned`，附件 1，字段 `description`, `images`。
[guide.js L31](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L31) · [integration.js L432](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L432)

## `observation_dispute`

Register or inspect competing evidence against immutable revision Same-source counter evidence and reason for add; preserves earlier claims Does not revise or resolve automatically; follow with observation_record and observation_review if justified

输入字段 `revision_id`, `evidence_ids`, `reason`, `cursor`, `page_size`。必需字段 `revision_id`。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`, `scope`。
[guide.js L32](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L32) · [integration.js L467](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/integration.js#L467)

## `object_candidate`

Record/query multiple explicit local views or conflict hypotheses Source receipt at exact delivered PTS for add; distinct view-related IDs support queries and comparison Same class, pose or label doesn't establish same physical object; state_chain for source-stamped states

输入字段 `action`, `candidate_id`, `identity_id`, `label`, `view`, `evidence_ids`, `role`, `start`, `end`, `cursor`, `page_size`。必需字段 `action`。
本轮实际返回 `returned`，附件 0，字段 `event`, `video_sha256`, `task_id`, `candidate_id`, `observation_id`, `appearance_id`, `slot_id`, `context_id`, `instance_candidate_id`, `track_id`, `role`, `label`, `view`, `evidence_ids`, `physical_instance`, `at`, `scope`, `result_ref`。
[guide.js L33](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L33)

## `compare_object_views`

Compare local target and excluded context between known samples and references Direct supports candidate/prototypes or ROIs; A/B requires two distinct reference_a/reference_b plus samples; measured fit, residual, holdout and applicability Background fit does not determine object identity; luma MAD is mean, reprojection median in analysis pixels

输入字段 `mode`, `reference_a`, `reference_b`, `prototypes`, `candidate_id`, `reference_view_ids`, `samples`, `ab_comparison`。必需字段 `samples`。
本轮实际返回 `completed`，附件 0，字段 `status`, `mode`, `candidate_id`, `prototypes`, `source_sha256`, `source_originals`, `sample_count`, `rows`, `markers`, `measurement_definitions`, `scope`, `result_ref`。
[guide.js L34](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L34)

## `state_chain`

Read or append source-cited state/relationship hypotheses across time When adding visible state use received original at same PTS; carry candidate/identity/related or revision links and open gaps No automatic state recognition, interpolation, contact, or identity across occlusion

输入字段 `action`, `candidate_id`, `related_candidate_id`, `identity_id`, `relationship`, `phase`, `content`, `pts`, `root`, `evidence_ids`, `revision_ids`, `start`, `end`, `cursor`, `page_size`。必需字段 `action`。
本轮实际返回 `returned`，附件 0，字段 `event`, `state_id`, `video_sha256`, `task_id`, `candidate_id`, `identity_id`, `related_candidate_id`, `relationship`, `frame`, `phase`, `content`, `roots`, `evidence_ids`, `revision_ids`, `at`, `result_ref`, `scope`。
[guide.js L35](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L35)

## `observation_review`

Audit final claims vs records, provenance, stale revisions, unresolved conflicts, duplicates and declared detail Mechanical checks of IDs, declared fields, dependency/attribution; can read prior records Does not decide color or semantic contradiction from prose; original pixels and source scope needed

输入字段 `observation_id`, `revision_id`, `query`, `evidence_ids`, `omitted_observation_ids`, `start`, `end`, `cursor`, `page_size`, `final_claims`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `final_claim_checks`, `declared_omissions`, `unresolved_time_refs`, `scope`, `result_ref`, `returned_in_full_result`。
[guide.js L36](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L36)

## `evidence_routes`

Discover saved evidence across original, derived, region/relation, state or text/revision views Returns links and IDs, including validated range join with amr_node_id; comparison of nominations with two PTS Distinct times can be complementary; neighbors neither independent by default nor interchangeable

输入字段 `start`, `end`, `anchor_pts`, `hops`, `root`, `relation`, `query`, `candidate_id`, `revision_id`, `compare_to_pts`, `cursor`, `page_size`, `channel`, `amr_node_id`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `items`, `cursor`, `total`, `next_cursor`, `source_sha256`, `unavailable_result_refs`, `missing_endpoints`, `nomination_comparison`, `scope`, `result_ref`, `returned_in_full_result`, `optional_related_evidence`。
[guide.js L37](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L37)

## `video_open`

Bind authorized immutable source, obtain hash/clock/cache status Reuse when source-versioned cache valid; index if missing; no picture attachment Pass actual source path; a frame count doesn't mean received or understood

输入字段 `path`。必需字段 `path`。
本轮实际返回 `returned`，附件 0，字段 `video_sha256`, `duration_seconds`, `source_frames`, `sampled_frames`, `catalog_frames`, `width`, `height`, `time_base`, `reused_index`, `sampling`, `nominations_by_dimension`。
[guide.js L7](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L7) · [index.js L706](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L706)

## `catalog_search`

Select candidate coarse frame IDs or PTS by source time/role Read saved 5 FPS catalog; returns nomination/analysis indexes, never images With exact PTS use delivery_request; an omitted event can exist between samples

输入字段 `start`, `end`, `mode`, `dimension`, `cursor`, `page_size`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `resolved_range`, `clamped`, `matched`, `next_cursor`, `frames`, `source_version`, `note`。
[guide.js L9](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L9) · [index.js L810](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L810)

## `wave_query`

Read measurements/cues to narrow possible investigation time Source-time wave of region/relation token activity, saved brackets and omitted evidence caveats A cue is not a confirmed event, empty is not absence, no gate on source reads

输入字段 `start`, `end`, `signal`, `cursor`, `page_size`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `resolved_range`, `signal`, `matched`, `next_cursor`, `cues`, `unknown_intervals`, `note`。
[guide.js L10](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L10) · [index.js L916](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L916)

## `observation_goal`

Read or record current question without changing media Empty retrieves current purpose; a supplied goal updates it Use review for past notes; setting goal doesn't filter indexed physical truth

输入字段 `goal`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `goal`, `recorded`, `note`。
[guide.js L8](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L8) · [index.js L1042](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L1042)

## `observation_coverage`

Track sampled/nominated/actually delivered/unobserved geometry in time Navigation only; frame mode for receipt granularity, window describes gaps Does not measure attention, comprehension, value or required viewing quota

输入字段 `start`, `end`, `zoom`, `window_seconds`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `range`, `goal`, `scanned`, `nominated`, `watched`, `watched_detail`, `note`。
[guide.js L11](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L11) · [index.js L1135](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L1135)

## `evidence_list`

Look up exact original receipts already recorded in a source/time window Unique delivered original ledger indexes, not exhaustive directory/crops/semantic claims Use evidence_reference for receipt types/parents, evidence_routes for broader cross-layer links

输入字段 `start`, `end`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `total`, `listed`, `rows`, `note`。
[guide.js L14](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L14) · [index.js L1325](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L1325)

## `external_source`

Register declared scope of work performed elsewhere Records caller declaration with evidence reference; does not run its named tool No result or source validation inferred merely from tool name; record narrowly

输入字段 `tool`, `purpose`, `supports`。必需字段 `tool`, `purpose`, `supports`。
本轮实际返回 `returned`，附件 0，字段 `recorded`, `note`。
[guide.js L15](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L15) · [index.js L1379](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L1379)

## `delivery_request`

Receive specific exact originals from frame IDs or source-tick PTS Existing materialized image reused or missing exact frame decoded; receipt covers single sample source_resample generates interval addresses; no interpolation or nearest assumption for invalid exact PTS

输入字段 `frame_ids`, `pts`, `reason`。必需字段 `reason`。
本轮实际返回 `returned`，附件 1，字段 `delivered`, `envelope`, `images`。
[guide.js L12](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L12) · [index.js L1437](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L1437)

## `source_resample`

Select real addresses from a bounded interval at caller fps or count and deliver Cursor uses unchanged sampling arguments; decode or reuse, images and receipts; no invented times Use delivery_request for known PTS; missing history between samples stays unknown

输入字段 `start`, `end`, `count`, `fps`, `cursor`, `page_size`, `reason`。必需字段 `start`, `end`, `reason`。
本轮实际返回 `returned`，附件 4，字段 `delivered`, `envelope`, `images`。
[guide.js L13](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/guide.js#L13) · [index.js L1684](../../p1-transition/dacf_round5/release-fixed/installed/package/baseline/index.js#L1684)

## `amr_query`

Range call returns a paged list only. detail=wave, proof, or links requires node_id and accesses the node-specific result; guide does not require source. Queries attach no originals. Contextual wave/links can call their existing source tools.

输入字段 `start`, `end`, `cursor`, `page_size`, `node_id`, `detail`。必需字段 视模式而定，详见契约。
本轮实际返回 `returned`，附件 0，字段 `id`, `start`, `end`, `bounds_pts`, `kind`, `nomination_count`, `known_original_address_count`, `policy_hint`, `can_request_time_refinement`, `parent_id`, `children`, `physical_continuity`, `nominees`, `original_addresses`, `anchor_pts`, `time_base`, `unknown_interiors`, `native_roi`, `resolution_max_s`, `stops`, `refs`, `original_receipt_ids`, `derived_receipt_ids`, `proof`。
[persistent.mjs L102](../../p1-transition/dacf_round6/persistent.mjs#L102) · [研究执行入口](../dacf_round6/persistent.mjs)

## `amr_refine`

With source opened and a legal node, time delivers endpoints and an optional explicit real interior or nearest-to-midpoint frame, stores two children plus local measurements; space uses at least two legal source PTS and a native ROI, returns original attachments and an optional derived crop, stores ROI children. The current source patch tells which pictures were delivered; computations can report partial, never establish identity or hidden continuity.

输入字段 `node_id`, `mode`, `pts`, `native_xywh`, `crop_pts`, `reason`。必需字段 `node_id`, `mode`, `reason`。
本轮实际返回 `returned`，附件 3，字段 `summary`, `images`, `envelope`。
[persistent.mjs L125](../../p1-transition/dacf_round6/persistent.mjs#L125) · [研究执行入口](../dacf_round6/persistent.mjs)
