# flash_failure：通过

输入：`[local path]`。SHA256：`8eb07e3e5319678883b87381151f42b4a9a32eaea825b73e5ad95fcb6395128f`。

生成条件：one-frame global light flash; deliberate false-edit challenge。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：lighting-only challenge: zero likely_edit intervals。

分段：[0.000,1.800) stable/unknown; [1.800,2.200) uncertain/unknown; [2.200,6.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：单帧闪光被5fps粗扫命中并返回uncertain，无likely_edit。反例名称保留以标识挑战用途，此轮该检查通过；错开采样相位的一帧闪光仍可能完全漏掉。

指标摘要（仅描述本例）：`{"active_link_count": 2, "median_raw_mad": 0.4714670479297638, "median_overlap_residual_mad": 0.4629029780626297, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[2.0]`；同池原V预算5的实际选帧 `[0.0, 0.2, 0.4, 2.0, 2.2]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 2.95, 4.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
