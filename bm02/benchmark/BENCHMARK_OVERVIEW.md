# BM02 · 阶段性 Benchmark 总览

- 批次来源：BM02-01, BM02-02, BM02-07, BM02-08
- 正式运行：**63** 场；无效尝试：**2** 次；全部尝试 **65** 次
- 代理费用合计：**CNY 22.888254**；实际支付费用：**unknown**
- 本文件由 `tools/bm02_benchmark_all.py` 从各批次机器可读结果生成，不含手工录入
- 本阶段为只读整理；BM02-08 的 18 场为本轮新增，前 45 场未重跑、未改分

## 1. 覆盖范围

### 1.1 视频

| 素材 | 时长 (s) | 帧数 | 来源 | 类型 |
|---|---:|---:|---|---|
| `M01_static_board` | 24.00 | 600 | synthetic_controlled | static panel |
| `M02_micro_transient` | 30.00 | 750 | synthetic_controlled | transient with distractor |
| `M08_long_monitor` | 240.00 | 2400 | synthetic_controlled | long monitoring feed |
| `M09_real_bottle_flip` | 6.91 | 208 | real_cc_by_sa_4 | real handheld action |

### 1.2 任务与观察需求

| 任务 | 批次 | 素材 | 时长 (s) | 观察需求 |
|---|---|---|---:|---|
| `T01_static_readout` | BM02-01 | `M01_static_board` | 24.00 | static_information、localization |
| `T02_corner_indicator` | BM02-01 | `M01_static_board` | 24.00 | process_tracing、reverse_localization |
| `T12_m01_open_observation` | BM02-01 | `M01_static_board` | 24.00 | open_observation |
| `T03_micro_transient` | BM02-02 | `M02_micro_transient` | 30.00 | transient_micro_change、distractor_rejection |
| `T08_long_localization` | BM02-07 | `M08_long_monitor` | 240.00 | long_video_localization、distractor_rejection |
| `T09_real_bottle_flip` | BM02-08 | `M09_real_bottle_flip` | 6.91 | real_video、occlusion_unobservable |
| `T11_m09_competing_trajectory` | BM02-08 | `M09_real_bottle_flip` | 6.91 | competing_hypotheses、same_video_multi_goal |

### 1.3 覆盖口径的区分（重要）

- 已覆盖视频**类型**：4 段（3 段受控合成 + 1 段公开真实拍摄）
- 已覆盖视频**时长**：6.91–240.0 秒
- 已覆盖观察需求：competing_hypotheses, distractor_rejection, localization, long_video_localization, occlusion_unobservable, open_observation, process_tracing, real_video, reverse_localization, same_video_multi_goal, static_information, transient_micro_change

> Video type coverage and video duration coverage are different axes. The three M01 tasks share one video, so they are one video type and one duration, not three independent capability coverages. Duration span is 6.91-240 s, i.e. 34x, but that is a range, not a set of independent samples.

**尚未覆盖**：关系演化、独立排除验证、运镜变化。

## 2. 逐任务结果

