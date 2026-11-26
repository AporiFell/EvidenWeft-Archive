# P3-10 最高推理档复跑

2026-11-21。观察会话使用 `deepseek-account/deepseek-flash` 与 `reasoningEffort=max`。评审会话维持上一轮的关闭推理条件。对照仍用同一批真实历史送达原图、同序、同问题、同提示词，B 阶段使用同一图库和工具上限。每条回复的短文格式要求保留。

## 推理设置与输出上限

本机 SDK 的账户适配器与 Messages 传输支持 `off / low / high / max`。运行记录保存了 `initialize` 的请求设置与非空推理事件计数。可见答复从模型最终文本提取，未把推理中的文字计为答案。

| 运行条件 | 固定图会话结果 |
|---|---|
| max，原 1,800 token | 16 次尝试都达到 token 上限，没有可用完整答复 |
| max，8,192 token | 16 次尝试中 15 次达到 token 上限，1 次 SDK 等待超时，没有完成会话 |
| max，32,768 token | 9 次尝试，8 次完成。G3 带依据第二条首次达到上限，同设置重试成功 |

1,800 和 8,192 的失败均留档。完成复跑必须提高 SDK 总输出上限，SDK 计数包含推理。32,768 组的单轮宿主接收等待上限设为 600 秒，保持两阶段模型轮数和工具调用上限。关闭推理时，先前固定图有效会话的最高单轮 SDK 输出量为 1,518，低于原 1,800 上限。效果差异仍按开发对照解释，推理设置和技术输出上限同时改变。 [本次锁定协议](protocol_lock.json) · [1,800 日志](../stage_a.log) · [8,192 日志](../recovered_8192/stage_a.log) · [正式复跑日志](stage_a.log) · [尝试与输入审计](replay_comparison.json)

## A 同图同序

8 条有效会话完成。图、时间表和两轮提示对关闭推理基线逐字、逐附件哈希比较。G3 保留 10 张，短机械臂保留 11 张。仍由每片两个方法名隐藏的评审会话核对原图，两条评审采用前一轮的相同设置、顺序相反。结构化答复格式仍可见。 [同图回执](A/manifest.json) · [双评](review/manifest.json) · [原图裁定](fixed_source_review.json)

| 可见结果 | 关闭推理 | 最高档 |
|---|---:|---:|
| G3 正确区分右、未见样本、左，且最终无方位或时点冲突 | 0/4 | 3/4 |
| 短 G2 明确指出 6.924 或 7.124 秒可见间隙 | 0/4 | 0/4 |
| A0 有效整数 PTS 的最终事实 | 22/23 | 22/23 |
| A1 最终带有效 PTS、描述与依据字段的事实 | 20/20 | 18/18 |
| 两个格式合计 SDK 输出 token（8 条完成会话） | 13,757 | 164,701 |

两条普通格式 G3 和一条带依据 G3 完整保住了三种观察。另一条带依据会话把 4.766667 秒（PTS 2860）的未见图说成左侧有小物件。最高档在这组同图样本中改善明显，证据字段齐全仍可能描述错像素。 [G3 冻结图](fixed_input/g3/input.json) · [错误会话](A/g3/A1_1/attempt_1/result.json)

短 G2 两条普通格式都把夹持延到至少 6.924 秒。一条带依据会话改到 7.324 秒正确识别分离，但仍把 7.124 秒判断为不确定。另一条却在 6.324 秒（PTS 189720）报告清楚间隙，其原图的指尖和球轮廓仍重叠。真实 6.924、7.124 秒的清晰间隙见原像素裁切图。精确释放动作或受力机制仍不能从这些离散帧确认。 [原像素对照](short_original_crop_check.png) · [最高档短片裁定](fixed_source_review.json)

固定图有效会话的 SDK 输出用量约为关闭推理的 12 倍，包含推理。A0 为 48,192 token，A1 为 116,509 token。A1 两轮字段结构完整为 36/36，关闭推理时为 34/41。该计数衡量可追溯性，原图正确性由上表的逐图裁定评估。

## B 自主查图与原视频回读

