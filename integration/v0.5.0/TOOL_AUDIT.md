# 0.5.0 工具契约、说明和示例验收

启用观察目的工具时，0.4.0 的 31 个离线工具全部保留，0.5.0 新增 observer_guide 后共 32 个。独立实时端有四个读工具，共用帮助入口。总览随打开视频的回复提供，详情按需查询。

安装版实际注册表与示例参数逐项核对。动态 PTS 与 ID 从真实输入取得。完整说明、恢复建议、schema、实际参数和返回字段见 JSON。
[逐项契约](tool_schemas.json) · [离线全工具执行](guide-acceptance-oOMqUZ/result.json) · [实时验收](live_acceptance/result.json)

| 工具 | 端 | 适用问题 | schema 必填 | 联用入口 | 示例回执 |
|---|---|---|---|---|---|
| observer_guide | 离线 | Understand the whole system or a particular tool before unfamiliar work. | 可选，按模式 | video_open | completed |
| evidence_detail | 离线 | Get saved full calculation data when a compact result omits coordinates or comparisons. | result_ref | observation_review | completed |
| evidence_reference | 离线 | Clarify original, derived, text, computed or external citation type and supported scope. | ids | claim_verify | completed |
| relation_figure2 | 离线 | Measure Figure 1 region information and Figure 2 2D relationships at a nominated or reread PTS. | pts | evidence_routes | completed |
| change_triggers | 离线 | Find P2-17 candidate brackets and abstentions for a local investigation. | 可选，按模式 | change_recheck | completed |
| change_recheck | 离线 | Compare new source samples around a measured trigger at caller-chosen density. | trigger_result_ref, trigger_id, start, end, fps | source_resample | completed |
| appearance_search | 离线 | Search for direct 2D correspondences to an anchor across the coarse catalogue. | pts | compare_object_views | completed |
| evidence_search | 离线 | Find nominated roots, regions, dimension roles or measurement relations in a range. | 可选，按模式 | evidence_graph | completed |
| evidence_graph | 离线 | Follow direct comparison and common evidence-root links from a catalogue frame. | frame_id | evidence_routes | completed |
| change_search | 离线 | Screen local change, relation, view-shift or ambiguity candidates by dimension. | 可选，按模式 | visual_compare | completed |
| visual_compare | 离线 | Compare two originals for concurrent hypotheses: phase, SIFT, photometry and registered residual. | pts_a, pts_b | compare_object_views | completed |
| semantic_search | 离线 | Retrieve local CLIP suggestions from text when optional assets are configured. | query | delivery_request | completed |
| frame_ocr | 离线 | Read small printed labels at a particular original PTS; use a crop for visual validation. | pts | evidence_crop | completed |
| video_text_search | 离线 | Search embedded subtitle or optional ASR tracks by source time and text. | channel | evidence_routes | completed |
| observation_record | 离线 | Create, list or revise a typed observation; append revisions when a claim changes. | action | observation_review | completed |
| claim_verify | 离线 | Independently re-decode original citations to check source, dimensions and pixels. | 可选，按模式 | observation_review | completed |
| evidence_crop | 离线 | Magnify a native rectangle inside an already delivered original to check localized details. | evidence_id, native_xywh, reason | evidence_reference | completed |
| observation_dispute | 离线 | Read or register competing evidence for a particular immutable observation revision. | revision_id | observation_review | completed |
| object_candidate | 离线 | Save source-stamped views, recurrence hypotheses or conflicting evidence under a local candidate. | action | compare_object_views | completed |
| compare_object_views | 离线 | Use direct mode to compare object ROIs. Use A/B only with distinct reference_a and reference_b views, plus separate samples. | samples | object_candidate | completed |
| state_chain | 离线 | Record or find source-cited states and relations across a candidate history. | action | evidence_routes | completed |
| observation_review | 离线 | Check a draft for stale revisions, open disputes, duplicated source roots and citation scopes. | 可选，按模式 | claim_verify | completed |
| evidence_routes | 离线 | Find accumulated catalogue, reread, relation, state, text and computed evidence on the source timeline. | 可选，按模式 | relation_figure2 | completed |
| video_open | 离线 | Bind a local source and construct or resume its source-versioned catalogue. | path | catalog_search | completed |
| catalog_search | 离线 | Find real coarse frame IDs and PTS, then narrow by dimension, time or page. | 可选，按模式 | delivery_request | completed |
| wave_query | 离线 | Look for discrete changes or candidate gaps to decide where to inspect. | 可选，按模式 | source_resample | completed |
| observation_goal | 离线 | Name the evidence question or read the active purpose with empty arguments. | 可选，按模式 | source_resample | completed |
| observation_coverage | 离线 | Distinguish sampled, nominated and actually delivered time for a question. | 可选，按模式 | evidence_list | completed |
| evidence_list | 离线 | Recover IDs of actual original receipts before making a citation. | 可选，按模式 | claim_verify | completed |
| external_source | 离线 | Preserve a declared measurement from another tool when it matters to a claim. | tool, purpose, supports | evidence_reference | completed |
| delivery_request | 离线 | Inspect specific original frames when you already have exact PTS or known frame IDs. | reason | evidence_crop | completed |
| source_resample | 离线 | Reread the source at your chosen precision when coarse timing or coverage is insufficient. | start, end, reason | relation_figure2 | completed |
| live_status | 实时 | Inspect committed watermark, time base, and explicit gaps in an independent stream. | 可选，按模式 | live_catalog | passed |
| live_catalog | 实时 | Search already committed native image receipts by time and page. | 可选，按模式 | live_read | passed |
| live_wave | 实时 | Inspect incremental brightness, edge density and adjacent received-frame differences. | 可选，按模式 | live_catalog | passed |
| live_read | 实时 | Read exact committed native frames, or choose an interval and density independently. | 可选，按模式 | live_status | passed |

## ID 与证据范围

- frame_id 是索引位置。ev- 指同一视频和会话真正交付的完整原图。derived- 保存父原图、ROI、倍率和派生哈希。vo- 是同源会话完整计算结果；ext- 是自报外部来源；live- 指流 ID 和已提交 PTS。
- 原图、裁切、OCR、关系图和局部测量可能共享底层源根。候选六类 ID 都能查询该视图；不传播物理实体或跨帧同一性。
- 工程故意仅给 A/B 工具 samples，返回 MISSING_AB_REFERENCES，随后提供独立 A/B 参照和待核样本成功。旧 ordered prototypes 形式仍兼容。
- evidence_search 与 evidence_graph 保留冻结库入口。evidence_routes 加入会话增量证据。observation_review 检查草稿和依赖，claim_verify 复核原图像素。