| 任务 | 产品 | 场次 | 理解均值 | 理解 min–max | CZ | CZ-tool0 | 墙钟中位 (s) | 费用中位 (CNY) | 费用合计 |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| `T01 static` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 89.6 | 0.2747 | 0.7499 |
| `T01 static` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 112.1 | 0.2782 | 0.8318 |
| `T01 static` | **P2** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 69.8 | 0.1226 | 0.4373 |
| `T02 corner` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 87.7 | 0.2655 | 0.7186 |
| `T02 corner` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 149.5 | 0.3742 | 1.1036 |
| `T02 corner` | **P2** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 210.1 | 0.3666 | 1.1124 |
| `T12 open` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 91.4 | 0.2504 | 0.7679 |
| `T12 open` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 124.5 | 0.2939 | 0.8912 |
| `T12 open` | **P2** | 3 | 0.78 | 0.33–1.00 | 2/3 | 2/3 | 118.2 | 0.2070 | 0.7119 |
| `T03 transient` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 196.9 | 0.4607 | 1.5265 |
| `T03 transient` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 2/3 | 317.5 | 0.5333 | 1.6377 |
| `T03 transient` | **P2** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 202.1 | 0.2962 | 0.9063 |
| `T08 long` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 248.1 | 0.3104 | 0.9166 |
| `T08 long` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 0/3 | 167.9 | 0.2547 | 0.8446 |
| `T08 long` | **P2** | 3 | 0.67 | 0.67–0.67 | 0/3 | 0/3 | 255.4 | 0.3643 | 0.9934 |
| `T09 bottle` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 2/3 | 372.2 | 0.5428 | 1.9037 |
| `T09 bottle` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 2/3 | 246.2 | 0.4010 | 1.3224 |
| `T09 bottle` | **P2** | 3 | 1.00 | 1.00–1.00 | 3/3 | 3/3 | 196.5 | 0.2785 | 0.8284 |
| `T11 competing` | **C** | 3 | 1.00 | 1.00–1.00 | 3/3 | 2/3 | 342.6 | 0.7343 | 1.9798 |
| `T11 competing` | **P1** | 3 | 1.00 | 1.00–1.00 | 3/3 | 1/3 | 305.9 | 0.6100 | 1.8375 |
| `T11 competing` | **P2** | 3 | 0.56 | 0.33–0.67 | 0/3 | 0/3 | 171.1 | 0.2726 | 0.8665 |

### 2.1 三轮逐轮实际结果