4 条会话全部完成。G3 的两条最高档会话都描述了右侧可见、中间送达样本未见、左侧可见，并把绕杯路径和物体身份连续性留为未知。普通格式通过一次原片窗口核对 4.8–5.267 秒中的多个未见样本。带依据格式用 11 张缓存原图完成，4.4、4.6 秒在右，4.8、5.0、5.2 秒未见，5.4、5.5 秒在左。关闭推理时，普通格式漏掉早期右侧；带依据格式在最终叙述保留了与自己证据冲突的 4.8 秒右侧描述。 [最高档逐会话裁定](live_source_review.json) · [关闭推理裁定](../../if19_research_20261121/source_adjudication.json)

短 G2 的普通格式回读两个原片窗口后，证据表正确指出 7.124 秒（PTS 213720）夹爪与盘中球已经分离。最终叙述概括了取放过程，省略了这一精确时刻。关闭推理的普通格式提前把 5.924 秒描述成球已在盘中。最高档带依据格式仅报告 10.124 秒的分离，仍漏掉早期分离。其回读窗口在 4.324–5.924 秒。离散样本无法确认球何时首次脱离夹爪。 [原像素对照](short_original_crop_check.png) · [自主查图送达审计](B/transport_and_source_audit.json)

| 两片合计指标 | B0 关闭推理 | B0 最高档 | B1 关闭推理 | B1 最高档 |
|---|---:|---:|---:|---:|
| 工具调用 | 17 | 15 | 19 | 11 |
| 各会话去重送达帧数之和 | 26 | 44 | 39 | 28 |
| 成功原片窗口 | 1 | 3 | 3 | 1 |
| 最终事实中 PTS 有效 | 3/3 | 13/13 | 5/6 | 9/9 |
| SDK 输出 token | 5,134 | 41,416 | 8,839 | 39,596 |

送达审计逐调用核对 79 个 PTS 记录，包含跨调用重复，及 4 个真实原片窗口。3 次检索因分页参数错误收到工具报错，均继续完成。结构审计仍发现过程性回答引用未送达或映射错误的 PTS。自主查图两种格式合计输出用量约为关闭推理的 5.8 倍，工具调用从 36 次减少到 26 次。两片各格式只有一次有效自主会话，查图路径和结论均可能随重跑变化。 [结构审计](structural_audit.json) · [输入、用量及失败尝试](replay_comparison.json)

## 验证与结论

- G3 由固定图 0/4 提升到 3/4，并在两条自主查图会话正确保留了三段观察。短机械臂的早期分离在固定图仍为 0/4，自主查图仅一条在证据表给出正确时点。当前样本支持开发复验，其他视频和更稳定的整体提升仍未知。
- 12 条观察会话和 4 条评审会话完成。原 1,800 和 8,192 上限的失败、正式固定图首条超限尝试均保留。输出用量表统计完成会话，完整尝试成本见逐条运行记录。SDK token 包含推理，未据此换算金额。
- 历史复核覆盖 44,630 个文件及 25 个外部源与说明卡引用，哈希未变。现有 136 项回归测试通过。 [历史哈希检查](../history_verification.json) · [回归日志](../regression.log) · [历史关闭推理报告](../../if19_research_20261121/CP_IF18_VISUAL_EVIDENCE_REPORT.md)

## 复现

在 `[local path]` 的 PowerShell 中运行。此命令使用一个新输出目录，观察和评审会产生新的线上调用。已完成的会话、旧对照路径和各工件哈希见本轮清单。

```powershell
$p310Output = 'if19_max_reproduction/run'
.venv/Scripts/python.exe -B -m if19_research_max.replay --phase prepare --out $p310Output --max-tokens 32768
.venv/Scripts/python.exe -B -m if19_research_max.replay --phase A --out $p310Output --max-tokens 32768
.venv/Scripts/python.exe -B -m if19_research_max.replay --phase review --out $p310Output --max-tokens 32768
.venv/Scripts/python.exe -B -m if19_research_max.replay --phase B --out $p310Output --max-tokens 32768
.venv/Scripts/python.exe -B -m if18_research.verify --out (Join-Path $p310Output 'B')
.venv/Scripts/python.exe -B -m if19_research_max.replay --phase audit --out $p310Output --max-tokens 32768
.venv/Scripts/python.exe -B -m if19_research_max.compare --out $p310Output
```

[运行清单](run_manifest.json) · [正式评审日志](review.log) · [正式自主查图日志](stage_b.log)
