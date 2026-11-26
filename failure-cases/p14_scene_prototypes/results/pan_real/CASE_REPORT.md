# pan_real：逐例结果

角色：same_space_real_pan_negative_known_clip。输入文件、hash与PTS见 `../../inputs.json`；固定原型见 `../../prototypes.json`；粗网格人工标签见 `../../frame_labels.json`。输出各分支不融合。

| 特征 | K | 正确支持/误归属/弃权 | 非原型时长弃权比例 | 视图候选数 | 主区间 |
|---|---:|---|---:|---:|---|
| gray | 1 | 0 / 0 / 0（分母0） | 84.09% | 0 | 负例：不评分真实场景边界 |
| gray | 3 | 0 / 0 / 0（分母0） | 54.55% | 1 | 负例：不评分真实场景边界 |
| hsv | 1 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| hsv | 3 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| sift | 1 | 0 / 0 / 0（分母0） | 15.91% | 1 | 负例：不评分真实场景边界 |
| sift | 3 | 0 / 0 / 0（分母0） | 20.45% | 1 | 负例：不评分真实场景边界 |

## 错误分析

这是原先已见的真实花田平摇，不是独立后验视频。Gray/K3、SIFT/K1和K3均产生视图候选；若直接把它们解释为换场景，会误报。HSV未产生候选，但大量both-strong/ambiguous弃权，不能说已识别同一物理空间。

同空间负例的人工作业标签为same_scene，没有杜撰A/B正确标签，因此表中明确A/B点分母为0，条件准确率为null。scene_change_decision各分支为unknown，物理空间身份没有被独立推断。视图候选都列出，以免用弃权遮住误报风险。

参数、预处理与读出均固定在 `../../protocol.json`，本例没有参数覆盖。每个分支包含frames.csv/JSON、intervals.json、evaluation.json、完整曲线与原型附近局部图、nearest_references图，以及源query/最近A/最近B图像路径。SIFT另有几何内点连线图及完整双向/比值匹配、内点比例、覆盖和失败原因。未复核样本没有人工真值。

### gray/K1

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 3, "unknown": 19, "both_absolute_supported": 11, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"relative_margin_ambiguous": 38, "supported_relative_B_view_evidence": 7}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 2.0, "end": 8.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 2.0, "end": 8.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### gray/K3

全部候选：`[{"start": 1.4, "end": 6.6, "left_evidence_samples": [0, 1, 3, 4, 5, 7], "right_evidence_samples": [33, 34, 36, 37, 38, 39, 41, 42, 43, 44, 46, 47, 48, 49, 50], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 2, "B": 8, "unknown": 12, "both_absolute_supported": 16, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 6, "relative_margin_ambiguous": 24, "supported_relative_B_view_evidence": 15}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 1.4, "end": 6.6, "left_evidence_samples": [0, 1, 3, 4, 5, 7], "right_evidence_samples": [33, 34, 36, 37, 38, 39, 41, 42, 43, 44, 46, 47, 48, 49, 50], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 9.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 2.0, "end": 8.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### hsv/K1

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 22, "both_absolute_supported": 22, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 45}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 2.0, "end": 8.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 2.0, "end": 8.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### hsv/K3

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 22, "both_absolute_supported": 22, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 45}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 9.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 2.0, "end": 8.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### sift/K1

全部候选：`[{"start": 3.6, "end": 5.2, "left_evidence_samples": [0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18], "right_evidence_samples": [26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 41, 42, 43, 44, 46, 47, 48, 49, 50], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 7, "B": 12, "unknown": 3, "both_absolute_supported": 4, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 16, "relative_margin_ambiguous": 7, "supported_relative_B_view_evidence": 22}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 3.6, "end": 5.2, "left_evidence_samples": [0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18], "right_evidence_samples": [26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 41, 42, 43, 44, 46, 47, 48, 49, 50], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 2.0, "end": 8.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 2.0, "end": 8.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### sift/K3

全部候选：`[{"start": 2.8, "end": 5.2, "left_evidence_samples": [0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 14], "right_evidence_samples": [26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 41, 42, 43, 44, 46, 47, 48, 49, 50], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 5, "B": 12, "unknown": 5, "both_absolute_supported": 6, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"supported_relative_A_view_evidence": 13, "supported_relative_B_view_evidence": 23, "relative_margin_ambiguous": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 1, "all_view_candidates": [{"start": 2.8, "end": 5.2, "left_evidence_samples": [0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 14], "right_evidence_samples": [26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38, 39, 41, 42, 43, 44, 46, 47, 48, 49, 50], "kind": "view_transition_candidate", "scene_change_decision": "unknown"}], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": null, "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 1, "negative_view_false_candidates_if_interpreted_as_scene_change": 1, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 9.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 2.0, "end": 8.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。
