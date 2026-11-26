# blur_synthetic：逐例结果

角色：same_space_synthetic_blur_stress。输入文件、hash与PTS见 `../../inputs.json`；固定原型见 `../../prototypes.json`；粗网格人工标签见 `../../frame_labels.json`。输出各分支不融合。

| 特征 | K | 正确支持/误归属/弃权 | 非原型时长弃权比例 | 视图候选数 | 主区间 |
|---|---:|---|---:|---:|---|
| gray | 1 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| gray | 3 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| hsv | 1 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| hsv | 3 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| sift | 1 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |
| sift | 3 | 0 / 0 / 0（分母0） | 100.00% | 0 | 负例：不评分真实场景边界 |

## 错误分析

同一固定画面经过模糊再恢复，A/B原型实为同一场景、相似/相同构图。各分支没有区间，both-strong歧义与低清晰度弃权均保留；不能把无变化输出记作识别完整。三帧是时间重复对照，不是强凑三个新视角。

同空间负例的人工作业标签为same_scene，没有杜撰A/B正确标签，因此表中明确A/B点分母为0，条件准确率为null。scene_change_decision各分支为unknown，物理空间身份没有被独立推断。视图候选都列出，以免用弃权遮住误报风险。

参数、预处理与读出均固定在 `../../protocol.json`，本例没有参数覆盖。每个分支包含frames.csv/JSON、intervals.json、evaluation.json、完整曲线与原型附近局部图、nearest_references图，以及源query/最近A/最近B图像路径。SIFT另有几何内点连线图及完整双向/比值匹配、内点比例、覆盖和失败原因。未复核样本没有人工真值。

### gray/K1

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 12, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 16, "low_sharpness_or_texture": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 1.0, "end": 5.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### gray/K3

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 12, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 16, "low_sharpness_or_texture": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 5.6}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### hsv/K1

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 12, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 16, "low_sharpness_or_texture": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 1.0, "end": 5.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### hsv/K3

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 12, "both_absolute_unsupported": 0}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 16, "low_sharpness_or_texture": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 5.6}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### sift/K1

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 10, "both_absolute_unsupported": 2}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 16, "low_sharpness_or_texture": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 1.0, "end": 5.0}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。

### sift/K3

全部候选：`[]`。

复核点标签分布：`{"A": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "B": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "transition": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "unknown": {"A": 0, "B": 0, "unknown": 0, "both_absolute_supported": 0, "both_absolute_unsupported": 0}, "same_scene": {"A": 0, "B": 0, "unknown": 12, "both_absolute_supported": 10, "both_absolute_unsupported": 2}}`。

非原型弃权原因：`{"both_groups_strong_no_unique_evidence": 16, "low_sharpness_or_texture": 9}`。

明确A/B误归属例子：`[]`。本例没发现的错误不代表未复核点正确。

时间结果：`{"view_candidate_count": 0, "all_view_candidates": [], "primary_selection": "first chronological, never selected by reference fit", "no_candidate_reason": "no_confirmed_A_run_followed_by_B_run", "scene_change_decision": "unknown", "physical_scene_claims": 0, "scene_identity_ability_validated": false, "positive_miss": false, "extra_view_intervals": 0, "negative_view_false_candidates_if_interpreted_as_scene_change": 0, "primary": null, "zero_feature_own_span": {"interval": {"start": 0.4, "end": 5.6}, "warning": "would itself be a false transition on this same-scene negative"}, "zero_feature_common_single_span": {"interval": {"start": 1.0, "end": 5.0}}, "negative_note": "A/B are different views or lighting states of one scene; abstaining semantic identity is not proof of correct negative recognition"}`。
