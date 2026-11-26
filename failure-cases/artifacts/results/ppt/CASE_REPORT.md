# ppt：通过

输入：`[local path]`。SHA256：`81d2157b217b8f381298e3c3472b73297c6d8e5b2c89dca81adc1289ef26b3cb`。

生成条件：fixed slide 36 seconds, one small bullet appears; coverage chunks permitted。来源：deterministic synthetic; development fixtures, not held-out accuracy test。

验收条件：stable coverage chunks <=30s, no edit/uncertain split。

分段：[0.000,30.000) stable/unknown; [30.000,36.000) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：36秒低变化内容被分为[0,30)、[30,36)两个stable覆盖块，30秒不是镜头边界。16秒新增小圆点在局部候选阈值下漏检（local_event_count=0），因此只通过稳定性验收，不代表PPT信息采样完整。

指标摘要（仅描述本例）：`{"active_link_count": 0, "median_raw_mad": null, "median_overlap_residual_mad": null, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[16.0, 0.2, 4.4, 8.6, 20.2, 24.4, 28.6, 32.8]`；同池原V预算5的实际选帧 `[0.0, 4.2, 8.4, 16.0, 20.2]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`[0.95, 6.95, 16.95, 22.95, 28.95]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
