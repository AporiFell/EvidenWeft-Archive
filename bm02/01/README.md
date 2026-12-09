# BM02-01 · 完整视觉观察产品重复实验（M01_static_board 第一批）

本目录是 **BM02-01** 的可复现实验包：3 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = **27 场真实 Agent 观察**。

- **批次范围**：`M01_static_board`（`bm01_static_board.mp4`，1280×720 / 25 fps / 600 帧 / 24.0 s）
- **任务**：`T01_static_readout`、`T02_corner_indicator`、`T12_m01_open_observation`
- **产品**：**C** = VisuReach（VisuReach + EvidenWeft + PrediLoom）；**P1** = dsh-video-storyboard 0.8.3；**P2** = watch-skill 1.4.3（纯视觉隔离边界内）
- **观察模型**：`deepseek-account / deepseek-flash`，`reasoningEffort=max`，`maxTokens=32768`（27 场完全一致）
- **结果**：27/27 自然完成，26/27 干净零错误，累计代理费用 **CNY 7.3247**

## 快速导航

| 文件 | 内容 |
|---|---|
| [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md) | 冻结的实验协议（在任何正式结果之前写定） |
| [EXPERIMENT_LOCK.json](EXPERIMENT_LOCK.json) | 版本、路由、隔离与统计口径锁 |
| [PLUGIN_ISOLATION_REPORT.md](PLUGIN_ISOLATION_REPORT.md) | 插件隔离机制与 9/9 零付费预检证据 |
| [RUN_INDEX.json](RUN_INDEX.json) | 27 场运行索引与断点恢复状态 |
| [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md) | 全部 27 场结果与七维汇总 |
| [REPEATED_TRIAL_ANALYSIS.md](REPEATED_TRIAL_ANALYSIS.md) | 三轮重复分析、帕累托前沿与曲线 |
| [PARETO_FRONTIERS.json](PARETO_FRONTIERS.json) | S / Z / CZ 三套前沿与逐任务聚合 |
| [RESEARCH_STATE.json](RESEARCH_STATE.json) | 研究状态、发现、限制与下一批前置条件 |
| [evaluations/](evaluations/) | 评分、曲线、行为与隔离预检的原始 JSON |
| [observations/](observations/) | 去标识化的 27 场收据与 raw→public 哈希映射 |
| [tools/](tools/) | 实验运行器、隔离 profile 组装器、评估器与分析脚本 |

## 隔离要点

每一场实验 = 一个全新操作系统进程 = 一个新会话 = 一个被测产品。

- 宿主支持 `agentPreset` 字段（`dsh-tool-subagent 0.2.2-rc.1`），但本会话没有委派工具，
  且 Agent Teams 成员继承队长 preset 而非按成员指定。因此把「一个 preset = 一份挂哪些插件」
  的语义下沉到**进程级 composition**：每场的 Cordis patch 只插入该产品的插件行，
  另外两个产品的行在 composed tree 里根本不存在。隔离在构造上成立。
- 24 个通用能力（shell / fs / web / subagent / skill / goal / plan / MCP resources / 遥测）按行 id 显式禁用。
- **P2 纯视觉**：watch-skill 原生 39 个 MCP 工具中，23 个可执行外部命令、读写文件、发 HTTP、
  探测宿主或启动浏览器捕获。包装器在 MCP 注册前剔除这 23 个，只保留 16 个录像视觉工具；
  **不修改 watch-skill 源码**。`verify_contract` 等不在工具清单中，不是"被拒绝"而是"不存在"。
- 9/9 零付费预检通过，`paid_model_requests = 0`，零通用工具泄漏、零跨产品工具泄漏。

详见 [PLUGIN_ISOLATION_REPORT.md](PLUGIN_ISOLATION_REPORT.md)。

## 复现

```bash
# 零付费隔离预检（9 个场景，不发送任何模型请求）
python tools/bm02_runner.py --preflight

# 查看运行索引
python tools/bm02_runner.py --status

# 正式运行（需要 --run-approved；本包归档时已完成，勿重跑同一 run id）
python tools/bm02_runner.py --run-approved --max-runs 9 --cap-cny 18.0

# 评估 → 曲线 → 行为 → 汇总 → 报告
python tools/bm02_evaluate.py
python tools/bm02_curves.py
python tools/bm02_behaviour.py
python tools/bm02_analyze.py
python tools/bm02_report.py
```

## 数据完整性

- 27 场全部保留，**未删除任何极端值，未因某轮不理想而补跑覆盖**。
- 一次运行尝试（`T01_static_readout__P1__R1` attempt 1）因运行器完成判定缺陷被操作者中断，
  收到 20 次工具调用与 17 张图片但零助手输出，因此**没有观察结果**。
  该尝试完整保留在本地 `invalidated_runs/` 并记录于 `RUN_INDEX.json`，
  **不计入任何统计**；随后以全新进程重跑同一 run id。
- 唯一未达干净完成的正式运行是 `T12_m01_open_observation__P2__R1`：
  watch-skill 反复返回同一帧（6 个附件仅 1 个唯一图像），导致遗漏 8–12 s 状态区间。
  归因为**产品自身失败**，原值保留，不补跑。

## 限制

- n = 3 / 单元。**不做显著性声明。**
- 仅 1 个视频、3 个任务；BM02 的八类观察需求尚未覆盖全。
- 27 场中 15 场只有终点回答，按协议 AUBT/AUBC 记 `unavailable`，
  不以最终答案反推虚构的理解过程。
- 费用是按互斥 token 分项与固定单价计算的**代理费用**，不是服务方账单。

## 许可

第一方代码与报告：Apache-2.0。第三方产品（dsh-video-storyboard、watch-skill）为其原始许可，
本包不重新分发其源码，仅记录版本与提交。