| 任务 | 产品 | 轮 | 理解 | 墙钟 (s) | 费用 (CNY) | CZ | CZ-tool0 |
|---|---|---:|---:|---:|---:|---|---|
| `T01 static` | **C** | R1 | 1.00 | 89.6 | 0.1886 | 是 | 是 |
| `T01 static` | **C** | R2 | 1.00 | 105.8 | 0.2865 | 是 | 是 |
| `T01 static` | **C** | R3 | 1.00 | 88.4 | 0.2747 | 是 | 是 |
| `T01 static` | **P1** | R1 | 1.00 | 161.4 | 0.3917 | 是 | 是 |
| `T01 static` | **P1** | R2 | 1.00 | 112.1 | 0.2782 | 是 | 是 |
| `T01 static` | **P1** | R3 | 1.00 | 66.8 | 0.1619 | 是 | 是 |
| `T01 static` | **P2** | R1 | 1.00 | 56.1 | 0.0906 | 是 | 是 |
| `T01 static` | **P2** | R2 | 1.00 | 69.8 | 0.1226 | 是 | 是 |
| `T01 static` | **P2** | R3 | 1.00 | 134.3 | 0.2242 | 是 | 是 |
| `T02 corner` | **C** | R1 | 1.00 | 78.2 | 0.1823 | 是 | 是 |
| `T02 corner` | **C** | R2 | 1.00 | 87.7 | 0.2655 | 是 | 是 |
| `T02 corner` | **C** | R3 | 1.00 | 111.6 | 0.2707 | 是 | 是 |
| `T02 corner` | **P1** | R1 | 1.00 | 149.5 | 0.3742 | 是 | 是 |
| `T02 corner` | **P1** | R2 | 1.00 | 128.2 | 0.2881 | 是 | 是 |
| `T02 corner` | **P1** | R3 | 1.00 | 181.6 | 0.4413 | 是 | 是 |
| `T02 corner` | **P2** | R1 | 1.00 | 223.9 | 0.4345 | 是 | 是 |
| `T02 corner` | **P2** | R2 | 1.00 | 177.2 | 0.3113 | 是 | 是 |
| `T02 corner` | **P2** | R3 | 1.00 | 210.1 | 0.3666 | 是 | 是 |
| `T12 open` | **C** | R1 | 1.00 | 106.9 | 0.2776 | 是 | 是 |
| `T12 open` | **C** | R2 | 1.00 | 76.5 | 0.2504 | 是 | 是 |
| `T12 open` | **C** | R3 | 1.00 | 91.4 | 0.2399 | 是 | 是 |
| `T12 open` | **P1** | R1 | 1.00 | 124.5 | 0.3311 | 是 | 是 |
| `T12 open` | **P1** | R2 | 1.00 | 137.5 | 0.2939 | 是 | 是 |
| `T12 open` | **P1** | R3 | 1.00 | 122.2 | 0.2662 | 是 | 是 |
| `T12 open` | **P2** | R1 | 0.33 | 106.7 | 0.1897 | 否 | 否 |
| `T12 open` | **P2** | R2 | 1.00 | 179.3 | 0.3152 | 是 | 是 |
| `T12 open` | **P2** | R3 | 1.00 | 118.2 | 0.2070 | 是 | 是 |
| `T03 transient` | **C** | R1 | 1.00 | 168.1 | 0.4148 | 是 | 是 |
| `T03 transient` | **C** | R2 | 1.00 | 259.9 | 0.6510 | 是 | 是 |
| `T03 transient` | **C** | R3 | 1.00 | 196.9 | 0.4607 | 是 | 是 |
| `T03 transient` | **P1** | R1 | 1.00 | 268.8 | 0.4451 | 是 | 是 |
| `T03 transient` | **P1** | R2 | 1.00 | 375.2 | 0.6593 | 是 | 是 |
| `T03 transient` | **P1** | R3 | 1.00 | 317.5 | 0.5333 | 是 | 否 |
| `T03 transient` | **P2** | R1 | 1.00 | 142.1 | 0.2302 | 是 | 是 |
| `T03 transient` | **P2** | R2 | 1.00 | 258.0 | 0.3798 | 是 | 是 |
| `T03 transient` | **P2** | R3 | 1.00 | 202.1 | 0.2962 | 是 | 是 |
| `T08 long` | **C** | R1 | 1.00 | 271.8 | 0.2783 | 是 | 是 |
| `T08 long` | **C** | R2 | 1.00 | 154.3 | 0.3104 | 是 | 是 |
| `T08 long` | **C** | R3 | 1.00 | 248.1 | 0.3279 | 是 | 是 |
| `T08 long` | **P1** | R1 | 1.00 | 240.8 | 0.3907 | 是 | 否 |
| `T08 long` | **P1** | R2 | 1.00 | 122.4 | 0.1992 | 是 | 否 |
| `T08 long` | **P1** | R3 | 1.00 | 167.9 | 0.2547 | 是 | 否 |
| `T08 long` | **P2** | R1 | 0.67 | 168.2 | 0.1589 | 否 | 否 |
| `T08 long` | **P2** | R2 | 0.67 | 255.4 | 0.3643 | 否 | 否 |
| `T08 long` | **P2** | R3 | 0.67 | 365.8 | 0.4702 | 否 | 否 |
| `T09 bottle` | **C** | R1 | 1.00 | 372.2 | 0.5428 | 是 | 是 |
| `T09 bottle` | **C** | R2 | 1.00 | 532.5 | 0.8460 | 是 | 否 |
| `T09 bottle` | **C** | R3 | 1.00 | 305.5 | 0.5149 | 是 | 是 |
| `T09 bottle` | **P1** | R1 | 1.00 | 231.4 | 0.4010 | 是 | 是 |
| `T09 bottle` | **P1** | R2 | 1.00 | 345.8 | 0.5321 | 是 | 否 |
| `T09 bottle` | **P1** | R3 | 1.00 | 246.2 | 0.3894 | 是 | 是 |
| `T09 bottle` | **P2** | R1 | 1.00 | 196.5 | 0.2785 | 是 | 是 |
| `T09 bottle` | **P2** | R2 | 1.00 | 227.2 | 0.2964 | 是 | 是 |
| `T09 bottle` | **P2** | R3 | 1.00 | 167.0 | 0.2535 | 是 | 是 |
| `T11 competing` | **C** | R1 | 1.00 | 342.6 | 0.7343 | 是 | 是 |
| `T11 competing` | **C** | R2 | 1.00 | 444.6 | 0.7814 | 是 | 否 |
| `T11 competing` | **C** | R3 | 1.00 | 292.4 | 0.4641 | 是 | 是 |
| `T11 competing` | **P1** | R1 | 1.00 | 305.9 | 0.4584 | 是 | 是 |
| `T11 competing` | **P1** | R2 | 1.00 | 377.3 | 0.7691 | 是 | 否 |
| `T11 competing` | **P1** | R3 | 1.00 | 279.2 | 0.6100 | 是 | 否 |
| `T11 competing` | **P2** | R1 | 0.67 | 171.1 | 0.2498 | 否 | 否 |
| `T11 competing` | **P2** | R2 | 0.33 | 166.9 | 0.2726 | 否 | 否 |
| `T11 competing` | **P2** | R3 | 0.67 | 220.8 | 0.3441 | 否 | 否 |

