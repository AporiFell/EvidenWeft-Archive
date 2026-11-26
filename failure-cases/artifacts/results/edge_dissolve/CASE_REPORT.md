# edge_dissolve：通过

输入：`[local path]`。SHA256：`64d79740934c3a114725c6f5b31622c41b67f3f92ba96d553489c6383f4f88fc`。

生成条件：whole clip dissolves; no stable endpoint dwell。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：low-quality/missing-stable-anchor challenge: abstain。

分段：[0.000,2.000) uncertain/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：整段缺少稳定端点，返回unknown而非强行补造锚点。最后源帧及其持续时间仍留在区间与帧表中。

指标摘要（仅描述本例）：`{"active_link_count": 10, "median_raw_mad": 0.012622310779988766, "median_overlap_residual_mad": 0.012665730901062489, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[0.2]`；同池原V预算5的实际选帧 `[0.2, 0.6, 1.2, 1.4, 1.8]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
