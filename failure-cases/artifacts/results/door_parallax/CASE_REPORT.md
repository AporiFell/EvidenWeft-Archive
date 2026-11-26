# door_parallax：通过

输入：`[local path]`。SHA256：`64fd34a3150f964a6d1cfaed1b4ef7b511b0f4d3f69a1b86f37c6a8860ee43c6`。

生成条件：proxy: two independently moving depth planes, occluding door posts; not real walking。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：parallax proxy can abstain; zero likely_edit intervals。

分段：[0.000,2.000) stable/unknown; [2.000,4.000) uncertain/unknown; [4.000,6.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：两个深度平面的运动不服从同一平移，残差及混合误差不满足可信编辑条件，返回 uncertain/unknown。只是带遮挡柱的两层几何代理，未验证真实手持穿门视频。

指标摘要（仅描述本例）：`{"active_link_count": 10, "median_raw_mad": 0.07527400925755501, "median_overlap_residual_mad": 0.06293072924017906, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[2.2]`；同池原V预算5的实际选帧 `[2.2, 2.4, 2.6, 3.2, 3.4]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 2.95, 4.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
