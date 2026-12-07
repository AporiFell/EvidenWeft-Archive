# VisuReach-BM01 运行索引 (RUN_INDEX)

- 基准版本: `1.0.0` (评价体系 `2.0.1` + SO-01 补充审计注记)
- 已记录真实观察轨迹: **56**（Round 1 = `20`，Round 2 Batch 1 = `10`，Option 3 `sys_b2` = `21`，SO-01 回归 = `5`）
- 按 3 产品研究口径 (`C`, `P1`, `P2`) 已完成任务槽位: **11/11**（`T01..T12` × 3 条件 + R1/R2 `A/B` 对照 + SO-01 `C` 回归 = `56` 场；当前待执行新批: **0**）
- 工具隔离复核注记（保留全部原始评分，不做覆盖）：`P2`（`watch-skill==1.4.3`）在 `T02_corner_indicator__P2` (`12` 次)、`T07a_endpoints_active__P2` (`4` 次) 与 `T11_m09_competing_trajectory__P2` (`24` 次) 调用了 `verify_contract` 执行外部 `python`/`ffmpeg`/`ffprobe` 非纯视觉命令；后续独立对照须启用纯视觉 MCP 工具白名单隔离（见 `BENCHMARK_ISOLATION_REPORT.md`）。

## 1. 历史已曝光诊断案例（非留出评测）

| Case | Source SHA-256 | 目录 | 说明 |
|---|---|---|---|
| IC01 `siphon-sequence` (`V02`, A/B/C) | `a0abdbdaf90fbf9763317e321f0d42bcb6cd4092134db6e452a9ed58c9063362` | `<EXTERNAL_HISTORICAL_IC01_V02_EXCLUDED>` | 已在 IC-01 中曝光，仅作诊断参考，不计入独立留出成绩 |

## 2. 本基准真实 Agent 轨迹

