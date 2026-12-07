# VisuReach-BM01 · Round 2 Batch 1 实验结果与七维评测报告 (ROUND2_BATCH1_REPORT)

- **基线检查点**：`checkpoint-01-autonomous-observation`（`AporiFell/dsh-visureach@2fe76fa3`、`AporiFell/EvidenWeft@3661b423`、`AporiFell/PrediLoom@9e212088`；对照冻结插件 `P1=dsh-video-storyboard@0.8.3`、`P2=watch-skill@1.4.3`）
- **评价协议**：`2.0.1-cp01-round2-frozen`（[BENCHMARK_PROTOCOL.md](../protocols/BENCHMARK_PROTOCOL.md) · [METRIC_SPECIFICATION.md](../protocols/METRIC_SPECIFICATION.md)）
- **执行范围与约束遵守**：
  - 仅执行 Batch 1（`T09_real_bottle_flip` 与 `T05_relation_evolution` × `A, B, C, P1, P2` 共 **10 场独立会话**），未启动 Batch 2 / Batch 3、未扩展实验范围、未修改三个核心仓库实现；
  - 观察总费用：**`CNY 5.3116`**（严格低于批准上限 `CNY 5.5000`，`0` 次预算熔断与 `0` 次超额）；
  - 评阅与统计费用：**`CNY 0.0000`**（全部采用确定性脚本与人工/像素级零付费审计）。
