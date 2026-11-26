# dissolve：通过

输入：`[local path]`。SHA256：`d67eb65db202ea208b7f09098ea53bd19adfd58f046e505aa6be1f951bdf45d5`。

生成条件：linear blend of two static textured views。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：gradual candidate covers blend, endpoint tolerance 0.4s。

分段：[0.000,2.000) stable/unknown; [2.000,4.000) transition/likely_edit; [4.000,6.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：静态端点的线性混合拟合误差低，锚点趋势成立。此例的混合机制与检测假设吻合，属于容易的合成正例；曝光反例表明该证据不足以可靠判定实际溶解。

指标摘要（仅描述本例）：`{"active_link_count": 10, "median_raw_mad": 0.012631230056285858, "median_overlap_residual_mad": 0.012670808471739292, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[2.2]`；同池原V预算5的实际选帧 `[2.2, 2.6, 3.0, 3.2, 4.0]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 2.95, 4.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
