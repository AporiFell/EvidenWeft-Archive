# VisuReach 实验说明 · Round 7

The video has a map before you start watching. The prepared investigation plan and the coarse source index provide sample addresses and saved measurements. Opening binds the source and reuses the coarse cache, or builds it if needed. One sample may be nominated independently for several visual reasons. A separate later pass compares distinguishable earlier and later anchors and looks for gaps in measured-change coverage. Change-space spacing is per measurement channel and can differ from seconds. It gives possible time brackets and a tree of saved time and local-region work. The P2-17 trigger recheck is a separate way to investigate a comparison bracket. The catalogue finds source addresses, the wave and unviewed axis help navigate, Figure 1 describes regions, and Figure 2 measures projected relations. Saved result IDs let you inspect full fields and evidence roots. Node queries locate saved evidence, and optional node refinement returns real original samples and can add a derived crop and saved measurements. Automatic stopping never closes original access or a legal refinement. Read the exact source directly when you already know where to look. Local comparisons test image correspondence with stated applicability. Object candidates and state chains organize evidence across source times. Observation records, disputes and review preserve corrections, while citation verification checks the media. Images, derived crops, calculations and text leads have different scope. Unseen intervals, physical identity, contact and cause can remain unresolved. Choose tools, precision and stopping as the question warrants.

默认请求使用工具自身说明和参数解释。现有 `observer_guide` 可按需显示系统关系、例子、返回线索、恢复方法。工具名称、原参数校验、预测算法和原图权限沿用 Round 6。

## `observer_guide`

Look up the short observer map, a tool example or an optional topic. Useful if you need to distinguish prior analysis, new measurements and direct picture access. No frame or calculation is delivered. Optional example: observer_guide with tool="observer_guide".

适用与证据范围。Existing docs by tool or topic; no visual calculation

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use the listed name or topic; no open source is required.