> 共 63 行，与正式运行总数 63 一致。

## 3. 三轮稳定性

| 任务 | 产品 | 墙钟极差 (s) | 费用极差 (CNY) | 最快单场 | 最省单场 | 是否同场 |
|---|---|---:|---:|---|---|---|
| `T01 static` | **C** | 17.4 | 0.0979 | R3 | R1 | **否** |
| `T01 static` | **P1** | 94.6 | 0.2298 | R3 | R3 | 是 |
| `T01 static` | **P2** | 78.2 | 0.1336 | R1 | R1 | 是 |
| `T02 corner` | **C** | 33.4 | 0.0884 | R1 | R1 | 是 |
| `T02 corner` | **P1** | 53.5 | 0.1532 | R2 | R2 | 是 |
| `T02 corner` | **P2** | 46.7 | 0.1231 | R2 | R2 | 是 |
| `T12 open` | **C** | 30.5 | 0.0377 | R2 | R3 | **否** |
| `T12 open` | **P1** | 15.3 | 0.0649 | R3 | R3 | 是 |
| `T12 open` | **P2** | 72.7 | 0.1255 | R1 | R1 | 是 |
| `T03 transient` | **C** | 91.8 | 0.2363 | R1 | R1 | 是 |
| `T03 transient` | **P1** | 106.4 | 0.2142 | R1 | R1 | 是 |
| `T03 transient` | **P2** | 115.9 | 0.1496 | R1 | R1 | 是 |
| `T08 long` | **C** | 117.5 | 0.0495 | R2 | R1 | **否** |
| `T08 long` | **P1** | 118.4 | 0.1915 | R2 | R2 | 是 |
| `T08 long` | **P2** | 197.6 | 0.3113 | R1 | R1 | 是 |
| `T09 bottle` | **C** | 227.0 | 0.3311 | R3 | R3 | 是 |
| `T09 bottle` | **P1** | 114.4 | 0.1427 | R1 | R3 | **否** |
| `T09 bottle` | **P2** | 60.2 | 0.0429 | R3 | R3 | 是 |
| `T11 competing` | **C** | 152.2 | 0.3174 | R3 | R3 | 是 |
| `T11 competing` | **P1** | 98.1 | 0.3107 | R3 | R1 | **否** |
| `T11 competing` | **P2** | 53.9 | 0.0943 | R2 | R1 | **否** |

> `否` 表示该产品最快与最省来自不同轮次。**不得**把一方的最快时间与另一方的最低费用
> 拼成一个不存在的运行。上表因此分别列出两个真实场次。

## 4. 时间分解（区间并集口径）

