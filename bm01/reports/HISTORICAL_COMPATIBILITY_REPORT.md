# VisuReach-BM01 历史数据兼容性验证报告 (HISTORICAL_COMPATIBILITY_REPORT)

- **验证协议版本**：`2.0.1-cp01-round2-frozen`（[BENCHMARK_PROTOCOL.md](../protocols/BENCHMARK_PROTOCOL.md) · [METRIC_SPECIFICATION.md](../protocols/METRIC_SPECIFICATION.md)）
- **验证对象**：Round 1 全部 **20 条冻结轨迹**（`<LOCAL_VBM01_RUNTIME>/runs\*`，`T03_micro_transient`、`T04_before_after_occlusion`、`T06_pan_vs_local`、`T08_long_localization` × 条件 `A, B, C, P1, P2`）。
- **验证脚本**：[analyze_bm01.py](../tools/analyze_bm01.py) 与 [plot_bm01.py](../tools/plot_bm01.py)（`paid_model_calls = 0`）。
- **输入数据与产物**：
  - 同期检查点标注台账：[round1_checkpoint_ledger.json](../evaluations/round1_checkpoint_ledger.json)
  - 完整指标 JSON / CSV / 前沿：[bm01_metrics_report.json](../evaluations/round1_metrics/bm01_metrics_report.json)、[per_run_metrics.csv](../evaluations/round1_metrics/per_run_metrics.csv)、[pareto_frontiers.json](../evaluations/round1_metrics/pareto_frontiers.json)、[compatibility_audit.json](../evaluations/round1_metrics/compatibility_audit.json)
  - 统计可视化图表：`plots/round1/` 下 4 组 SVG + PNG 图（[benefit_cost_by_task.png](../plots/round1/benefit_cost_by_task.png)、[benefit_time_by_task.png](../plots/round1/benefit_time_by_task.png)、[pareto_final_vs_achievable.png](../plots/round1/pareto_final_vs_achievable.png)、[latency_and_resources.png](../plots/round1/latency_and_resources.png)）

---

## 1. 七大维度与曲线指标在 Round 1 的真实可得性矩阵

严格执行**“不补造历史数据、不以图代理解、缺失即标记为 `unavailable`”**：

| 维度 / 指标组 | Round 1 可恢复场次 | `unavailable` 场次及精确原因 | Round 2 (`bm01_round2_runner.py`) 保障措施 |
|---|---:|---|---|
| **Cost**：实际代理费用、互斥 Token (`input/cacheRead/cacheWrite/output/total`)、Steps/Calls/Images/Unique | **20 / 20** | 0 场缺失 | `sdk-receipts.jsonl` + `result.json` + 实时 `data.usage` 熔断修复 |
| **Speed**：首次交付图像、首次有效关键证据 (`1stEv`)、自然结束墙钟、Model Wait / Tool Exec、RTF | **20 / 20** *(自然完成 19/20)* | `T06_pan_vs_local__A` 因 HTTP `502` 中断无自然完成时长 | `step/start -> assistant/message` 精确拆解 Model Wait vs Tool Exec |
| **Speed / Curves**：**`30/60/120/300/600/900s` 收益切片**、AUBT 主指标、AUBC、正负修正、过程达标 | **8 / 20** (`dense_contemporaneous_checkpoints`) | **`12 / 20` 严格标 `unavailable`**：<br>- `5` 场 (`T03__B/C`, `T04__C`, `T06__B`, `T08__B`) 为 `late_ledger_only`<br>- `6` 场 (`T04__A/P1/P2`, `T06__C/P1`, `T08__P1`) 为 `endpoint_only`<br>- `1` 场 (`T06__A`) 为 `incomplete` | 保留各插件原生行为；明确区分**实际观测离散点**、**ZOH 阶跃保持假设**与**未知区间**（含 `max_inter_checkpoint_gap_s`），即使存在多点也不宣称完整认知过程全时可观测 |
| **Evidence**：**证据利用率 (`reply_rate`, `cited_rate`)** 与 **已确认正确理解最终保留率 (`clean_retention`)** | **20 / 20** *(`cited_rate` 限带 ID 产品 `12/20`)* | `P1/P2` 未发行显式 `ev-*` ID，`cited_rate` 记 `unavailable`；`reply_rate` `20/20` 可得 | 两类指标严格拆列；含错误终稿 `raw_fact_retention=1.0` 但 `correct_understanding_final_retention_rate=0.0` |
| **Autonomy**：**自主补盲三元拆分 (`attempts / valid_acquisitions / gaps_resolved`)** 与 **资源效率** | **20 / 20** | 过程正负修正次数仅在 `8/20` 曲线可积轨迹可用 | 真正**目标条件化评价**保留给同原片不同目标实验（`T01` vs `T02`），当前仅称“资源效率” |
| **Pareto**：**普通帕累托前沿** 与 **零错误严格前沿**（终稿层 + 过程可达层） | **20 / 20** | 无缺失 | 四张前沿列表在 `pareto_frontiers.json` 与 `pareto_final_vs_achievable.png` 并行输出 |
| **Evidence / Reliability（交付覆盖、利用、保留率、契约失误、磁盘 SHA 校验）** | **20 / 20** | 0 场缺失 | 同步保留显式 `isError` 与隐式 `status=failed` 计数 |
| **Resources：持久化 `data/` 与可重建 `cache/` + `watch-data/`** | **20 / 20** | 0 场缺失 | 自动按目录统计落盘字节数 |
| **Resources：OS 进程树 CPU 与峰值内存 (Peak RSS)** | **0 / 20** | **20 / 20 标 `unavailable`** (`not_instrumented_in_round1_runner`) | 已在 [win_proc_monitor.py](../tools/win_proc_monitor.py) 与 Round 2 Runner 接入实时进程树监控（Zero extra dependencies） |