- **原始数据与可复现产物**：
  - 逐场收据：`<LOCAL_VBM01_RUNTIME>/runs_r2\<run_id>\`（`sdk-receipts.jsonl`、`result.json`、`auto_summary.json`）及汇总 [ROUND2_SUMMARY.json](ROUND2_SUMMARY.json)、[RUN_INDEX.md](RUN_INDEX.md#L59-L75)
  - 同期台账与全指标数据：[round2_batch1_checkpoint_ledger.json](../evaluations/round2_batch1_checkpoint_ledger.json)、[bm01_metrics_report.json](../evaluations/round2_batch1_metrics/bm01_metrics_report.json)、[per_run_metrics.csv](../evaluations/round2_batch1_metrics/per_run_metrics.csv)、[pareto_frontiers.json](../evaluations/round2_batch1_metrics/pareto_frontiers.json)
  - 可视化图表：[benefit_cost_by_task.png](../plots/round2_batch1/benefit_cost_by_task.png)、[benefit_time_by_task.png](../plots/round2_batch1/benefit_time_by_task.png)、[pareto_final_vs_achievable.png](../plots/round2_batch1/pareto_final_vs_achievable.png)、[latency_and_resources.png](../plots/round2_batch1/latency_and_resources.png)

> **作用域声明**：本批共 `2` 项独立留出任务 × `5` 条件 = `10` 条样本轨迹，结论严格对应本批实测数据，不外推为跨任务普遍规律；所有无同期中间解释的轨迹（`7/10`）其 `AUBC`、`AUBT` 与时间切片严格标记为 `unavailable`。

---

## 一、十场全量原始七维指标汇总

### 1.1 Understanding / Speed / Cost / Reliability

| Run ID | State (`Obs`) | Goal (`U_cov`) | Ref / Ov / Unk | 1st Img / Orig (s) | 1st Ev / 1st Und (s) | Wall (Model / Tool s) | RTF | Proxy CNY (`Tokens`) | Calls (`Err`: isE/intF) | Imgs (`Uniq`) |
|---|---|---|---:|---|---|---|---:|---:|---:|---:|
| `T09__A` | `completed` (`endpoint_only`) | `complete` (`1.000`, 3/3) | `0 / 0 / 1.00` | `10.370 / 10.370` | `10.370 / N/A` | `502.965` (`495.9 / 4.8`) | `72.788` | `0.6343` (`446,366`) | `19` (`1 / 0`) | `101` (`82`) |
| `T09__B` | `completed` (`endpoint_only`) | `complete` (`1.000`, 3/3) | `0 / 0 / 1.00` | `10.973 / 10.973` | `10.973 / N/A` | `316.813` (`305.0 / 9.5`) | `45.848` | `0.5020` (`791,719`) | `34` (`5 / 0`) | `74` (`67`) |
| `T09__C` | `completed` (`dense_contemporaneous`) | `complete` (`1.000`, 3/3) | `0 / 0 / 1.00` | `9.585 / 9.585` | `9.585 / 28.573` | `358.784` (`349.9 / 7.0`) | `51.922` | `0.7815` (`734,365`) | `23` (`0 / 0`) | `90` (`70`) |
| `T09__P1` | `completed` (`dense_contemporaneous`) | `partial` (`1.000`, 3/3) | **`1`**` / 0 / 1.00` | `8.275 / N/A` | `8.275 / 17.412` | `279.912` (`266.7 / 29.8`) | `40.508` | `0.3952` (`337,299`) | `27` (`0 / 0`) | `25` (`24`) |
| `T09__P2` | `completed` (`sparse_contemporaneous`) | `partial` (`0.333`, 1/3) | `0 / 0 / 1.00` | `17.154 / N/A` | `17.154 / 29.803` | `289.817` (`146.2 / 130.1`) | `41.942` | `0.2736` (`371,505`) | `23` (`1 / 3`) | `26` (`10`) |
| `T05__A` | `completed` (`endpoint_only`) | `complete` (`1.000`, 4/4) | `0 / 0 / 1.00` | `13.394 / 13.394` | `13.394 / N/A` | `284.106` (`274.7 / 7.6`) | `8.878` | `0.5180` (`444,224`) | `17` (`0 / 0`) | `80` (`78`) |
| `T05__B` | `completed` (`endpoint_only`) | `complete` (`1.000`, 4/4) | `0 / 0 / 1.00` | `9.234 / 9.234` | `9.234 / N/A` | `413.558` (`307.1 / 104.3`) | `12.924` | `0.6832` (`1,735,094`) | `30` (`0 / 0`) | `109` (`94`) |
| `T05__C` | `completed` (`endpoint_only`) | `complete` (`1.000`, 4/4) | `0 / 0 / 1.00` | `9.552 / 9.552` | `9.552 / N/A` | `288.146` (`215.8 / 70.3`) | `9.005` | `0.5154` (`1,090,920`) | `30` (`1 / 0`) | `78` (`73`) |
| `T05__P1` | `completed` (`endpoint_only`) | `partial` (`1.000`, 4/4) | **`1`**` / 0 / 1.00` | `7.404 / N/A` | `7.404 / N/A` | `369.082` (`340.9 / 26.0`) | `11.534` | `0.5546` (`609,810`) | `23` (`1 / 0`) | `20` (`20`) |
| `T05__P2` | `completed` (`endpoint_only`) | `complete` (`1.000`, 4/4) | `0 / 0 / 1.00` | `22.919 / N/A` | `22.919 / N/A` | `339.275` (`250.4 / 79.5`) | `10.602` | `0.4538` (`323,765`) | `46` (`0 / 0`) | `54` (`44`) |

> *(注：`N/A` 表示严格不可用——`P1/P2` 未交付原生分辨率单帧故无 `1st Orig`；`7/10` 场未在过程中发射 `public_intermediate` 文本或 `observation_record` 故 `1st Und` 与曲线/时间切片记 `unavailable`；全部 `10/10` 场附件磁盘 `SHA-256` 校验 `0` 失配。)*

### 1.2 Evidence / Autonomy / Resource Efficiency / Resources (`CPU` & `Peak RSS` `10/10` 实测)

| Run ID | PTS Cov | Util (`Reply / Cite`) | Retention (`Raw / Clean`) | Blindspot (`Att / Valid / Res`) | Rev (`+/-`) | Resource Eff (`Facts/CNY`, `Uniq/Call`) | CPU (`s`) | Peak RSS (`MB`) | Persistent `data` / Cache (`MB`) |
|---|---:|---|---|---|---|---|---:|---:|---|
| `T09__A` | `1.00` | `1.00 / 0.451` | `1.00 / 1.00` | `12 / 12 / 1` | `N/A` | `4.730 / 4.316` | `18.500` | `381.145` | `13.35 / 13.29` |
| `T09__B` | `1.00` | `1.00 / 0.313` | `1.00 / 1.00` | `24 / 20 / 1` | `N/A` | `5.976 / 1.971` | `22.562` | `332.312` | `11.82 / 8.67` |
| `T09__C` | `1.00` | `1.00 / 0.543` | `1.00 / 1.00` | `12 / 11 / 0` | `+3 / -0` | `3.839 / 3.043` | `20.531` | `359.867` | `11.52 / 11.48` |
| `T09__P1` | `1.00` | `1.00 / N/A` | `1.00 / 0.00` | `14 / 13 / 0` | `+3 / -1` | `7.591 / 0.889` | `21.797` | `678.773` | `9.11 / 0.00` |
| `T09__P2` | `1.00` | `1.00 / N/A` | `0.333 / 0.333` | `12 / 1 / 0` | `+1 / -0` | `3.655 / 0.435` | **`136.188`** | `690.461` | `0.26 / 148.73` |
| `T05__A` | `1.00` | `1.00 / 0.449` | `1.00 / 1.00` | `9 / 9 / 1` | `N/A` | `7.722 / 4.588` | `27.188` | `349.035` | `3.21 / 3.33` |
| `T05__B` | `1.00` | `1.00 / 0.372` | `1.00 / 1.00` | `15 / 15 / 0` | `N/A` | `5.855 / 3.133` | `120.719` | `1000.645` | `3.87 / 265.15` |
| `T05__C` | `1.00` | `1.00 / 0.507` | `1.00 / 1.00` | `10 / 10 / 0` | `N/A` | `7.761 / 2.433` | `84.000` | `1076.402` | `2.98 / 252.13` |
| `T05__P1` | `1.00` | `1.00 / N/A` | `1.00 / 0.00` | `18 / 18 / 0` | `N/A` | `7.212 / 0.870` | `32.469` | `484.590` | `0.76 / 0.00` |
| `T05__P2` | `1.00` | `1.00 / N/A` | `1.00 / 1.00` | `45 / 40 / 1` | `N/A` | `8.814 / 0.957` | **`231.047`** | `596.941` | `0.55 / 30.51` |

---

## 二、收益曲线、时间切片与过程可观测性

仅 `T09` 的 `C`、`P1`、`P2` 在观察途中输出了同期中间解释（`T05` 五场及 `T09__A/B` 均为 `endpoint_only`，严格标 `unavailable`）：

| Run ID | 过程可观测性分级 (`Max Gap / Ratio`) | `AUBC (CNY 1.0)` | `AUBT (900s 主指标)` | `30s` | `60s` | `120s` | `300s` | `600s` | `900s` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `T09__C` | `dense_contemporaneous_checkpoints` (`72.27s / 0.201`) | `0.8980` | `0.9440` | `0.3333` | `0.6667` | `1.0000` | `1.0000` | `1.0000` | `1.0000` |
| `T09__P1` | `dense_contemporaneous_checkpoints` (`65.12s / 0.233`) | `0.8957` *(clean=0.618)* | `0.9105` *(clean=0.283)* | `0.3333` | `0.6667` | `0.6667` | `1.0000` | `1.0000` | `1.0000` |
| `T09__P2` | **`sparse_contemporaneous_checkpoints`** (`196.73s / 0.679`) *(注)* | `0.3185` | `0.3223` | `0.3333` | `0.3333` | `0.3333` | `0.3333` | `0.3333` | `0.3333` |

*(注：`T09__P2` 因 `mcp__watch_skill__doctor` 在 `91s -> 211s` 阻塞超时导致最大未知空窗占比达 `67.9%`，按协议明确标为 `sparse_contemporaneous_checkpoints`；表中 `30..900s` 切片均为 `step_hold_assumption` 积分模型输出，不宣称其间连续认知已被观测。)*

---

## 三、双帕累托前沿对比（普通前沿 vs 零错误严格前沿；终稿层 vs 可达层）

详见 [pareto_final_vs_achievable.png](../plots/round2_batch1/pareto_final_vs_achievable.png) 与 [pareto_frontiers.json](../evaluations/round2_batch1_metrics/pareto_frontiers.json)：

| 任务 | 前沿层次 | 普通帕累托前沿 (`Standard`) | 零错误严格前沿 (`Zero-Error Strict`, `ref+ov == 0`) |
|---|---|---|---|
| **`T09_real_bottle_flip`** | **Final Outcome** | `P1 (U=1.0, 279.91s, CNY 0.3952, err=1)` <br> `P2 (U=0.333, 289.82s, CNY 0.2736, err=0)` | **`B (U=1.0, 316.81s, CNY 0.5020)`** <br> `P2 (U=0.333, 289.82s, CNY 0.2736)` |
| **`T09_real_bottle_flip`** | **In-Obs Achievable** | `C (U=1.0 @ 71.95s, CNY 0.1524)`、`C (0.667 @ 50.57s)`、`P1 (0.667 @ 56.76s)`、`P1 (0.333 @ 17.41s)` | 与上一致（上述中间检查点均 `err=0`） |
| **`T05_relation_evolution`** | **Final Outcome** | `A (1.0, 284.11s, CNY 0.5180)` <br> `C (1.0, 288.15s, CNY 0.5154)` <br> `P2 (1.0, 339.28s, CNY 0.4538)` | **与普通前沿完全相同**（三者均 `0` 错误；`B` 被 `A/C` 三维支配，`P1` 含 `1` 错误且耗时更长） |

---

## 四、错因归因（8 步链条）与关键交叉发现

1. **CR-08 按需与共享根架构在真实验证中成立**：
   - `T09` 实拍短片中，`A/B/C` 首帧原图仅 **`9.59–10.97s`**，且 `B/C` 未触发无谓计算（`request_receipt_count = 0`，缓存仅 `8.67–11.48 MiB`）；
   - `T05` 多对象交互片中，`B` 按需触发 `D1–D6` + `R0..spatial`（`4` 请求 / `265 MiB` / `120.7s CPU` / `413.6s`），而 `C` 通过更紧致的范围与 `relation_figure2`（`1` 请求 / `252 MiB` / `84.0s CPU`）以 **`288.1s / CNY 0.5154`** 进入双帕累托前沿。
   - **PrediLoom 发现残留待记观察**：`T09__C` 仍未调用 `requirement_query`；`T05__C` 主动尝试调用 `requirement_expand`（`1` 次），但因未先调用 `requirement_query` 获取合法 handle 而被契约正常拒绝，随后转回 `evidence_detail` + `relation_figure2` 完成任务。
2. **`P1` (`dsh-video-storyboard` `0.8.3`) 在两个独立留出任务上复现同源多格视觉误读 (`model_visual_recognition_failure` + 多格布局干扰)**：
   - **`T05__P1`（`Refuted=1`）**：声称对象 **A 在 `05.25–05.75s` 明显向左移动**；经直接读取 `corpus/media/bm01_multi_relation.mp4` 原片像素质心核验，`A` 在 `0.00s..12.00s` 恒定静止于 `(190.2, 290.3)`（`±0.1 px`），直至 `~12.3s` 才开始下移。
   - **`T09__P1`（`Refuted=1`）**：在 `0.2s` 正确识别人物面向镜头时画面左侧为其`自身右手`，但在 `6.5s` 状态栏中将画面右侧下垂的手臂误记为`自身右手`（实际画面右侧是其左手），同时以 `video_subtitles` 充当 10 次裁条工具；在两项任务上 `P1` 均因此退出零错误严格前沿。
3. **`P2` (`watch-skill` `1.4.3`) 在实拍与长时局部补盲上的结构性分化**：
   - **`T09__P2`（`algorithm_miss` / `delivered_image_quality_insufficient` + 工具故障）**：在 6.91s 实拍视频上，`watch_video` 与后续 `12` 次补盲尝试仅换回 **`5` 张**去重缓存帧（有效新增 `1` 次，`bs=(12/1/0)`），漏过脱手分离（`1.4–1.6s`）及 `6.0–6.91s` 稳态区，同时 `live` 回放无逐帧描述、`loop_start` 报缺少 Anthropic key、`doctor` 在 `211s` 超时退出，CPU 达 `136.19s`；模型本身诚实保留未知并仅覆盖 `1/3` 事实（`0` 错、`partial`）。
   - **`T05__P2`**：在慢速几何动画上通过高频 `41` 次 `watch_video` + `4` 次 `get_moment` 窗口扫描（`45` 次补盲，消耗 **`231.05s` CPU** — 约 `A` 的 `8.5×`），以最低模型代理费（`CNY 0.4538`）准确无误地完成了全部 `4/4` 事实与未知保留（`clean=True`）。
4. **VisuReach 契约细节**：
   - `T09__B` 发生 `5` 次 `isError`（1 次开片前调 `observation_goal`、4 次对派生 `crop-*` 再次调用 `evidence_crop`），`T09__A` 发生 `1` 次 `evidence_reference` 误引用，均按新协议自愈恢复并独立计入 `reliability`。