| 任务 | 产品 | 模型等待均值 (s) | 工具并集均值 (s) |
|---|---|---:|---:|
| `T01 static` | **C** | 68.9 | 24.1 |
| `T01 static` | **P1** | 98.8 | 13.0 |
| `T01 static` | **P2** | 50.8 | 28.1 |
| `T02 corner` | **C** | 63.8 | 27.0 |
| `T02 corner` | **P1** | 129.2 | 22.3 |
| `T02 corner` | **P2** | 136.6 | 59.3 |
| `T12 open` | **C** | 76.0 | 14.0 |
| `T12 open` | **P1** | 112.4 | 14.0 |
| `T12 open` | **P2** | 94.3 | 32.4 |
| `T03 transient` | **C** | 186.6 | 20.2 |
| `T03 transient` | **P1** | 287.6 | 31.4 |
| `T03 transient` | **P2** | 162.8 | 31.3 |
| `T08 long` | **C** | 123.9 | 99.1 |
| `T08 long` | **P1** | 151.5 | 23.8 |
| `T08 long` | **P2** | 229.4 | 25.0 |
| `T09 bottle` | **C** | 391.3 | 10.4 |
| `T09 bottle` | **P1** | 262.9 | 10.0 |
| `T09 bottle` | **P2** | 167.3 | 22.7 |
| `T11 competing` | **C** | 347.7 | 10.4 |
| `T11 competing` | **P1** | 305.1 | 14.1 |
| `T11 competing` | **P2** | 153.8 | 24.7 |

> 工具时间使用区间并集，不是累加求和。累计与并集之差是并行重叠，不是额外耗时。

## 5. 证据与资源

### 5.1 证据

| 任务 | 产品 | 工具调用均值 | 回查尝试均值 |
|---|---|---:|---:|
| `T01 static` | **C** | 20.3 | 11.0 |
| `T01 static` | **P1** | 18.7 | 14.7 |
| `T01 static` | **P2** | 19.0 | 5.0 |
| `T02 corner` | **C** | 14.3 | 7.3 |
| `T02 corner` | **P1** | 35.7 | 31.3 |
| `T02 corner` | **P2** | 44.7 | 5.0 |
| `T12 open` | **C** | 16.0 | 9.0 |
| `T12 open` | **P1** | 22.3 | 16.3 |
| `T12 open` | **P2** | 32.0 | 8.7 |
| `T03 transient` | **C** | 24.7 | 9.0 |
| `T03 transient` | **P1** | 47.3 | 36.3 |
| `T03 transient` | **P2** | 17.0 | 4.0 |
| `T08 long` | **C** | 18.3 | 8.3 |
| `T08 long` | **P1** | 19.7 | 10.3 |
| `T08 long` | **P2** | 56.0 | 16.0 |
| `T09 bottle` | **C** | 29.3 | 13.3 |
| `T09 bottle` | **P1** | 30.7 | 27.7 |
| `T09 bottle` | **P2** | 21.7 | 19.3 |
| `T11 competing` | **C** | 23.0 | 12.7 |
| `T11 competing` | **P1** | 33.0 | 31.0 |
| `T11 competing` | **P2** | 19.7 | 18.3 |

### 5.2 计算资源

| 任务 | 产品 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) | 可用场次 |
|---|---|---:|---:|---|
| `T01 static` | **C** | 32.33 | 769.3 | 3/3 |
| `T01 static` | **P1** | 26.71 | 576.8 | 2/3 |
| `T01 static` | **P2** | 93.05 | 557.4 | 3/3 |
| `T02 corner` | **C** | 39.64 | 750.8 | 3/3 |
| `T02 corner` | **P1** | 68.13 | 1065.0 | 3/3 |
| `T02 corner` | **P2** | 220.83 | 696.1 | 3/3 |
| `T12 open` | **C** | 22.86 | 507.3 | 3/3 |
| `T12 open` | **P1** | 44.37 | 691.1 | 3/3 |
| `T12 open` | **P2** | 118.05 | 528.8 | 3/3 |
| `T03 transient` | **C** | 35.06 | 583.2 | 3/3 |
| `T03 transient` | **P1** | 91.74 | 1158.5 | 3/3 |
| `T03 transient` | **P2** | 137.96 | 601.5 | 3/3 |
| `T08 long` | **C** | 106.56 | 845.3 | 3/3 |
| `T08 long` | **P1** | 49.01 | 817.3 | 3/3 |
| `T08 long` | **P2** | 213.17 | 734.3 | 3/3 |
| `T09 bottle` | **C** | 21.02 | 334.9 | 3/3 |
| `T09 bottle` | **P1** | 21.57 | 865.3 | 3/3 |
| `T09 bottle` | **P2** | 61.19 | 561.7 | 3/3 |
| `T11 competing` | **C** | 71.10 | 863.1 | 3/3 |
| `T11 competing` | **P1** | 75.66 | 1074.9 | 3/3 |
| `T11 competing` | **P2** | 61.11 | 559.7 | 3/3 |

