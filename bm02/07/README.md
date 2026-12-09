# BM02-07 · 长视频观察与重复实验（M08_long_monitor）

本目录是 **BM02-07** 的可复现实验包：1 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = **9 场真实 Agent 观察**。

- **素材**：`M08_long_monitor`（`bm01_long_monitor.mp4`，960×540 / 10 fps / 2400 帧 / **240.0 s**）
- **任务**：`T08_long_localization`
- **产品**：**C** = VisuReach（VisuReach + EvidenWeft + PrediLoom）；**P1** = dsh-video-storyboard 0.8.3；**P2** = watch-skill 1.4.3（纯视觉隔离边界内）
- **观察模型**：`deepseek-account / deepseek-flash`，`reasoningEffort=max`，`maxTokens=32768`（与 BM02-01/02 完全相同）
- **结果**：9/9 自然完成；累计代理费用 **CNY 2.754633**；无无效尝试

## 快速导航

| 文件 | 内容 |
|---|---|
| [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md) | 冻结协议（在任何正式付费观察之前写定） |
| [EXPERIMENT_LOCK.json](EXPERIMENT_LOCK.json) | 版本、路由、隔离与统计口径锁 |
| [PLUGIN_ISOLATION_REPORT.md](PLUGIN_ISOLATION_REPORT.md) | 隔离机制、预检证据、**激活后**工具面检查 |
| [RUN_INDEX.json](RUN_INDEX.json) | 9 场运行索引与断点恢复状态 |
| [EXPERIMENT_RESULTS.md](EXPERIMENT_RESULTS.md) | 全部 9 场结果与七维汇总 |
| [REPEATED_TRIAL_ANALYSIS.md](REPEATED_TRIAL_ANALYSIS.md) | 三轮重复分析、S/Z/CZ 前沿 |
| [PARETO_FRONTIERS.json](PARETO_FRONTIERS.json) | 前沿与逐产品聚合的机器可读版本 |
| [RESEARCH_STATE.json](RESEARCH_STATE.json) | 研究状态、发现、限制、累计进度 |
| [evaluation/](evaluation/) | SCORES / TIMING / BEHAVIOUR / CURVES / ADJUDICATION / THREE_FACT_REVIEW |
| [tools/](tools/) | 运行器适配、逐项语义复核、报告生成 |

## 隔离要点

沿用 BM02-01/02 **已实际验证**的进程级隔离：一场 = 一个独立 DSH 进程 = 一个产品 = 一个观察 Agent = 一个独立会话，每场独立冷缓存。

- 24 个通用能力按行 id 禁用。
- **P2 纯视觉**：16 项白名单，其余 23 个 MCP 工具在服务启动前剔除，不改 watch-skill 源码。
- 无 PraxiFold 或任何记忆注入插件。

预检在**每个产品动态激活后**再查一次，因为 VisuReach 的动态披露会合法扩大工具面：

| 产品 | 初始 | 激活后 | 泄漏 |
|---|---:|---:|---|
| C | 11 | 18 | 无（新增均为 VisuReach 自身视觉工具） |
| P1 | 8 | 8 | 无 |
| P2 | 16 | 16 | 无 |

预检 `paid_model_requests = 0`。限制：断言的是模型可见工具面，**不等于**操作系统沙箱认证。

## 复现

```bash
python tools/bm02_07_runner.py --preflight        # 零付费隔离预检（含激活后检查）
python tools/bm02_07_runner.py --status           # 查看索引
python tools/bm02_07_runner.py --run-approved --max-runs 3 --cap-cny 8.0   # 已归档，勿重跑
python tools/bm02_07_threefact.py                 # 逐项语义复核
python tools/bm02_07_evaluate.py                  # 评分 + 时间 + 行为 + 曲线
python tools/bm02_07_pareto.py                    # 前沿与聚合
python tools/bm02_07_report.py                    # 生成报告
```

## 主要发现

1. **九场在陈述层面全部满分**：都定位到 162.4–167.0 s 的唯一告警，读出 `ALERT-47` / `CODE: K9M2`，描述 CP-2 的蓝色货块，否定第二次告警，并声明未知边界。
2. **证据严格度只在 F08.3 上分化**：C 与 P1 为 1.00，P2 为 0.67。
   P2 的最大采样间隔为 25–50 s，无法排除同为 4.6 s 的第二次事件。
3. **P2 的否定陈述本身正确**，且三场都如实声明了采样限制（P2/R2 列出约 65 s 与 2 分 15 s 的无帧区间，
   P2/R3 列出约 190 s 空档）。因此判为**证据不足**，不是越界断言，越界计数为 0。
4. **C 靠 D2 全片 2400 帧扫描支持否定**，P1 靠全片场景切换检测加 3–6.3 s 采样。
5. **P1/R1 记录了一次自我修正**：低分辨率拼图把 `K9M2` 看成 `KM2`，放大单帧后修正。
6. **P1 在证据充分的产品中最快最省**（墙钟中位 168 s，费用中位 CNY 0.2547）。

## 数据完整性

- 9 场正式运行全部保留，未删除极端值，未因某轮不理想补跑。
- 本批次无无效尝试。
- 实际支付费用：**unknown**（未获取服务方账单）。上表为统一峰值定价下的代理费用。

## 统计口径

- n = 3 / 产品，仅描述性比较，**不宣称统计显著性**。
- Z 前沿同时要求 `refuted_claims_count = 0` 且 `overclaimed_assertions_count = 0`。
- 理解质量使用封存的三项事实，分母 3，未改动。
- 逐项语义复核为**单评**，不是独立双评。
- 一次临时正则核查产生的 5 处候选标记已逐句复核并判定为正确否定，
  **不计分**；详见 `evaluation/ADJUDICATION.json` 与 `EXPERIMENT_RESULTS.md` 第 6 节。

## 许可

第一方代码与报告：Apache-2.0。第三方产品（dsh-video-storyboard、watch-skill）为其原始许可，
本包不重新分发其源码，仅记录版本与提交。
