# VR-ENG-007 · 私有前景堆栈的等价中值

2026-12-11 00:41–05:41 UTC 窗口第 2 轮。归档起点为 VR-ENG-006 完成提交。仅测试冻结全局前景的时间中值允许原地分区这一项。预设验收要求为两组反向顺序的完整 D5 请求墙钟各降至少 5%，逐位和证据语义一致，并通过非空 D5 对照。CPU、RSS 与缓存成本单列。

[阶段归因](https://github.com/AporiFell/EvidenWeft-Archive/blob/b738f06f0439c0c4b4190a634a99ccc345b7d7a6/bm02/research/engineering/VR-ENG-006/REPORT.md)

## 唯一试验改动

VisuReach 冻结基线 `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe`、EvidenWeft `323df669bb806984e18c25b3a75756504d646491`、PrediLoom `9e212088c930bce2e02d24ef74dbc337ab0a0726`。两个臂均沿用 BM02-07 C 与 CP04 的计算语义。没有并入 EvidenWeft 的 ROI 候选。唯一源码变化是对 VisuReach 随包 `if16_research/nominate.py` 的全局 `foreground` 内现有中值传入 `overwrite_input=True`，保留中值轴、类型、半数索引、NaN 处理和后续阈值。 [锁与环境](../VR-ENG-006/provenance.json) · [冻结源码](https://github.com/AporiFell/dsh-visureach/blob/6466eebe6b618598b6e1a8c33a34f2d33ed62dbe/video_observer_offline060/vendor/P2_24/if16_research/nominate.py)

`warps` 中的颜色图和有效掩膜用于构建时域堆栈及约束，有效掩膜先由原数组计算，不进入中值堆栈。新建的 `np.stack` 数组拥有数据，与各输入数组无别名，只有中值调用消费它。后续只使用输出背景图 `bg`，组件、边缘、提名顺序与未知语义保持原算法。冻结 NumPy 2.5.5 中该选项使现有内部 `partition` 直接作用在这个工作数组上。未测具体内存流量，非末轴的中值仍可有内部临时工作区。

从各臂实际源码提取相同位置的表达式进行 46 个逐位用例验证。用例包含原始 float32、其他浮点和整数、奇偶邻域、少邻居、NaN 载荷、有符号零、无穷、次正规数、零输入与形状异常，两臂保留相同输出 dtype、形状、字节哈希、警告和错误。另在真实 `foreground` 入口比较 5 种路径，含真实配准、完全配准失败、邻居不足、混合配准和质量弃权。前景输出及其比较邻帧、状态摘要一致。 [逐位测试](results/numeric.json) · [前景控制](results/foreground-baseline.json)

## 完整产品测量

使用冻结 Linux `mcp_stdio.js` 和 VR-ENG-006 同一历史前缀驱动程序。原版 M08 的 SHA-256 为 `02ec5a0867074edfeca1fdf26059519f2f1e62edcc2ddcc0d09d817a80375799`。每臂新进程与冷应用缓存，系统页缓存自然，按基线→候选、候选→基线序列串行。R3 event 37 保持相同 D2 前置、8 个窗中冷前景和热运动、2,400 帧支撑。墙钟包括 MCP 请求和响应解析，CPU 取进程树 ticks 差，RSS 为约 50 ms 采样的进程树总和。I/O 差值和最终逻辑缓存字节均保留在原记录。采样 RSS 可漏短峰或累计共享页。本轮只测无剖析的完整产品配对，不以单独内核耗时代替。 [重放顺序与配对](run.sh)

首次设置时，M08 的符号链接被原入口的源路径准入检查拒绝。各臂将同 SHA 公开素材复制入独立允许目录后完成重放，拒绝记录未进入计时。 [设置诊断](diagnostics/replay-setup.json)