> CPU/RSS 缺失的场次标 —，不估算。可用场次数列显式给出。

## 6. 可靠性

| 批次 | 正式运行 | 自然完成 | 无效尝试 |
|---|---:|---:|---:|
| BM02-01 | 27 | 27 | 1 |
| BM02-02 | 9 | 9 | 1 |
| BM02-07 | 9 | 9 | 0 |
| BM02-08 | 18 | 18 | 0 |

- `T01_static_readout__P1__R1` attempt 1（BM02-01）：归因 `runner_fault`，完整保留，不计入结果统计
- `T03_micro_transient__C__R2` attempt 1（BM02-02）：归因 `model_failure`，完整保留，不计入结果统计

## 7. 逐任务帕累托前沿（S / Z / CZ / CZ-tool0）

前沿按 `(理解↑, 墙钟↓, 费用↓)` 逐任务求解。**不使用跨任务合并的单场前沿宣布产品排名。**

| 任务 | 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---|---:|---:|---:|
| `T01 static` | S | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| `T01 static` | Z | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| `T01 static` | CZ | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| `T02 corner` | S | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| `T02 corner` | Z | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| `T02 corner` | CZ | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| `T12 open` | S | `T12_m01_open_observation__C__R2` | C | 1.00 | 76.5 | 0.2504 |
| `T12 open` | S | `T12_m01_open_observation__C__R3` | C | 1.00 | 91.4 | 0.2399 |
| `T12 open` | S | `T12_m01_open_observation__P2__R3` | P2 | 1.00 | 118.2 | 0.2070 |
| `T12 open` | S | `T12_m01_open_observation__P2__R1` | P2 | 0.33 | 106.7 | 0.1897 |
| `T12 open` | Z | `T12_m01_open_observation__C__R2` | C | 1.00 | 76.5 | 0.2504 |
| `T12 open` | Z | `T12_m01_open_observation__C__R3` | C | 1.00 | 91.4 | 0.2399 |
| `T12 open` | Z | `T12_m01_open_observation__P2__R3` | P2 | 1.00 | 118.2 | 0.2070 |
| `T12 open` | CZ | `T12_m01_open_observation__C__R2` | C | 1.00 | 76.5 | 0.2504 |
| `T12 open` | CZ | `T12_m01_open_observation__C__R3` | C | 1.00 | 91.4 | 0.2399 |
| `T12 open` | CZ | `T12_m01_open_observation__P2__R3` | P2 | 1.00 | 118.2 | 0.2070 |
| `T03 transient` | S | `T03_micro_transient__P2__R1` | P2 | 1.00 | 142.1 | 0.2302 |
| `T03 transient` | Z | `T03_micro_transient__P2__R1` | P2 | 1.00 | 142.1 | 0.2302 |
| `T03 transient` | CZ | `T03_micro_transient__P2__R1` | P2 | 1.00 | 142.1 | 0.2302 |
| `T08 long` | S | `T08_long_localization__P1__R2` | P1 | 1.00 | 122.4 | 0.1992 |
| `T08 long` | S | `T08_long_localization__P2__R1` | P2 | 0.67 | 168.2 | 0.1589 |
| `T08 long` | Z | `T08_long_localization__P1__R2` | P1 | 1.00 | 122.4 | 0.1992 |
| `T08 long` | Z | `T08_long_localization__P2__R1` | P2 | 0.67 | 168.2 | 0.1589 |
| `T08 long` | CZ | `T08_long_localization__P1__R2` | P1 | 1.00 | 122.4 | 0.1992 |
| `T09 bottle` | S | `T09_real_bottle_flip__P2__R3` | P2 | 1.00 | 167.0 | 0.2535 |
| `T09 bottle` | Z | `T09_real_bottle_flip__P2__R3` | P2 | 1.00 | 167.0 | 0.2535 |
| `T09 bottle` | CZ | `T09_real_bottle_flip__P2__R3` | P2 | 1.00 | 167.0 | 0.2535 |
| `T11 competing` | S | `T11_m09_competing_trajectory__P1__R3` | P1 | 1.00 | 279.2 | 0.6100 |
| `T11 competing` | S | `T11_m09_competing_trajectory__C__R3` | C | 1.00 | 292.4 | 0.4641 |
| `T11 competing` | S | `T11_m09_competing_trajectory__P1__R1` | P1 | 1.00 | 305.9 | 0.4584 |
| `T11 competing` | S | `T11_m09_competing_trajectory__P2__R1` | P2 | 0.67 | 171.1 | 0.2498 |
| `T11 competing` | S | `T11_m09_competing_trajectory__P2__R2` | P2 | 0.33 | 166.9 | 0.2726 |
| `T11 competing` | Z | `T11_m09_competing_trajectory__P1__R3` | P1 | 1.00 | 279.2 | 0.6100 |
| `T11 competing` | Z | `T11_m09_competing_trajectory__C__R3` | C | 1.00 | 292.4 | 0.4641 |
| `T11 competing` | Z | `T11_m09_competing_trajectory__P1__R1` | P1 | 1.00 | 305.9 | 0.4584 |
| `T11 competing` | Z | `T11_m09_competing_trajectory__P2__R1` | P2 | 0.67 | 171.1 | 0.2498 |
| `T11 competing` | Z | `T11_m09_competing_trajectory__P2__R2` | P2 | 0.33 | 166.9 | 0.2726 |
| `T11 competing` | CZ | `T11_m09_competing_trajectory__P1__R3` | P1 | 1.00 | 279.2 | 0.6100 |
| `T11 competing` | CZ | `T11_m09_competing_trajectory__C__R3` | C | 1.00 | 292.4 | 0.4641 |
| `T11 competing` | CZ | `T11_m09_competing_trajectory__P1__R1` | P1 | 1.00 | 305.9 | 0.4584 |

