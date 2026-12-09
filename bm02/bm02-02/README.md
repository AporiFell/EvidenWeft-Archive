# BM02-02 · 微小瞬态观察与重复实验（M02_micro_transient）

本目录是 **BM02-02** 的可复现实验包：1 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = **9 场真实 Agent 观察**。

- **素材**：`M02_micro_transient`（`bm01_micro_transient.mp4`，1280×720 / 25 fps / 750 帧 / 30.0 s）
- **任务**：`T03_micro_transient`
- **产品**：**C** = VisuReach（VisuReach + EvidenWeft + PrediLoom）；**P1** = dsh-video-storyboard 0.8.3；**P2** = watch-skill 1.4.3（纯视觉隔离边界内）
- **观察模型**：`deepseek-account / deepseek-flash`，`reasoningEffort=max`，`maxTokens=32768`（与 BM02-01 完全相同）
- **结果**：9/9 自然完成；累计代理费用 **CNY 4.0705**；三场 P2 覆盖率经图像仲裁确认覆盖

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
| [evaluation/](evaluation/) | SCORES / TIMING / BEHAVIOUR 原始 JSON |
| [tools/](tools/) | 运行器适配、评分器、正则冻结记录、回归测试 |

## 隔离要点

沿用 BM02-01 **已实际验证**的进程级隔离：一场 = 一个独立 DSH 进程 = 一个产品 = 一个观察 Agent = 一个独立会话，每场独立冷缓存。

- 24 个通用能力按行 id 禁用（shell / fs / web / subagent / skill / goal / plan / MCP resources / 遥测）。
- **P2 纯视觉**：16 项白名单，其余 23 个 MCP 工具在服务启动前剔除，不改 watch-skill 源码。
- 无 PraxiFold 或任何记忆注入插件。

**本批次加强了预检**：BM02-01 只查初始工具面，本批次在**每个产品激活后**再查一次，
因为 VisuReach 的动态披露会合法扩大工具面。

| 产品 | 初始 | 激活后 | 泄漏 |
|---|---:|---:|---|
| C | 11 | 18 | 无（新增均为 VisuReach 自身视觉工具） |
| P1 | 8 | 8 | 无 |
| P2 | 16 | 16 | 无 |

预检 `paid_model_requests = 0`。限制：断言的是模型可见工具面，**不等于**操作系统沙箱认证。

## 复现

```bash
python tools/bm02_02_runner.py --preflight          # 零付费隔离预检（含激活后检查）
python tools/bm02_02_runner.py --status             # 查看索引
python tools/bm02_02_runner.py --run-approved --max-runs 3 --cap-cny 8.0   # 已归档，勿重跑
python tools/bm02_02_evaluate.py                    # 评分 + 时间 + 行为
python tools/bm02_02_pareto.py                      # 前沿与聚合
python tools/bm02_02_report.py                      # 生成报告
python tools/bm02_02_regression.py                  # 20 项回归检查
```

## 主要发现

1. **三个产品都在三轮中正确识别了 S-03 瞬态**（14.20–14.64 s 变为红色三角形 + `E09`），陈述层面全部满分。
2. **三个产品都明确否定 S-04 变化**，并把右侧转子识别为无关干扰。
3. **C 与 P1 的瞬态窗口精确到真值**；P2 答案给出的窗口为 14.12–15.48 s，但实际收到的帧覆盖到真值窗口。
4. **时间统计必须用区间并集**：P1 累计工具时间均值约 108 s，并集仅约 31 s，
   用累加值会把 P1 耗时高估约 3.5 倍。
5. **P2 的覆盖率争议已解决**：其工具只标整秒，但直接查看实际交付的图像附件后，
   确认三场分别收到了烧录时码 014.52 / 014.64 / 014.56 s 的帧，均在真值窗口内，
   证据严格覆盖改为 1.00（见 `evaluation/ARBITRATION.json`）。

## 数据完整性

- 9 场正式运行全部保留，未删除极端值，未因某轮不理想补跑。
- 一次尝试（`T03_micro_transient__C__R2` attempt 1）因**模型服务端返回非法 JSON**
  （`MALFORMED_RESPONSE`）中断，零助手输出、零观察结果，属**模型失败**而非产品失败。
  完整保留于 `invalidated_runs/`，不计入统计；同 run id 以全新进程重跑。
- 实际支付费用：**unknown**（未获取服务方账单）。上表为统一峰值定价下的代理费用。

## 统计口径

- n = 3 / 产品，仅描述性比较，**不宣称统计显著性**。
- Z 前沿同时要求 `refuted_claims_count = 0` 且 `overclaimed_assertions_count = 0`。
- 反驳主张与越界断言规则均在看过真实答案后修订过，输出标注为**初评**
  （`pending_independent_review`）。P2 覆盖率争议已由图像仲裁解决，该仲裁为**单评**，不是双评。

## 许可

第一方代码与报告：Apache-2.0。第三方产品（dsh-video-storyboard、watch-skill）为其原始许可，
本包不重新分发其源码，仅记录版本与提交。