| Run ID | Task | Condition | State | Tools (Fail) | Images (Unique) | Wall (s) | Proxy CNY | Receipt |
|---|---|---|---|---:|---:|---:|---:|---|
| `T03_micro_transient__A` | `T03_micro_transient` | `A` | `completed` | 23 (0) | 87 (79) | 434.556 | 0.4749 | `<LOCAL_VBM01_RUNTIME>/runs\T03_micro_transient__A\sdk-receipts.jsonl` |
| `T03_micro_transient__B` | `T03_micro_transient` | `B` | `completed` | 48 (0) | 68 (63) | 571.032 | 0.5973 | `<LOCAL_VBM01_RUNTIME>/runs\T03_micro_transient__B\sdk-receipts.jsonl` |
| `T03_micro_transient__C` | `T03_micro_transient` | `C` | `completed` | 59 (0) | 41 (32) | 352.67 | 0.4727 | `<LOCAL_VBM01_RUNTIME>/runs\T03_micro_transient__C\sdk-receipts.jsonl` |
| `T03_micro_transient__P1` | `T03_micro_transient` | `P1` | `completed` | 37 (2) | 34 (32) | 213.533 | 0.2977 | `<LOCAL_VBM01_RUNTIME>/runs\T03_micro_transient__P1\sdk-receipts.jsonl` |
| `T03_micro_transient__P2` | `T03_micro_transient` | `P2` | `completed` | 19 (0) | 25 (18) | 161.006 | 0.2845 | `<LOCAL_VBM01_RUNTIME>/runs\T03_micro_transient__P2\sdk-receipts.jsonl` |
| `T04_before_after_occlusion__A` | `T04_before_after_occlusion` | `A` | `completed` | 20 (1) | 75 (66) | 241.162 | 0.3780 | `<LOCAL_VBM01_RUNTIME>/runs\T04_before_after_occlusion__A\sdk-receipts.jsonl` |
| `T04_before_after_occlusion__B` | `T04_before_after_occlusion` | `B` | `completed` | 34 (1) | 71 (61) | 378.262 | 0.6593 | `<LOCAL_VBM01_RUNTIME>/runs\T04_before_after_occlusion__B\sdk-receipts.jsonl` |
| `T04_before_after_occlusion__C` | `T04_before_after_occlusion` | `C` | `completed` | 29 (0) | 54 (52) | 377.236 | 0.4594 | `<LOCAL_VBM01_RUNTIME>/runs\T04_before_after_occlusion__C\sdk-receipts.jsonl` |
| `T04_before_after_occlusion__P1` | `T04_before_after_occlusion` | `P1` | `completed` | 19 (0) | 16 (16) | 232.351 | 0.3932 | `<LOCAL_VBM01_RUNTIME>/runs\T04_before_after_occlusion__P1\sdk-receipts.jsonl` |
| `T04_before_after_occlusion__P2` | `T04_before_after_occlusion` | `P2` | `completed` | 16 (0) | 29 (21) | 224.969 | 0.2995 | `<LOCAL_VBM01_RUNTIME>/runs\T04_before_after_occlusion__P2\sdk-receipts.jsonl` |
| `T06_pan_vs_local__A` | `T06_pan_vs_local` | `A` | `incomplete` | 17 (1) | 66 (62) | 165.617 | 0.2195 | `<LOCAL_VBM01_RUNTIME>/runs\T06_pan_vs_local__A\sdk-receipts.jsonl` |
| `T06_pan_vs_local__B` | `T06_pan_vs_local` | `B` | `completed` | 52 (4) | 80 (70) | 433.023 | 0.7486 | `<LOCAL_VBM01_RUNTIME>/runs\T06_pan_vs_local__B\sdk-receipts.jsonl` |
| `T06_pan_vs_local__C` | `T06_pan_vs_local` | `C` | `completed` | 27 (0) | 76 (73) | 350.439 | 0.5253 | `<LOCAL_VBM01_RUNTIME>/runs\T06_pan_vs_local__C\sdk-receipts.jsonl` |
| `T06_pan_vs_local__P1` | `T06_pan_vs_local` | `P1` | `completed` | 35 (1) | 32 (32) | 335.269 | 0.5366 | `<LOCAL_VBM01_RUNTIME>/runs\T06_pan_vs_local__P1\sdk-receipts.jsonl` |
| `T06_pan_vs_local__P2` | `T06_pan_vs_local` | `P2` | `completed` | 19 (1) | 40 (20) | 315.332 | 0.3201 | `<LOCAL_VBM01_RUNTIME>/runs\T06_pan_vs_local__P2\sdk-receipts.jsonl` |
| `T08_long_localization__A` | `T08_long_localization` | `A` | `completed` | 27 (0) | 164 (154) | 602.637 | 0.5075 | `<LOCAL_VBM01_RUNTIME>/runs\T08_long_localization__A\sdk-receipts.jsonl` |
| `T08_long_localization__B` | `T08_long_localization` | `B` | `completed` | 69 (4) | 42 (42) | 892.613 | 0.6954 | `<LOCAL_VBM01_RUNTIME>/runs\T08_long_localization__B\sdk-receipts.jsonl` |
| `T08_long_localization__C` | `T08_long_localization` | `C` | `completed` | 47 (7) | 89 (79) | 758.201 | 0.4257 | `<LOCAL_VBM01_RUNTIME>/runs\T08_long_localization__C\sdk-receipts.jsonl` |
| `T08_long_localization__P1` | `T08_long_localization` | `P1` | `completed` | 15 (1) | 12 (12) | 134.73 | 0.1967 | `<LOCAL_VBM01_RUNTIME>/runs\T08_long_localization__P1\sdk-receipts.jsonl` |
| `T08_long_localization__P2` | `T08_long_localization` | `P2` | `completed` | 13 (0) | 25 (21) | 174.984 | 0.1849 | `<LOCAL_VBM01_RUNTIME>/runs\T08_long_localization__P2\sdk-receipts.jsonl` |

*(注：以上已完成之 `T03_micro_transient`, `T04_before_after_occlusion`, `T06_pan_vs_local`, `T08_long_localization` 四项任务已于 Round 1 完整复盘归因与缺陷定位，后续仅作**已曝光回归集**使用，不冒充独立留出评测。)*

