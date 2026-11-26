# exposure_synthetic：逐例结果

角色：same_space_synthetic_lighting_stress。输入文件、hash与PTS见 `../../inputs.json`；固定原型见 `../../prototypes.json`；粗网格人工标签见 `../../frame_labels.json`。输出各分支不融合。

| 特征 | K | 正确支持/误归属/弃权 | 非原型时长弃权比例 | 视图候选数 | 主区间 |
|---|---:|---|---:|---:|---|
| gray | 1 | 0 / 0 / 0（分母0） | 8.33% | 1 | 负例：不评分真实场景边界 |
| gray | 3 | 0 / 0 / 0（分母0） | 8.33% | 1 | 负例：不评分真实场景边界 |
| hsv | 1 | 0 / 0 / 0（分母0） | 12.50% | 1 | 负例：不评分真实场景边界 |
| hsv | 3 | 0 / 0 / 0（分母0） | 12.50% | 1 | 负例：不评分真实场景边界 |
| sift | 1 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| sift | 3 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |

## 错误分析

同一固定画面的亮度变化仍触发灰度与HSV单/多原型视图候选。此轮没有混入P1.2亮度补偿，故这是独立特征探针的明确失败；SIFT此例无候选不等于真实曝光已解决。K3参考为同机位不同时间重复画面，不声称有多视角覆盖。

同空间负例的人工作业标签为same_scene，没有杜撰A/B正确标签，因此表中明确A/B点分母为0，条件准确率为null。scene_change_decision各分支为unknown，物理空间身份没有被独立推断。视图候选都列出，以免用弃权遮住误报风险。

参数、预处理与读出均固定在 `../../protocol.json`，本例没有参数覆盖。每个分支包含frames.csv/JSON、intervals.json、evaluation.json、完整曲线与原型附近局部图、nearest_references图，以及源query/最近A/最近B图像路径。SIFT另有几何内点连线图及完整双向/比值匹配、内点比例、覆盖和失败原因。未复核样本没有人工真值。

### gray/K1

全部候选：`[{"start": 2.6, "end": 3.2, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [16, 17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 5, "B": 6, "unknown": 1, "both_absolute_supported": 2, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 11, "relative_margin_ambiguous": 2, "supported_relative_B_view_evidence": 12}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 2.6, "end": 3.2, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [16, 17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 1.0, "end": 5.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### gray/K3

全部候选：`[{"start": 2.6, "end": 3.2, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [16, 17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 5, "B": 6, "unknown": 1, "both_absolute_supported": 2, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 11, "relative_margin_ambiguous": 2, "supported_relative_B_view_evidence": 12}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 2.6, "end": 3.2, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [16, 17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 5.6}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### hsv/K1

全部候选：`[{"start": 2.6, "end": 3.4, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 5, "B": 5, "unknown": 2, "both_absolute_supported": 2, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 11, "relative_margin_ambiguous": 3, "supported_relative_B_view_evidence": 11}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 2.6, "end": 3.4, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 1.0, "end": 5.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### hsv/K3

全部候选：`[{"start": 2.6, "end": 3.4, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 5, "B": 5, "unknown": 2, "both_absolute_supported": 2, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 11, "relative_margin_ambiguous": 3, "supported_relative_B_view_evidence": 11}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 2.6, "end": 3.4, "left_evidence_samples": [0, 1, 3, 4, 6, 7, 9, 10, 11, 12, 13], "right_evidence_samples": [17, 18, 19, 20, 21, 23, 24, 26, 27, 29, 30], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 5.6}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### sift/K1

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 12, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 25}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 1.0, "end": 5.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### sift/K3

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 12, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 25}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 5.6}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。
