# pan：通过

输入：`[local path]`。SHA256：`42f9aa8bc91fb4b6a69195d72bf79b3475c11637dbbee7f1d91fcd4e0aaa19bd`。

生成条件：one plane horizontal crop, 120 pixels over 2 seconds。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：continuous_motion detected and zero likely_edit intervals。

分段：[0.000,2.000) stable/unknown; [2.000,4.000) transition/continuous_motion; [4.000,6.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：相邻配准后有效重叠残差低，先于编辑判断输出 continuous_motion。仅支持单平面平移连续性；没有语义场景结论，也没有虚拟全景累计。

指标摘要（仅描述本例）：`{"active_link_count": 10, "median_raw_mad": 0.08322137594223022, "median_overlap_residual_mad": 0.001591560896486044, "motion_supported_links": 10}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[4.0]`；同池原V预算5的实际选帧 `[3.2, 3.4, 3.6, 3.8, 4.0]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 2.95, 4.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
