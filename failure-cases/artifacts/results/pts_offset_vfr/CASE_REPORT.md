# pts_offset_vfr：通过

输入：`[local path]`。SHA256：`b318ef6945e162f011a8f149dffe556654da2e735737275a722dcce1ac3dfab5`。

生成条件：source PTS starts at 3s, alternating 50/75ms gaps。来源：timestamp stress transform of hard_cut。

验收条件：source start 3s retained, sampled gap durations nonuniform。

分段：[3.000,6.425) stable/unknown; [6.425,6.625) transition/likely_edit; [6.625,9.975) stable/unknown。

参数完整记录于 `parameters.json`；本例没有单独参数覆盖。输入读取频率5fps，尺寸320像素宽，最后源帧额外保留。

失败／限制／错误例子：36张粗扫帧逐张与独立全帧解码像素比较，source_frame与ffprobe pts_time对应均通过。起点3秒、非均匀采样间隔、末帧持续时间被保留。该检查只验证此视频的时间对应，不覆盖所有容器/编解码器；原始VFR baseline的名义标签未当作已校正PTS。

指标摘要（仅描述本例）：`{"active_link_count": 1, "median_raw_mad": 0.12633845210075378, "median_overlap_residual_mad": 0.12742343544960022, "motion_supported_links": 0}`。

局部事件候选数：0。这些候选没有语义标签。

对照：同池原V变化峰 `[6.6]`；同池原V预算5的实际选帧 `[3.0, 3.225, 3.4, 3.625, 6.6]`；原配置原抽帧V预算5的实际选帧（可审计时显示源时间）`source PTS未解算；nominal=[0.0, 2.0, 4.0]`。不足5张时保留原函数行为。

核查文件：`intervals.json`（源帧、锚点、质量、趋势、全部邻帧指标）、`evaluation.json`（生成真值与检查结果）、`diagnostics.png`、`metrics.csv`、`anchors.csv`、`contact_sheet.png`、`baseline_v.json`、`baseline_v_native_rate.json`、`native_v_pool/`。真值只由测试器读取，检测器不读取。