### 7.1 CZ-tool0 诊断

| 任务 | CZ 场次 | CZ-tool0 场次 | CZ 中因工具错误被排除的场次 |
|---|---:|---:|---|
| `T01 static` | 9 | 9 | — |
| `T02 corner` | 9 | 9 | — |
| `T12 open` | 8 | 8 | — |
| `T03 transient` | 9 | 8 | — |
| `T08 long` | 6 | 3 | T08_long_localization__P1__R2 |
| `T09 bottle` | 9 | 7 | — |
| `T11 competing` | 6 | 3 | T11_m09_competing_trajectory__P1__R3 |

> **CZ-tool0 是独立可靠性诊断，不替换 CZ**，也不用于否定竞争产品在原始前沿中的优势。
> 语义零错误与工具执行零错误是两件不同的事。

## 8. 同视频异目标

BM02-08 的 T09 与 T11 共用同一段 6.91 s 实拍视频。详见
`bm02/08/SAME_VIDEO_MULTI_GOAL_ANALYSIS.md`。要点：

- 三个产品都在 T11 上改变了输出结构（从描述动作转为逐假设裁决）。
- T11 上 C 与 P1 新增了用空间遮挡关系反驳假设的论证；T09 没有。
- 但这种适配**没有转化为可测量的理解分差**，因为 T09 的冻结事实集已被全部满足。
- 不得以工具调用差异直接证明自主性或理解能力提升。

## 9. 待仲裁与限制

详见 `BENCHMARK_LIMITATIONS.md`。