## 3. 历史 Round 1 后待执行规划槽位（已于第 5–6 节完成或重构，保留仅作历史追溯）

| Task | Set Role / Priority | Pending Conditions |
|---|---|---|
| `T01_static_readout` | 后续独立留出 (Held-Out Backlog) | A, B, C, P1, P2 |
| `T02_corner_indicator` | 后续独立留出 (Held-Out Backlog) | A, B, C, P1, P2 |
| `T05_relation_evolution` | **Round 2 优先独立留出 (Held-Out Priority)** | A, B, C, P1, P2 |
| `T06_pan_vs_local` | 已曝光回归集 (Exposed R1 Regression) | A |
| `T07a_endpoints_active` | **Round 2 优先独立留出 (Held-Out Priority)** | A, B, C, P1, P2 |
| `T07b_endpoints_control` | **Round 2 优先独立留出 (Held-Out Priority)** | A, B, C, P1, P2 |
| `T09_real_bottle_flip` | **Round 2 优先独立留出 (Held-Out Priority)** | A, B, C, P1, P2 |

## 4. 无付费 CR-08 集成验收、离线性能对照与 Round 1 重放索引 (`paid_model_calls = 0`)

- **候选锁定文件**：[RELEASE_CANDIDATE_LOCK.json](../locks/RELEASE_CANDIDATE_LOCK.json)（VisuReach `bm01/cr08-integrated@4257d80`，EvidenWeft `bm01/cr08-win-fix@3661b42`，PrediLoom `9e21208`）
- **Windows DSH 5 模式离线验收**：[dsh_windows_verify.json](<LOCAL_VBM01_RUNTIME>/cr08_accept/dsh_windows_verify.json)（`C_dynamic_full_accept`, `B_dynamic`, `C_static`, `C_dynamic_fallback`, `explicit_full`） → [CR08_WINDOWS_REGRESSION_REPORT.md](CR08_WINDOWS_REGRESSION_REPORT.md)
- **`M02` / `M08` A/B/C 序列 Benchmark 与严格等价性**：[benchmark_and_parity.json](<LOCAL_VBM01_RUNTIME>/cr08_benchmark/benchmark_and_parity.json)、[M02 parity](<LOCAL_VBM01_RUNTIME>/cr08_benchmark/M02/parity.json)、[M08 parity](<LOCAL_VBM01_RUNTIME>/cr08_benchmark/M08/parity.json) → [CR08_PERFORMANCE_COMPARISON.md](CR08_PERFORMANCE_COMPARISON.md), [CR08_PARITY_REPORT.md](CR08_PARITY_REPORT.md)
- **Round 1 B/C 8 场全轨迹离线重放**：[replay_summary.json](<LOCAL_VBM01_RUNTIME>/cr08_replay/replay_summary.json)（`365` 工具调用，0 次付费模型请求） → [CR08_REQUEST_REPLAY_REPORT.md](CR08_REQUEST_REPLAY_REPORT.md)

## 5. Round 2 独立留出真实观察轨迹 (`<LOCAL_VBM01_RUNTIME>/runs_r2`)

- 候选锁定：`bm01/cr08-integrated@4257d80` + `EvidenWeft@3661b42` + `PrediLoom@9e21208` (`P1=0.8.3`, `P2=1.4.3`)
- 已完成场次：**10**，累计代理费用：**CNY 5.3116**