调用示例 `observer_guide({"tool": "compare_object_views"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `tool`, `when`, `example`, `recovery`, `related`, `boundary`, `example_parameters`。

## `video_open`

Bind authorized immutable source, obtain hash/clock/cache status. Reuse when source-versioned cache valid; index if missing; no picture attachment. Pass actual source path; a frame count doesn't mean received or understood. Optional example: observer_guide with tool="video_open".

适用与证据范围。Reuse when source-versioned cache valid; index if missing; no picture attachment

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Check the path and decoder. If source bytes changed, open the source again.

调用示例 `video_open({"path": "$video"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `video_sha256`, `duration_seconds`, `source_frames`, `sampled_frames`, `catalog_frames`, `width`, `height`, `time_base`, `reused_index`, `sampling`, `nominations_by_dimension`。

## `observation_goal`

Read or record current question without changing media. Empty retrieves current purpose; a supplied goal updates it. Use review for past notes; setting goal doesn't filter indexed physical truth. Optional example: observer_guide with tool="observation_goal".

适用与证据范围。Empty retrieves current purpose; a supplied goal updates it

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。If enabled, record a concise goal before reading original images.

调用示例 `observation_goal({"goal": "Locate a visible state change and check its source timing."})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `goal`, `recorded`, `note`。

## `catalog_search`

Choose addresses from the coarse first-pass catalogue. Each of the independent nomination measurements can nominate this same sample; no label is a confirmed event. For actual pixels pass the selected frame ID or exact tick to delivery_request. Optional example: observer_guide with tool="catalog_search".

适用与证据范围。Read saved 5 FPS catalog; returns nomination/analysis indexes, never images

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Seconds are range inputs. Pass an actual frame ID or integer PTS to the delivery tool.

调用示例 `catalog_search({"start": 0, "end": 8, "mode": "earliest", "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `resolved_range`, `clamped`, `matched`, `next_cursor`, `frames`, `source_version`, `note`。

## `delivery_request`

Receive specific exact originals from frame IDs or source-tick PTS. Existing materialized image reused or missing exact frame decoded; receipt covers single sample. source_resample generates interval addresses; no interpolation or nearest assumption for invalid exact PTS. Optional example: observer_guide with tool="delivery_request".

适用与证据范围。Existing materialized image reused or missing exact frame decoded; receipt covers single sample

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。PTS are source ticks, not seconds. For a time interval use source_resample.

调用示例 `delivery_request({"pts": ["$p0", "$p1"], "reason": "Inspect the selected source views."})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `delivered`, `envelope`, `images`。

## `source_resample`

Select real addresses from a bounded interval at caller fps or count and deliver. Cursor uses unchanged sampling arguments; decode or reuse, images and receipts; no invented times. Use delivery_request for known PTS; missing history between samples stays unknown. Optional example: observer_guide with tool="source_resample".

适用与证据范围。Cursor uses unchanged sampling arguments; decode or reuse, images and receipts; no invented times

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Choose fps or count. Continue next_cursor with unchanged range and sampling fields.

调用示例 `source_resample({"start": 1, "end": 1.5, "fps": 24, "page_size": 4, "reason": "Read local original frames to compare their order."})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `delivered`, `envelope`, `images`。

## `wave_query`

Read measurements/cues to narrow possible investigation time. Source-time wave of region/relation token activity, saved brackets and omitted evidence caveats. A cue is not a confirmed event, empty is not absence, no gate on source reads. Optional example: observer_guide with tool="wave_query".

适用与证据范围。Source-time wave of region/relation token activity, saved brackets and omitted evidence caveats

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use one of the listed signals. A missing cue does not exclude a change.

调用示例 `wave_query({"start": 0, "end": 12, "signal": "all", "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `resolved_range`, `signal`, `matched`, `next_cursor`, `cues`, `unknown_intervals`, `note`。

## `observation_coverage`

Track sampled/nominated/actually delivered/unobserved geometry in time. Navigation only; frame mode for receipt granularity, window describes gaps. Does not measure attention, comprehension, value or required viewing quota. Optional example: observer_guide with tool="observation_coverage".

适用与证据范围。Navigation only; frame mode for receipt granularity, window describes gaps

可跳过的情况。If a sharp delivered original and its ID already answer the question, finish with that citation.

恢复方式。Use zoom=frames to inspect exact receipts rather than interval summaries.

调用示例 `observation_coverage({"zoom": "windows", "start": 0, "end": 10})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `range`, `goal`, `scanned`, `nominated`, `watched`, `watched_detail`, `note`。

## `change_search`

Filter coarse D2–D5 local/relationship/view/ambiguity measurements. Stored candidates/uncertainty, endpoints need direct originals. D1/D6 invalid; change_triggers returns actionable result and trigger IDs. Optional example: observer_guide with tool="change_search".

适用与证据范围。Stored candidates/uncertainty, endpoints need direct originals

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use D2 through D5. Read the original comparison endpoints or reread another span.

调用示例 `change_search({"dimension": "D2", "start": 0, "end": 18, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `metadata_only`, `interpretation`, `result_ref`, `returned_in_full_result`, `scope`。

## `change_triggers`

Retrieve bracket candidates and abstentions from change comparison. Saved/current calculation refs plus trigger IDs; no images; brackets not events. Pair trigger_result_ref and trigger_id from same list before recheck; not pause/resume timestamps. Optional example: observer_guide with tool="change_triggers".

适用与证据范围。Saved/current calculation refs plus trigger IDs; no images; brackets not events

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use the full result_ref and the trigger_id on the chosen item. Empty results can be investigated directly.

调用示例 `change_triggers({"start": 0, "end": 18, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `scope`, `candidate_count`, `supported_for_investigation`, `items`, `candidates`, `outside_catalogue`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`。

## `change_recheck`

Run a new P2-17 calculation on actual interior samples tied to a saved trigger. Pass the original trigger reference and its item ID, range and fps. Returns measured outputs and eligible sample counts without image attachments. Use source_resample or delivery_request to see originals. Optional example: observer_guide with tool="change_recheck".

适用与证据范围。Internally re-decodes real interior source samples, excluding observed outer trigger ticks, and runs the P2-17 feedback calculation. Returns local measurement/PTS and pagination only, zero attached images. Use delivery_request or source_resample separately for pictures.

可跳过的情况。If you only need to see an interval and already know its seconds, source_resample avoids trigger-specific computation.

恢复方式。Use one trigger and a positive interval. Match the two IDs to the same saved result.

调用示例 `change_recheck({"trigger_result_ref": "$triggers", "trigger_id": "$trigger", "start": "$change_start", "end": "$change_end", "fps": 24, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `trigger_id`, `scope`, `recheck`, `actual_source_pts`, `next_cursor`, `eligible_sampled_frames`, `requested_range`, `requested_fps`, `result_ref`。

## `amr_query`

Reuse the separate dual-anchor investigation tree without rereading video when the branch or local comparison already exists. Query by time to get node IDs, then use one ID with detail=proof, wave, or links. For example amr_query({node_id:"source",detail:"links"}) joins saved source evidence. No image attachment. Scoped automatic stop still permits legal read or refinement.

适用与证据范围。Range call returns a paged list only. detail=wave, proof, or links requires node_id and accesses the node-specific result; guide does not require source. Queries attach no originals. Contextual wave/links can call their existing source tools.

可跳过的情况。When the exact PTS and question are already known, request the original or use the existing receipt without a tree lookup.

恢复方式。Query the legal range for a node ID before asking about a missing node. Omit node_id for a range list.

调用示例 `amr_query({"node_id": "source", "detail": "links"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `id`, `bounds_pts`, `links`, `refs`。

## `amr_refine`

Take real samples to investigate an unresolved gap in an existing branch, including branches where the automatic policy stopped. Time delivers native endpoint and interior samples and records two children. Space uses actual node PTS and a native box, delivers originals and can return a separately cited crop. For a known time and only a picture use delivery_request or source_resample. Measurements, hierarchy and delivery do not prove physical continuity.

适用与证据范围。With source opened and a legal node, time delivers endpoints and an optional explicit real interior or nearest-to-midpoint frame, stores two children plus local measurements; space uses at least two legal source PTS and a native ROI, returns original attachments and an optional derived crop, stores ROI children. The current source patch tells which pictures were delivered; computations can report partial, never establish identity or hidden continuity.

可跳过的情况。A direct original or derived crop is sufficient when the only unresolved question is a tiny printed mark at one already known PTS.

恢复方式。Use exact node ticks, not seconds. For invalid ROI check native size. For a node without a valid interior, use a wider parent or direct source access.

调用示例 `amr_refine({"node_id": "source", "mode": "time", "reason": "Determine whether measured divergence is concentrated in one half before requesting more samples."})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `summary`, `images`, `envelope`。

## `evidence_search`

Find coarse nominations/evidence roots and indexed region/relation roles. Read measured candidate metadata and analysis-pixel box; no original delivery. Use evidence_routes for incremental/crops/records/text; don't send analysis coordinates as native. Optional example: observer_guide with tool="evidence_search".

适用与证据范围。Read measured candidate metadata and analysis-pixel box; no original delivery

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。For boxes here use analysis pixels; for native object crops use original pixels.

调用示例 `evidence_search({"dimension": "D3", "start": 0, "end": 18, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `coordinates`, `metadata_only`, `result_ref`, `returned_in_full_result`, `scope`。

## `evidence_graph`

Navigate stored direct map or shared-root links starting at exact catalog frame ID. Edges preserve dependence; no transfer of physical identity. For noncatalog exact PTS use evidence_routes; overlapping parents aren't independent support. Optional example: observer_guide with tool="evidence_graph".

适用与证据范围。Edges preserve dependence; no transfer of physical identity

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use a full catalogue frame ID. For a reread-only PTS, use evidence_routes with anchor_pts.

调用示例 `evidence_graph({"frame_id": "$catalog_id", "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `anchor`, `metadata_only`, `scope`, `result_ref`, `returned_in_full_result`。

## `evidence_routes`

Discover saved evidence across original, derived, region/relation, state or text/revision views. Returns links and IDs, including validated range join with amr_node_id; comparison of nominations with two PTS. Distinct times can be complementary; neighbors neither independent by default nor interchangeable. Optional example: observer_guide with tool="evidence_routes".

适用与证据范围。Returns links and IDs, including validated range join with amr_node_id; comparison of nominations with two PTS

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Choose two different indexed or delivered PTS for a nomination comparison. Omit compare_to_pts for graph hops. Filter by candidate_id or revision_id where present; use result_ref for details.

调用示例 `evidence_routes({"anchor_pts": "$reread_pts", "compare_to_pts": "$p0", "start": 0, "end": 18, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `source_sha256`, `unavailable_result_refs`, `missing_endpoints`, `nomination_comparison`, `scope`, `result_ref`, `returned_in_full_result`。

## `relation_figure2`

Get measured image-plane regions and projected relations, or add a local measurement at a received original PTS. Catalogue rasters can be compared without delivering original images. Use the incremental path for a received native ROI; the output cannot establish contact or distance in physical space. Optional example: observer_guide with tool="relation_figure2".

适用与证据范围。Read prepared result where available; incremental requires original for uncatalogued PTS and can index new measurements

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。For a new PTS read the original first; context_pts are exact ticks, regions are native x,y,width,height.

调用示例 `relation_figure2({"pts": "$reread_pts", "incremental": true, "context_pts": ["$p0", "$p1"], "regions_native": ["$region"]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `index_layer`, `pts`, `seconds`, `time_base`, `frame_id`, `evidence_id`, `source_originals`, `summary`, `scope`, `nomination_observations`, `coordinates`, `result_ref`。

## `visual_compare`

Measure two exact originals for motion, similarity and photometric/registered change hypotheses. New pair calculation/bound reference and optional full matches; applicability and residual matter. For local isolated target use compare_object_views; global result not physical pose or object identity. Optional example: observer_guide with tool="visual_compare".

适用与证据范围。New pair calculation/bound reference and optional full matches; applicability and residual matter

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Pass two different exact original PTS; evidence_detail exposes full coordinates.

调用示例 `visual_compare({"pts_a": "$p0", "pts_b": "$p1"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `channels`, `judgements`, `coordinate_space`, `unsupported_claims`, `provenance`, `root`, `source_sha256`, `original`, `status`, `result_ref`, `scope`。

## `evidence_detail`

Read the full saved calculation when the summary omits coordinates or diagnostics. Use its vo- result_ref and a field path. Start with an empty path if unknown. Reusing fields does not rerun the computation or produce an original image. Optional example: observer_guide with tool="evidence_detail".

适用与证据范围。Use a complete same-source same-session vo- plus 64 hex saved result reference and an optional data path/pagination. Reads stored fields without calculating new comparisons. This is separate from an ev- media citation.

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use the complete vo- result_ref from the current source/session. Start with path=[] if lost.

调用示例 `evidence_detail({"result_ref": "$pair", "path": ["channels", "sift", "inlier_pairs"], "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `result_ref`, `source_sha256`, `channel`, `path`, `entries`, `total`, `next_cursor`。

## `appearance_search`

Retrieve coarse direct correspondences from a known visual anchor PTS. Searches candidate matches; broad image/background can dominate; new or cached comparisons, no images. Does not identify objects, and a missed pair is support insufficiency; use local views to examine foreground. Optional example: observer_guide with tool="appearance_search".

适用与证据范围。Searches candidate matches; broad image/background can dominate; new or cached comparisons, no images

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Pick a known PTS. If fixed background dominates, compare smaller actual object regions.

调用示例 `appearance_search({"pts": "$p0", "start": 0, "end": 18, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `scope`, `examined`, `verified_matches`, `items`, `comparisons`, `anchor`, `coordinates`, `all_verified_matches`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`。

## `object_candidate`

Record/query multiple explicit local views or conflict hypotheses. Source receipt at exact delivered PTS for add; distinct view-related IDs support queries and comparison. Same class, pose or label doesn't establish same physical object; state_chain for source-stamped states. Optional example: observer_guide with tool="object_candidate".

适用与证据范围。Source receipt at exact delivered PTS for add; distinct view-related IDs support queries and comparison

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。A candidate view needs a delivered original at the same PTS. List by candidate_id or any saved view identity ID.

调用示例 `object_candidate({"action": "add", "label": "selected local marker", "role": "prototype", "view": {"pts": "$p0", "native_xywh": "$region"}, "evidence_ids": ["$ev0"]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `event`, `video_sha256`, `task_id`, `candidate_id`, `observation_id`, `appearance_id`, `slot_id`, `context_id`, `instance_candidate_id`, `track_id`, `role`, `label`, `view`, `evidence_ids`, `physical_instance`, `at`, `scope`, `result_ref`。

## `compare_object_views`

Compare local target and excluded context between known samples and references. Direct supports candidate/prototypes or ROIs; A/B requires two distinct reference_a/reference_b plus samples; measured fit, residual, holdout and applicability. Background fit does not determine object identity; luma MAD is mean, reprojection median in analysis pixels. Optional example: observer_guide with tool="compare_object_views".

适用与证据范围。Direct supports candidate/prototypes or ROIs; A/B requires two distinct reference_a/reference_b plus samples; measured fit, residual, holdout and applicability

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。MISSING_AB_REFERENCES means add both reference fields. DUPLICATE_AB_REFERENCES means change one reference, or use direct mode.

调用示例 `compare_object_views({"mode": "ab", "reference_a": {"pts": "$p0", "native_xywh": "$region"}, "reference_b": {"pts": "$p1", "native_xywh": "$region"}, "samples": [{"pts": "$reread_pts", "native_xywh": "$region"}]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `mode`, `candidate_id`, `prototypes`, `source_sha256`, `source_originals`, `sample_count`, `rows`, `markers`, `measurement_definitions`, `scope`, `result_ref`。

## `state_chain`

Read or append source-cited state/relationship hypotheses across time. When adding visible state use received original at same PTS; carry candidate/identity/related or revision links and open gaps. No automatic state recognition, interpolation, contact, or identity across occlusion. Optional example: observer_guide with tool="state_chain".

适用与证据范围。When adding visible state use received original at same PTS; carry candidate/identity/related or revision links and open gaps

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Adding a visible state requires an original at that PTS. Use identity_id only for its recorded exact view.

调用示例 `state_chain({"action": "add", "candidate_id": "$candidate", "identity_id": "$view_id", "phase": "initial", "pts": "$p0", "content": "Source-stamped initial view.", "evidence_ids": ["$ev0"], "revision_ids": ["$revision"]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `event`, `state_id`, `video_sha256`, `task_id`, `candidate_id`, `identity_id`, `related_candidate_id`, `relationship`, `frame`, `phase`, `content`, `roots`, `evidence_ids`, `revision_ids`, `at`, `result_ref`, `scope`。

## `evidence_crop`

Expose localized pixels of previously delivered original via native box/scale. Fresh derived attachment preserves original parent and box; not a new PTS/independent root. Use delivered evidence_id not frame ID; cropping doesn't regain hidden detail or change source resolution. Optional example: observer_guide with tool="evidence_crop".

适用与证据范围。Fresh derived attachment preserves original parent and box; not a new PTS/independent root

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use the full original ID and an in-bounds native rectangle. Reduce payload by narrowing the rectangle.

调用示例 `evidence_crop({"evidence_id": "$ev0", "native_xywh": "$region", "scale": 2, "reason": "Inspect local visible structure."})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `description`, `images`。

## `evidence_list`

Look up exact original receipts already recorded in a source/time window. Unique delivered original ledger indexes, not exhaustive directory/crops/semantic claims. Use evidence_reference for receipt types/parents, evidence_routes for broader cross-layer links. Optional example: observer_guide with tool="evidence_list".

适用与证据范围。Unique delivered original ledger indexes, not exhaustive directory/crops/semantic claims

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。If absent, request the original and use its returned evidence ID.

调用示例 `evidence_list({"start": 0, "end": 8})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `total`, `listed`, `rows`, `note`。

## `evidence_reference`

Resolve exact IDs to provenance type, scope and parent roots. Original, derived, text, calculation and external have distinct boundaries. claim_verify rereads eligible source citations; metadata inspection alone not semantic verification. Optional example: observer_guide with tool="evidence_reference".

适用与证据范围。Original, derived, text, calculation and external have distinct boundaries

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use exact same-source IDs. For a crop, follow parent_evidence_id to the original.

调用示例 `evidence_reference({"ids": ["$ev0", "$crop"]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`。

## `external_source`

Register declared scope of work performed elsewhere. Records caller declaration with evidence reference; does not run its named tool. No result or source validation inferred merely from tool name; record narrowly. Optional example: observer_guide with tool="external_source".

适用与证据范围。Records caller declaration with evidence reference; does not run its named tool

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Supply all three strings and describe the claim scope narrowly.

调用示例 `external_source({"tool": "ffprobe", "purpose": "Check the container time base", "supports": "Container metadata only"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `recorded`, `note`。

## `frame_ocr`

Run/query OCR at an exact source sample for printed text. Optional language/dependency, boxes/text clues with source scope; verify with received original/crop. Different from embedded subtitle or ASR, missing OCR result isn't absence of visible text. Optional example: observer_guide with tool="frame_ocr".

适用与证据范围。Optional language/dependency, boxes/text clues with source scope; verify with received original/crop

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use one exact frame PTS. OCR dependencies or language packs may be unavailable.

调用示例 `frame_ocr({"pts": "$p0"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `channel`, `engine`, `items`, `video_sha256`, `source_frame`, `png_sha256`, `metadata_only`, `result_ref`, `returned_in_full_result`, `scope`。

## `semantic_search`

Relate natural-language query to coarse visual candidate views via optional CLIP. Ranked suggestions with source refs; optional assets required, no new observable fact established. A missed/relevant suggestion is not proof/absence/action/physical identity. Optional example: observer_guide with tool="semantic_search".

适用与证据范围。Ranked suggestions with source refs; optional assets required, no new observable fact established

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。If assets are unavailable, find visual candidates another way and read originals.

调用示例 `semantic_search({"query": "colored marker on a dark surface", "start": 0, "end": 1, "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `channel`, `model_asset_signature`, `query`, `items`, `total_scored`, `all_scores`, `compared_regions`, `next_cursor`, `scope`, `source_sha256`, `result_ref`, `returned_in_full_result`。

## `video_text_search`

Search timed subtitle or optional ASR source channels. Track/segment provenance with time, no frame depiction proof; dependency can be missing. frame_ocr for visual inscriptions; quoted text doesn't establish visual execution of action. Optional example: observer_guide with tool="video_text_search".

适用与证据范围。Track/segment provenance with time, no frame depiction proof; dependency can be missing

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Choose subtitle or asr. If missing, a track status is still separate from visible text.

调用示例 `video_text_search({"channel": "subtitle", "start": 0, "end": 8})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `status`, `channel`, `stream`, `items`, `source_time_offset`, `model_sha256`, `scope`, `cursor`, `total`, `next_cursor`, `unfiltered_items`, `source_sha256`, `metadata_only`, `result_ref`, `track_ref`, `returned_in_full_result`。

## `observation_record`

Append, list, revise source-scoped statements and dependencies. Immutable old revisions, reason/current supersedes/ids; explicit semantics come from observer. Observation mutation not semantic adjudication; support exact receipts and keep unknowns. Optional example: observer_guide with tool="observation_record".

适用与证据范围。Immutable old revisions, reason/current supersedes/ids; explicit semantics come from observer

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。A revise call needs observation_id, current supersedes_revision, and a reason. Use same-source evidence.

调用示例 `observation_record({"action": "list", "page_size": 4})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`, `scope`。

## `observation_dispute`

Register or inspect competing evidence against immutable revision. Same-source counter evidence and reason for add; preserves earlier claims. Does not revise or resolve automatically; follow with observation_record and observation_review if justified. Optional example: observer_guide with tool="observation_dispute".

适用与证据范围。Same-source counter evidence and reason for add; preserves earlier claims

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。To add a dispute provide a reason and at least one same-source counter-evidence ID.

调用示例 `observation_dispute({"revision_id": "$revision"})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `result_ref`, `returned_in_full_result`, `scope`。

## `observation_review`

Audit final claims vs records, provenance, stale revisions, unresolved conflicts, duplicates and declared detail. Mechanical checks of IDs, declared fields, dependency/attribution; can read prior records. Does not decide color or semantic contradiction from prose; original pixels and source scope needed. Optional example: observer_guide with tool="observation_review".

适用与证据范围。Mechanical checks of IDs, declared fields, dependency/attribution; can read prior records

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Use exact IDs. You can list omissions explicitly; literal omissions or scope flags are not semantic judgments.

调用示例 `observation_review({"final_claims": [{"content": "A local visible marker.", "kind": "direct", "evidence_ids": ["$ev0"], "revision_ids": ["$revision"], "stated_details": ["marker"]}]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `items`, `cursor`, `total`, `next_cursor`, `final_claim_checks`, `declared_omissions`, `unresolved_time_refs`, `scope`, `result_ref`, `returned_in_full_result`。

## `claim_verify`

Re-decode eligible cited original or crop parent to test media integrity. Reports hashes/size/source, separates derived scope; pass evidence IDs or revision; can compute new decode. Integrity is not proof the prose is true or a crop is an independent original. Optional example: observer_guide with tool="claim_verify".

适用与证据范围。Reports hashes/size/source, separates derived scope; pass evidence IDs or revision; can compute new decode

可跳过的情况。Skip when the current source evidence already answers the question or use the narrower related operation.

恢复方式。Pass an original or crop ID, or a revision with citations. Use evidence_reference to inspect mixed types.

调用示例 `claim_verify({"evidence_ids": ["$ev0"]})`。示例中的 `$` 值用同一来源上游返回值替换。

验证回执字段为 `event`, `revision_id`, `items`, `source_integrity`, `semantic_support`, `video_sha256`, `at`, `result_ref`, `returned_in_full_result`, `scope`。
