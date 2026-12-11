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

## 验收结果

**NEGATIVE_RESULT。** 两组完整 D5 请求都未达到预设的 5% 降幅，经济性方向随顺序改变。所有比较沿用同样的候选计算、缓存和原图合同。

| 实际执行顺序 | D5 工具墙钟，基线 → 试验 | D5 进程树 CPU，秒 | D5 采样峰值 RSS，MiB | 完整前缀墙钟，秒 |
|---|---:|---:|---:|---:|
| 基线 → 试验 | 53.470 → 51.559 s（降 3.57%） | 53.66 → 51.73 | 874.4 → 902.1 | 77.99 → 74.54 |
| 试验 → 基线 | 51.815 → 58.153 s（升 12.23%） | 52.05 → 58.41 | 867.1 → 869.5 | 74.69 → 84.43 |

8 个冷前景窗的原生计时合计分别为 51.56 → 49.64 秒和 50.25 → 56.13 秒。相邻运动均命中，也无新增的分析解码栅格。两组实测逻辑缓存完全相同，前景 840,088 B、相邻运动 471,795 B、分析 pak 414,720,000 B、D5 提名 16 B。系统 `rchar/wchar` 总量基本一致，实际 `read_bytes/write_bytes` 有波动。试验臂峰值 RSS 两组分别增约 27.7 MiB 与 2.4 MiB，小样本不足以将波动归因于 NumPy 分配。已通过阈值的实验为 0/2，不能用第一组的单次改善支持产品提速。 [前后对照及资源](results/summary.json)

M08 的四臂均完成同样的 2,400 帧支撑和 D5 零提名。全目录、返回页、未知边界、20 张原帧的 PTS、原生 PNG 与传输哈希逐项一致。独立 FFmpeg 解码对上述 20 帧的 RGB 核验一致，历史重放的两个旧会话证据恢复错误保持原样。

独立非空控制使用冻结公开素材 M03 `bm01_occluded_swap.mp4`。开算前 D5 显式未计算，两臂提出相同的 11 个候选，从 9000 至 19000 PTS。完整目录、正反时间排序、可见间隙的角色及替代解释、支持域和未知说明均相同。进一步通过真实入口交付首尾提名帧，9000/19000 PTS、原生 PNG、独立 RGB 和传输 SHA-256 都一致，重新查询的已交付证据语义也一致。该控制用于语义验收，未用于性能门槛。 [M03 来源](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm01/corpus/TASK_MANIFEST.public.json) · [基线](results/fixture-baseline.json) · [试验](results/fixture-candidate.json)

隔离试验在云端 VisuReach 独立分支 `research/vr-eng-007-median` 的本地提交 `64ed695c0fa32b601ec1def9d16f2d9e59403384`，树对象为 `2cb109de53f38d1511c69f4c5fa68dfd178ed74c`。由于未达门槛，这个试验提交未推送为产品候选。EWA 的复验脚本从冻结提交重建同树并检查树哈希。真实 Windows DSH 与 Agent 的行为、时延、成本仍属未知。若后续另行授权，一个可独立验证的方向是先在代表性数据上测量时轴布局及等价变换的带宽影响，再抉择是否值得做完整产品试验。本轮不启动该工作。

## 复验

在独立 Linux 工作目录执行，`ARCHIVE` 指向当前归档检出，依赖 Git、Node、Python、FFmpeg 和 ffprobe。脚本从公开 SHA 获取产品和原素材，验证试验树，运行所有数值、性能与 M03 语义对照。

```bash
study="$ARCHIVE/bm02/research/engineering/VR-ENG-007"
bash "$study/run.sh" "$ARCHIVE" "$PWD/out"
python3 -B "$study/verify.py" "$PWD/out"
```