| Run ID | Task | Cond | State | Calls (Err) | Imgs (Uniq) | 1st Img / Orig (s) | Wall (s) | RTF | CPU (s) | Peak RSS (MB) | Proxy CNY | Summary |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| `T09_real_bottle_flip__A` | `T09_real_bottle_flip` | `A` | `completed` | 19 (1) | 101 (82) | 10.37 / 10.37 | 502.965 | 72.788 | 18.5 | 381.145 | 0.6343 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T09_real_bottle_flip__A\auto_summary.json` |
| `T09_real_bottle_flip__B` | `T09_real_bottle_flip` | `B` | `completed` | 34 (5) | 74 (67) | 10.973 / 10.973 | 316.813 | 45.848 | 22.562 | 332.312 | 0.5020 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T09_real_bottle_flip__B\auto_summary.json` |
| `T09_real_bottle_flip__C` | `T09_real_bottle_flip` | `C` | `completed` | 23 (0) | 90 (70) | 9.585 / 9.585 | 358.784 | 51.922 | 20.531 | 359.867 | 0.7815 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T09_real_bottle_flip__C\auto_summary.json` |
| `T09_real_bottle_flip__P1` | `T09_real_bottle_flip` | `P1` | `completed` | 27 (0) | 25 (24) | 8.275 / None | 279.912 | 40.508 | 21.797 | 678.773 | 0.3952 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T09_real_bottle_flip__P1\auto_summary.json` |
| `T09_real_bottle_flip__P2` | `T09_real_bottle_flip` | `P2` | `completed` | 23 (4) | 26 (10) | 17.154 / None | 289.817 | 41.942 | 136.188 | 690.461 | 0.2736 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T09_real_bottle_flip__P2\auto_summary.json` |
| `T05_relation_evolution__A` | `T05_relation_evolution` | `A` | `completed` | 17 (0) | 80 (78) | 13.394 / 13.394 | 284.106 | 8.878 | 27.188 | 349.035 | 0.5180 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T05_relation_evolution__A\auto_summary.json` |
| `T05_relation_evolution__B` | `T05_relation_evolution` | `B` | `completed` | 30 (0) | 109 (94) | 9.234 / 9.234 | 413.558 | 12.924 | 120.719 | 1000.645 | 0.6832 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T05_relation_evolution__B\auto_summary.json` |
| `T05_relation_evolution__C` | `T05_relation_evolution` | `C` | `completed` | 30 (1) | 78 (73) | 9.552 / 9.552 | 288.146 | 9.005 | 84.0 | 1076.402 | 0.5154 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T05_relation_evolution__C\auto_summary.json` |
| `T05_relation_evolution__P1` | `T05_relation_evolution` | `P1` | `completed` | 23 (1) | 20 (20) | 7.404 / None | 369.082 | 11.534 | 32.469 | 484.59 | 0.5546 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T05_relation_evolution__P1\auto_summary.json` |
| `T05_relation_evolution__P2` | `T05_relation_evolution` | `P2` | `completed` | 46 (0) | 54 (44) | 22.919 / None | 339.275 | 10.602 | 231.047 | 596.941 | 0.4538 | `<LOCAL_VBM01_RUNTIME>/runs_r2\T05_relation_evolution__P2\auto_summary.json` |

## 6. Round 2 整体系统扩展批 (Option 3: `<LOCAL_VBM01_RUNTIME>/runs_sys_b2`)

- 候选锁定：`bm01/cr08-integrated@4257d80` + `EvidenWeft@3661b42` + `PrediLoom@9e21208` (`P1=0.8.3`, `P2=1.4.3`)
- 已完成场次：**21**，累计代理费用：**CNY 7.6293**

| Run ID | Task | Cond | State | Calls (Err) | Imgs (Uniq) | 1st Img / Orig (s) | Wall (s) | RTF | CPU (s) | Peak RSS (MB) | Proxy CNY | Summary |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| `T01_static_readout__C` | `T01_static_readout` | `C` | `completed` | 15 (0) | 50 (43) | 10.569 / 10.569 | 212.535 | 8.856 | 16.422 | 368.855 | 0.2633 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T01_static_readout__C\auto_summary.json` |
| `T01_static_readout__P1` | `T01_static_readout` | `P1` | `completed` | 16 (0) | 14 (14) | 8.311 / None | 197.298 | 8.221 | 34.062 | 494.469 | 0.3062 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T01_static_readout__P1\auto_summary.json` |
| `T01_static_readout__P2` | `T01_static_readout` | `P2` | `completed` | 17 (0) | 19 (10) | 18.152 / None | 115.828 | 4.826 | 223.234 | 764.5 | 0.2366 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T01_static_readout__P2\auto_summary.json` |
| `T02_corner_indicator__C` | `T02_corner_indicator` | `C` | `completed` | 24 (1) | 28 (28) | 14.003 / 14.003 | 207.282 | 8.637 | 50.922 | 877.629 | 0.2732 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T02_corner_indicator__C\auto_summary.json` |
| `T02_corner_indicator__P1` | `T02_corner_indicator` | `P1` | `completed` | 22 (1) | 20 (18) | 7.784 / None | 198.742 | 8.281 | 30.359 | 480.473 | 0.2761 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T02_corner_indicator__P1\auto_summary.json` |
| `T02_corner_indicator__P2` | `T02_corner_indicator` | `P2` | `completed` | 25 (1) | 11 (7) | 16.707 / None | 313.338 | 13.056 | 139.391 | 2278.062 | 0.3985 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T02_corner_indicator__P2\auto_summary.json` |
| `T12_m01_open_observation__C` | `T12_m01_open_observation` | `C` | `completed` | 11 (0) | 15 (15) | 17.287 / 17.287 | 123.109 | 5.13 | 15.016 | 442.434 | 0.1766 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T12_m01_open_observation__C\auto_summary.json` |
| `T12_m01_open_observation__P1` | `T12_m01_open_observation` | `P1` | `completed` | 20 (0) | 16 (16) | 11.415 / None | 160.453 | 6.686 | 16.922 | 450.66 | 0.2483 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T12_m01_open_observation__P1\auto_summary.json` |
| `T12_m01_open_observation__P2` | `T12_m01_open_observation` | `P2` | `completed` | 36 (1) | 24 (21) | 143.421 / None | 348.598 | 14.525 | 142.969 | 611.312 | 0.3344 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T12_m01_open_observation__P2\auto_summary.json` |
| `T07a_endpoints_active__C` | `T07a_endpoints_active` | `C` | `completed` | 17 (1) | 51 (48) | 16.329 / 16.329 | 283.194 | 14.16 | 31.453 | 804.992 | 0.3046 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T07a_endpoints_active__C\auto_summary.json` |
| `T07a_endpoints_active__P1` | `T07a_endpoints_active` | `P1` | `completed` | 17 (0) | 13 (12) | 11.21 / None | 210.653 | 10.533 | 27.875 | 635.305 | 0.2566 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T07a_endpoints_active__P1\auto_summary.json` |
| `T07a_endpoints_active__P2` | `T07a_endpoints_active` | `P2` | `completed` | 23 (1) | 23 (14) | 23.497 / None | 235.388 | 11.769 | 87.297 | 611.828 | 0.2827 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T07a_endpoints_active__P2\auto_summary.json` |
| `T07b_endpoints_control__C` | `T07b_endpoints_control` | `C` | `completed` | 16 (0) | 51 (47) | 11.261 / 11.261 | 120.393 | 6.02 | 19.047 | 408.414 | 0.2083 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T07b_endpoints_control__C\auto_summary.json` |
| `T07b_endpoints_control__P1` | `T07b_endpoints_control` | `P1` | `completed` | 21 (0) | 17 (17) | 26.727 / None | 125.394 | 6.27 | 40.594 | 830.828 | 0.2116 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T07b_endpoints_control__P1\auto_summary.json` |
| `T07b_endpoints_control__P2` | `T07b_endpoints_control` | `P2` | `completed` | 47 (0) | 45 (37) | 17.433 / None | 265.931 | 13.297 | 207.969 | 692.324 | 0.4061 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T07b_endpoints_control__P2\auto_summary.json` |
| `T10_m04_reverse_exit__C` | `T10_m04_reverse_exit` | `C` | `completed` | 24 (0) | 63 (58) | 12.343 / 12.343 | 195.636 | 6.114 | 23.375 | 326.859 | 0.3635 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T10_m04_reverse_exit__C\auto_summary.json` |
| `T10_m04_reverse_exit__P1` | `T10_m04_reverse_exit` | `P1` | `completed` | 20 (0) | 18 (18) | 8.399 / None | 199.496 | 6.234 | 26.203 | 533.562 | 0.3382 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T10_m04_reverse_exit__P1\auto_summary.json` |
| `T10_m04_reverse_exit__P2` | `T10_m04_reverse_exit` | `P2` | `completed` | 26 (0) | 28 (25) | 18.762 / None | 237.001 | 7.406 | 140.562 | 598.602 | 0.3598 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T10_m04_reverse_exit__P2\auto_summary.json` |
| `T11_m09_competing_trajectory__C` | `T11_m09_competing_trajectory` | `C` | `completed` | 50 (0) | 134 (105) | 11.828 / 11.828 | 489.085 | 70.779 | 34.031 | 378.469 | 0.8241 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T11_m09_competing_trajectory__C\auto_summary.json` |
| `T11_m09_competing_trajectory__P1` | `T11_m09_competing_trajectory` | `P1` | `completed` | 40 (0) | 39 (36) | 8.736 / None | 443.303 | 64.154 | 33.547 | 731.598 | 0.5279 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T11_m09_competing_trajectory__P1\auto_summary.json` |
| `T11_m09_competing_trajectory__P2` | `T11_m09_competing_trajectory` | `P2` | `completed` | 72 (2) | 51 (43) | 137.151 / None | 829.611 | 120.059 | 280.047 | 927.363 | 1.0326 | `<LOCAL_VBM01_RUNTIME>/runs_sys_b2\T11_m09_competing_trajectory__P2\auto_summary.json` |

## 7. SO-01 优化回归诊断轨迹 (`<LOCAL_VBM01_RUNTIME>/runs_so01`)

- 候选锁定：`optimization/so01-observation-economy@1925c3a` + `EvidenWeft@3661b42` + `PrediLoom@9e21208` (`P1=0.8.3`, `P2=1.4.3`)
- 已完成场次：**5**，累计代理费用：**CNY 1.7039**（零付费审计报告见 [SO01_EXPERIMENT_REPORT.md](SO01_EXPERIMENT_REPORT.md)、[so01_metrics](../evaluations/so01_metrics/bm01_metrics_report.json)）

| Run ID | Task | Cond | State | Calls (Err) | Imgs (Uniq) | 1st Img / Orig (s) | Wall (s) | RTF | CPU (s) | Peak RSS (MB) | Proxy CNY | Summary |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| `T09_real_bottle_flip__C` | `T09_real_bottle_flip` | `C` | `completed` | 16 (0) | 65 (65) | 12.08 / 12.08 | 307.7 | 44.53 | 12.359 | 327.629 | 0.3722 | `<LOCAL_VBM01_RUNTIME>/runs_so01\T09_real_bottle_flip__C\auto_summary.json` |
| `T11_m09_competing_trajectory__C` | `T11_m09_competing_trajectory` | `C` | `completed` | 16 (0) | 66 (66) | 16.56 / 16.56 | 274.56 | 39.734 | 13.5 | 324.273 | 0.4166 | `<LOCAL_VBM01_RUNTIME>/runs_so01\T11_m09_competing_trajectory__C\auto_summary.json` |
| `T07a_endpoints_active__C` | `T07a_endpoints_active` | `C` | `completed` | 25 (0) | 71 (71) | 17.47 / 17.47 | 315.526 | 15.776 | 25.219 | 391.738 | 0.4767 | `<LOCAL_VBM01_RUNTIME>/runs_so01\T07a_endpoints_active__C\auto_summary.json` |
| `T02_corner_indicator__C` | `T02_corner_indicator` | `C` | `completed` | 9 (0) | 13 (13) | 10.525 / 10.525 | 205.694 | 8.571 | 72.844 | 868.02 | 0.1378 | `<LOCAL_VBM01_RUNTIME>/runs_so01\T02_corner_indicator__C\auto_summary.json` |
| `T12_m01_open_observation__C` | `T12_m01_open_observation` | `C` | `completed` | 23 (0) | 22 (22) | 24.404 / 24.404 | 202.071 | 8.42 | 70.125 | 951.262 | 0.3005 | `<LOCAL_VBM01_RUNTIME>/runs_so01\T12_m01_open_observation__C\auto_summary.json` |
