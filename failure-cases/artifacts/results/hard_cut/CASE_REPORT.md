# hard_cut：通过

输入：`[local path]`。SHA256：`1f25c7432ff4802a991efad8a0077316b23a2d942981d1385246d9e3d0066402`。

生成条件：abrupt texture A -> independent B at t=3。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：likely_edit interval covers 3s and width <= 0.6s。

分段：[0.000,2.800) stable/unknown; [2.800,3.000) transition/likely_edit; [3.000,6.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：首轮 hard_cut_mad=0.14 高于实测 raw MAD=0.126338，候选已定位但返回 unknown。开发校准为0.10后变成 likely_edit；baseline 无改动。该用例参与调参，不能算留出集验证。区间为切换的采样括界，右支持帧 PTS=3.0在半开区间右端，不表示3.0这一帧未保留。

指标摘要（仅描述本例）：`{"active_link_count": 1, "median_raw_mad": 0.12633845210075378, "median_overlap_residual_mad": 0.12742343544960022, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[3.0]`；同池原V预算5的实际选帧 `[0.0, 0.2, 0.4, 0.6, 3.0]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 2.95, 4.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