---

## 2. 历史验证中发现的关键方法论检验结果

将新统计脚本在 Round 1 实跑后，验证了协议第 2 节全部核心分析原则的必要性：

1. **严格拒绝“窗长即命中”与“图传即理解”**：
   - 修正 `extract_delivered_pts_ms` 后（对 `P1` 仅解析 `cell N = MM:SS.CC-MM:SS.CC` 中点、不把 `window="0.00-30.00"` 当作帧时间）：`T03__P1` 虽在 `9.918s` 交付了初始 9 格图，但中点 `14.82s` 错过了 `14.20–14.64s` 瞬态，直到 `31.076s` `video_zoom` 才首次交付有效关键证据；`T08__P1` 在 `15.161s` 仅靠 cut-points 提示位置，首次交付命中告警区的图像发生在 `19.941s` `video_zoom`。
2. **验证理解曲线允许非单调下跌及独立错因标注**：
   - `T03_micro_transient__P1` 在 `t=76.53s` 将 `14.76s` 格误判为 `E09`（`refuted=1`），在 `t=94.33s` 公开自我修正撤回（`refuted -> 0`，`positive_revisions` 计数），却在终稿 `t=213.46s` 误判右侧水平蓝滑块为垂直往复运动（`refuted -> 1`，记负向修正并从“洁净终点帕累托”降级）。
   - `T08_long_localization__P2` 在 `AUBC=0.871` / `cny=0.1849` 极低成本达成 `U=1.0`，同时保留在 **普通帕累托前沿** (`is_final_standard_pareto = True`)，但因终稿含 `1` 项 `Overclaimed`（超现有 5 帧 `phash` 去重覆盖断言），在 **零错误严格前沿** (`is_final_zero_error_strict_pareto = False`) 中被严格剔除，其 `correct_understanding_final_retention_rate = 0.0`（对照 `T08__P1` 为普通与零错误双前沿 `True / True`）。
   - `T08__C`（R1 全算基线）虽有 `max_inter_checkpoint_gap_s = 338.4s (ratio=0.4463)` 且 `30/60/120/300s` 时间切片均为 `0.0`，清晰揭示冷启动对早期切片与主指标 `AUBT=0.4398` 的拖累。
3. **验证“最终结果前沿 $\neq$ 过程可达前沿”**：
   - 在 `T04_before_after_occlusion` 中，`B` 轨迹在 `t=152.885s, CNY 0.1652` 时过程理解已达 `U=1.0`（位于 `in_observation_achievable_pareto` 前沿），但后续仍耗时 `~225s`、`+CNY 0.494` 做裁图验证与写台账，终点落在 `t=378.262s, CNY 0.6593`，在 `final_outcome_pareto` 被 `P2` `(224.969s, CNY 0.2995)` 支配。
   - 在 `T08_long_localization` 中，Round 1 基线 `C`（旧全源预计算）的 `AUBC=0.8450` 很高但 `AUBT=0.4398` 极低——直白暴露了 `345s` 冷启动墙钟延迟对时间曲线的严重拖累，与 CR-08 按需架构（`demandScope="scope"`）针对解决的瓶颈完全吻合。
4. **统计精确一致核验**：
   - `20/20` 场总代理费用精确等于 `CNY 8.6768`（逐场四舍五入后与原报告 `8.6767` 在 `0.0001` 分位一致），精确互斥总 Token = `15,366,618`（无重复累计）。
