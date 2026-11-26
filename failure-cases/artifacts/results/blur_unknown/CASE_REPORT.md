# blur_unknown：通过

输入：`[local path]`。SHA256：`fef7156a4fb81f5fc6071d0178e6d53be2bf57956da70331112fe8c6eb4b8aa2`。

生成条件：gradual blur plateau; preserve timestamps and abstain。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：low-quality/missing-stable-anchor challenge: abstain。

分段：[0.000,2.000) stable/unknown; [2.000,4.000) uncertain/unknown; [4.000,6.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：首轮全图Laplacian被底部清晰水印抬高，模糊过程产生两处误报。改为中心80%区域的清晰度，并保留全图值作诊断，此轮返回一个uncertain/unknown区间；该修改受此开发用例启发，字幕位于中心等情况仍未知。

指标摘要（仅描述本例）：`{"active_link_count": 8, "median_raw_mad": 0.016006230376660824, "median_overlap_residual_mad": 0.01603896403685212, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[2.2]`；同池原V预算5的实际选帧 `[2.2, 2.4, 2.6, 3.8, 4.0]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 2.95, 4.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
