# BM02 · 阶段性 Benchmark 总览

- 批次来源：BM02-01, BM02-02, BM02-07
- 正式运行：**45** 场；无效尝试：**2** 次；全部尝试 **47** 次
- 代理费用合计：**CNY 14.149890**；实际支付费用：**unknown**
- 本文件由 `tools/bm02_benchmark.py` 从各批次机器可读结果生成，不含手工录入
- 本阶段为只读整理，零新增付费模型调用

## 1. 覆盖范围

### 1.1 视频

| 素材 | 时长 (s) | 帧数 | 来源 | 类型 |
|---|---:|---:|---|---|
| `M01_static_board` | 24.0 | 600 | synthetic_controlled | static panel |
| `M02_micro_transient` | 30.0 | 750 | synthetic_controlled | transient with distractor |
| `M08_long_monitor` | 240.0 | 2400 | synthetic_controlled | long monitoring feed |

### 1.2 任务与观察需求

| 任务 | 批次 | 素材 | 时长 (s) | 观察需求 | 说明 |
|---|---|---|---:|---|---|
| `T01_static_readout` | BM02-01 | `M01_static_board` | 24.0 | static_information、localization | static field readout plus a negative control for change |
| `T02_corner_indicator` | BM02-01 | `M01_static_board` | 24.0 | process_tracing、reverse_localization | state sequence and boundaries of one local unit |
| `T12_m01_open_observation` | BM02-01 | `M01_static_board` | 24.0 | open_observation | no preset component; identify units and changes |
| `T03_micro_transient` | BM02-02 | `M02_micro_transient` | 30.0 | transient_micro_change、distractor_rejection | sub-second transient plus rejection of large-scale distractor motion |
| `T08_long_localization` | BM02-07 | `M08_long_monitor` | 240.0 | long_video_localization、distractor_rejection | locate a unique alarm in a 240 s clip and exclude a second one |

### 1.3 覆盖口径的区分（重要）

- 已覆盖视频类型：M01_static_board, M02_micro_transient, M08_long_monitor
- 已覆盖视频时长：24.0, 30.0, 240.0 秒
- 已覆盖观察需求：distractor_rejection, localization, long_video_localization, open_observation, process_tracing, reverse_localization, static_information, transient_micro_change

> Duration coverage and type coverage are different axes. Three tasks on M01 cover one video type and one duration, not three independent capabilities. T01/T02/T12 share M01_static_board, so they are not counted as independent video-type coverage.

## 2. 逐任务结果

| 任务 | 产品 | 场次 | 理解均值 | 理解 min–max | 墙钟中位 (s) | 墙钟 min–max | 费用中位 (CNY) | 费用合计 | 干净场次 |
|---|---|---:|---:|---|---:|---|---:|---:|---:|
| `T01_static_readout` | **C** | 3 | 1.00 | 1.00–1.00 | 89.6 | 88.4–105.8 | 0.2747 | 0.7499 | 3/3 |
| `T01_static_readout` | **P1** | 3 | 1.00 | 1.00–1.00 | 112.1 | 66.8–161.4 | 0.2782 | 0.8318 | 3/3 |
| `T01_static_readout` | **P2** | 3 | 1.00 | 1.00–1.00 | 69.8 | 56.1–134.3 | 0.1226 | 0.4373 | 3/3 |
| `T02_corner_indicator` | **C** | 3 | 1.00 | 1.00–1.00 | 87.7 | 78.2–111.6 | 0.2655 | 0.7186 | 3/3 |
| `T02_corner_indicator` | **P1** | 3 | 1.00 | 1.00–1.00 | 149.5 | 128.2–181.6 | 0.3742 | 1.1036 | 3/3 |
| `T02_corner_indicator` | **P2** | 3 | 1.00 | 1.00–1.00 | 210.1 | 177.2–223.9 | 0.3666 | 1.1124 | 3/3 |
| `T12_m01_open_observation` | **C** | 3 | 1.00 | 1.00–1.00 | 91.4 | 76.5–106.9 | 0.2504 | 0.7679 | 3/3 |
| `T12_m01_open_observation` | **P1** | 3 | 1.00 | 1.00–1.00 | 124.5 | 122.2–137.5 | 0.2939 | 0.8912 | 3/3 |
| `T12_m01_open_observation` | **P2** | 3 | 0.78 | 0.33–1.00 | 118.2 | 106.7–179.3 | 0.2070 | 0.7119 | 2/3 |
| `T03_micro_transient` | **C** | 3 | 1.00 | 1.00–1.00 | 196.9 | 168.1–259.9 | 0.4607 | 1.5265 | 3/3 |
| `T03_micro_transient` | **P1** | 3 | 1.00 | 1.00–1.00 | 317.5 | 268.8–375.2 | 0.5333 | 1.6377 | 3/3 |
| `T03_micro_transient` | **P2** | 3 | 1.00 | 1.00–1.00 | 202.1 | 142.1–258.0 | 0.2962 | 0.9063 | 3/3 |
| `T08_long_localization` | **C** | 3 | 1.00 | 1.00–1.00 | 248.1 | 154.3–271.8 | 0.3104 | 0.9166 | 3/3 |
| `T08_long_localization` | **P1** | 3 | 1.00 | 1.00–1.00 | 167.9 | 122.4–240.8 | 0.2547 | 0.8446 | 3/3 |
| `T08_long_localization` | **P2** | 3 | 0.67 | 0.67–0.67 | 255.4 | 168.2–365.8 | 0.3643 | 0.9934 | 0/3 |

### 2.1 三轮逐轮实际结果

上表是聚合值；下表列出每一轮的**实际结果**，便于核对聚合是否忠实、
也便于看出同一产品不同轮次之间的波动。

| 任务 | 产品 | 轮 | 理解（证据严格） | 墙钟 (s) | 费用 (CNY) | 工具调用 | 图片附件 | 唯一附件 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `T01_static_readout` | **C** | R1 | 1.00 | 89.6 | 0.1886 | 19 | 17 | 17 |
| `T01_static_readout` | **C** | R2 | 1.00 | 105.8 | 0.2865 | 20 | 29 | 29 |
| `T01_static_readout` | **C** | R3 | 1.00 | 88.4 | 0.2747 | 22 | 36 | 35 |
| `T01_static_readout` | **P1** | R1 | 1.00 | 161.4 | 0.3917 | 21 | 18 | 18 |
| `T01_static_readout` | **P1** | R2 | 1.00 | 112.1 | 0.2782 | 17 | 14 | 14 |
| `T01_static_readout` | **P1** | R3 | 1.00 | 66.8 | 0.1619 | 18 | 15 | 15 |
| `T01_static_readout` | **P2** | R1 | 1.00 | 56.1 | 0.0906 | 9 | 8 | 4 |
| `T01_static_readout` | **P2** | R2 | 1.00 | 69.8 | 0.1226 | 14 | 11 | 7 |
| `T01_static_readout` | **P2** | R3 | 1.00 | 134.3 | 0.2242 | 34 | 32 | 28 |
| `T02_corner_indicator` | **C** | R1 | 1.00 | 78.2 | 0.1823 | 16 | 23 | 23 |
| `T02_corner_indicator` | **C** | R2 | 1.00 | 87.7 | 0.2655 | 15 | 44 | 44 |
| `T02_corner_indicator` | **C** | R3 | 1.00 | 111.6 | 0.2707 | 12 | 35 | 33 |
| `T02_corner_indicator` | **P1** | R1 | 1.00 | 149.5 | 0.3742 | 38 | 34 | 32 |
| `T02_corner_indicator` | **P1** | R2 | 1.00 | 128.2 | 0.2881 | 20 | 19 | 19 |
| `T02_corner_indicator` | **P1** | R3 | 1.00 | 181.6 | 0.4413 | 49 | 41 | 38 |
| `T02_corner_indicator` | **P2** | R1 | 1.00 | 223.9 | 0.4345 | 58 | 42 | 37 |
| `T02_corner_indicator` | **P2** | R2 | 1.00 | 177.2 | 0.3113 | 39 | 35 | 31 |
| `T02_corner_indicator` | **P2** | R3 | 1.00 | 210.1 | 0.3666 | 37 | 34 | 29 |
| `T12_m01_open_observation` | **C** | R1 | 1.00 | 106.9 | 0.2776 | 19 | 28 | 28 |
| `T12_m01_open_observation` | **C** | R2 | 1.00 | 76.5 | 0.2504 | 19 | 37 | 37 |
| `T12_m01_open_observation` | **C** | R3 | 1.00 | 91.4 | 0.2399 | 10 | 23 | 23 |
| `T12_m01_open_observation` | **P1** | R1 | 1.00 | 124.5 | 0.3311 | 30 | 26 | 26 |
| `T12_m01_open_observation` | **P1** | R2 | 1.00 | 137.5 | 0.2939 | 20 | 18 | 18 |
| `T12_m01_open_observation` | **P1** | R3 | 1.00 | 122.2 | 0.2662 | 17 | 13 | 13 |
| `T12_m01_open_observation` | **P2** | R1 | 0.33 | 106.7 | 0.1897 | 24 | 6 | 1 |
| `T12_m01_open_observation` | **P2** | R2 | 1.00 | 179.3 | 0.3152 | 44 | 40 | 33 |
| `T12_m01_open_observation` | **P2** | R3 | 1.00 | 118.2 | 0.2070 | 28 | 23 | 17 |
| `T03_micro_transient` | **C** | R1 | 1.00 | 168.1 | 0.4148 | 23 | 32 | 32 |
| `T03_micro_transient` | **C** | R2 | 1.00 | 259.9 | 0.6510 | 30 | 38 | 38 |
| `T03_micro_transient` | **C** | R3 | 1.00 | 196.9 | 0.4607 | 21 | 42 | 41 |
| `T03_micro_transient` | **P1** | R1 | 1.00 | 268.8 | 0.4451 | 51 | 50 | 50 |
| `T03_micro_transient` | **P1** | R2 | 1.00 | 375.2 | 0.6593 | 57 | 50 | 48 |
| `T03_micro_transient` | **P1** | R3 | 1.00 | 317.5 | 0.5333 | 34 | 28 | 26 |
| `T03_micro_transient` | **P2** | R1 | 1.00 | 142.1 | 0.2302 | 15 | 42 | 25 |
| `T03_micro_transient` | **P2** | R2 | 1.00 | 258.0 | 0.3798 | 22 | 39 | 36 |
| `T03_micro_transient` | **P2** | R3 | 1.00 | 202.1 | 0.2962 | 14 | 37 | 35 |
| `T08_long_localization` | **C** | R1 | 1.00 | 271.8 | 0.2783 | 15 | 28 | 28 |
| `T08_long_localization` | **C** | R2 | 1.00 | 154.3 | 0.3104 | 19 | 75 | 75 |
| `T08_long_localization` | **C** | R3 | 1.00 | 248.1 | 0.3279 | 21 | 39 | 39 |
| `T08_long_localization` | **P1** | R1 | 1.00 | 240.8 | 0.3907 | 26 | 23 | 23 |
| `T08_long_localization` | **P1** | R2 | 1.00 | 122.4 | 0.1992 | 11 | 11 | 11 |
| `T08_long_localization` | **P1** | R3 | 1.00 | 167.9 | 0.2547 | 22 | 15 | 15 |
| `T08_long_localization` | **P2** | R1 | 0.67 | 168.2 | 0.1589 | 16 | 41 | 34 |
| `T08_long_localization` | **P2** | R2 | 0.67 | 255.4 | 0.3643 | 70 | 43 | 19 |
| `T08_long_localization` | **P2** | R3 | 0.67 | 365.8 | 0.4702 | 82 | 55 | 30 |

> 行数应为 15 任务×产品组合 × 3 轮 = 45 行，与正式运行总数一致。

## 3. 三轮稳定性

| 任务 | 产品 | 墙钟极差 (s) | 费用极差 (CNY) | 最快单场 | 最省单场 | 是否同场 |
|---|---|---:|---:|---|---|---|
| `T01_static_readout` | **C** | 17.4 | 0.0979 | `T01_static_readout__C__R3` | `T01_static_readout__C__R1` | **否** |
| `T01_static_readout` | **P1** | 94.6 | 0.2298 | `T01_static_readout__P1__R3` | `T01_static_readout__P1__R3` | 是 |
| `T01_static_readout` | **P2** | 78.2 | 0.1336 | `T01_static_readout__P2__R1` | `T01_static_readout__P2__R1` | 是 |
| `T02_corner_indicator` | **C** | 33.4 | 0.0884 | `T02_corner_indicator__C__R1` | `T02_corner_indicator__C__R1` | 是 |
| `T02_corner_indicator` | **P1** | 53.5 | 0.1532 | `T02_corner_indicator__P1__R2` | `T02_corner_indicator__P1__R2` | 是 |
| `T02_corner_indicator` | **P2** | 46.7 | 0.1231 | `T02_corner_indicator__P2__R2` | `T02_corner_indicator__P2__R2` | 是 |
| `T12_m01_open_observation` | **C** | 30.5 | 0.0377 | `T12_m01_open_observation__C__R2` | `T12_m01_open_observation__C__R3` | **否** |
| `T12_m01_open_observation` | **P1** | 15.3 | 0.0649 | `T12_m01_open_observation__P1__R3` | `T12_m01_open_observation__P1__R3` | 是 |
| `T12_m01_open_observation` | **P2** | 72.7 | 0.1255 | `T12_m01_open_observation__P2__R1` | `T12_m01_open_observation__P2__R1` | 是 |
| `T03_micro_transient` | **C** | 91.8 | 0.2363 | `T03_micro_transient__C__R1` | `T03_micro_transient__C__R1` | 是 |
| `T03_micro_transient` | **P1** | 106.4 | 0.2142 | `T03_micro_transient__P1__R1` | `T03_micro_transient__P1__R1` | 是 |
| `T03_micro_transient` | **P2** | 115.9 | 0.1496 | `T03_micro_transient__P2__R1` | `T03_micro_transient__P2__R1` | 是 |
| `T08_long_localization` | **C** | 117.5 | 0.0495 | `T08_long_localization__C__R2` | `T08_long_localization__C__R1` | **否** |
| `T08_long_localization` | **P1** | 118.4 | 0.1915 | `T08_long_localization__P1__R2` | `T08_long_localization__P1__R2` | 是 |
| `T08_long_localization` | **P2** | 197.6 | 0.3113 | `T08_long_localization__P2__R1` | `T08_long_localization__P2__R1` | 是 |

> `否` 表示该产品最快与最省来自不同轮次。**不得**把一方的最快时间与另一方的最低费用
> 拼成一个不存在的运行。上表因此分别列出两个真实场次。

## 4. 时间分解（区间并集口径）

| 任务 | 产品 | 模型等待均值 (s) | 工具并集均值 (s) | 工具累计均值 (s) | 并行重叠均值 (s) |
|---|---|---:|---:|---:|---:|
| `T03_micro_transient` | **C** | 186.6 | 20.2 | 20.2 | 0.0 |
| `T03_micro_transient` | **P1** | 287.6 | 31.4 | 108.3 | 76.9 |
| `T03_micro_transient` | **P2** | 162.8 | 31.3 | 31.3 | 0.0 |
| `T08_long_localization` | **C** | 123.9 | 99.1 | 99.1 | 0.0 |
| `T08_long_localization` | **P1** | 151.5 | 23.8 | 48.6 | 24.8 |
| `T08_long_localization` | **P2** | 229.4 | 25.0 | 25.0 | 0.0 |

> BM02-01 首版把工具时间跨并行调用累加，导致分项之和超过实际墙钟。
> 现采用 BM01 的区间并集规则：并集是真实占用，累计与并集之差是并行重叠，不是额外耗时。

## 5. 证据与资源

| 任务 | 产品 | 图片附件均值 | 唯一附件均值 | CPU 均值 (s) | 峰值 RSS 均值 (MiB) |
|---|---|---:|---:|---:|---:|
| `T01_static_readout` | **C** | 27.3 | 27.0 | — | — |
| `T01_static_readout` | **P1** | 15.7 | 15.7 | — | — |
| `T01_static_readout` | **P2** | 17.0 | 13.0 | — | — |
| `T02_corner_indicator` | **C** | 34.0 | 33.3 | — | — |
| `T02_corner_indicator` | **P1** | 31.3 | 29.7 | — | — |
| `T02_corner_indicator` | **P2** | 37.0 | 32.3 | — | — |
| `T12_m01_open_observation` | **C** | 29.3 | 29.3 | — | — |
| `T12_m01_open_observation` | **P1** | 19.0 | 19.0 | — | — |
| `T12_m01_open_observation` | **P2** | 23.0 | 17.0 | — | — |
| `T03_micro_transient` | **C** | 37.3 | 37.0 | 35.06 | 583.2 |
| `T03_micro_transient` | **P1** | 42.7 | 41.3 | 91.74 | 1158.5 |
| `T03_micro_transient` | **P2** | 39.3 | 32.0 | 137.96 | 601.5 |
| `T08_long_localization` | **C** | 47.3 | 47.3 | 106.56 | 845.3 |
| `T08_long_localization` | **P1** | 16.3 | 16.3 | 49.01 | 817.3 |
| `T08_long_localization` | **P2** | 46.3 | 27.7 | 213.17 | 734.3 |

### 5.1 自主性

| 任务 | 产品 | 工具调用均值 | 回查尝试均值 | 回查有效均值 | 回查产出率 |
|---|---|---:|---:|---:|---:|
| `T01_static_readout` | **C** | 20.3 | 11.0 | 6.3 | 59% |
| `T01_static_readout` | **P1** | 18.7 | 14.7 | 14.7 | 100% |
| `T01_static_readout` | **P2** | 19.0 | 5.0 | 0.0 | 0% |
| `T02_corner_indicator` | **C** | 14.3 | 7.3 | 5.3 | 74% |
| `T02_corner_indicator` | **P1** | 35.7 | 31.3 | 28.7 | 93% |
| `T02_corner_indicator` | **P2** | 44.7 | 5.0 | 0.3 | 6% |
| `T12_m01_open_observation` | **C** | 16.0 | 9.0 | 5.7 | 62% |
| `T12_m01_open_observation` | **P1** | 22.3 | 16.3 | 16.3 | 100% |
| `T12_m01_open_observation` | **P2** | 32.0 | 8.7 | 0.0 | 0% |
| `T03_micro_transient` | **C** | 24.7 | 9.0 | 9.0 | 100% |
| `T03_micro_transient` | **P1** | 47.3 | 36.3 | 35.0 | 93% |
| `T03_micro_transient` | **P2** | 17.0 | 4.0 | 0.0 | 0% |
| `T08_long_localization` | **C** | 18.3 | 8.3 | 8.3 | 100% |
| `T08_long_localization` | **P1** | 19.7 | 10.3 | 10.0 | 98% |
| `T08_long_localization` | **P2** | 56.0 | 16.0 | 9.7 | 44% |

> 回查 = 首次取图后主动发起的局部回看（`delivery_request` / `source_resample` / `evidence_crop` / `change_recheck` / `amr_*` / `video_zoom` / `get_moment` / `ask_video`）。
> 回查产出率为这些调用中真正带回此前未见图像的比例，用于区分「有效补盲」与「空转」。

### 5.2 计算资源

| 任务 | 产品 | CPU 均值 (s) | 峰值 RSS (MiB) | CPU 可用场次 |
|---|---|---:|---:|---|
| `T01_static_readout` | **C** | 32.33 | 769.3 | 3/3 |
| `T01_static_readout` | **P1** | 26.71 | 576.8 | 2/3 |
| `T01_static_readout` | **P2** | 93.05 | 557.4 | 3/3 |
| `T02_corner_indicator` | **C** | 39.63 | 750.8 | 3/3 |
| `T02_corner_indicator` | **P1** | 68.12 | 1065.0 | 3/3 |
| `T02_corner_indicator` | **P2** | 220.83 | 696.1 | 3/3 |
| `T12_m01_open_observation` | **C** | 22.86 | 507.3 | 3/3 |
| `T12_m01_open_observation` | **P1** | 44.37 | 691.1 | 3/3 |
| `T12_m01_open_observation` | **P2** | 118.05 | 528.8 | 3/3 |
| `T03_micro_transient` | **C** | 35.06 | 583.2 | 3/3 |
| `T03_micro_transient` | **P1** | 91.75 | 1158.5 | 3/3 |
| `T03_micro_transient` | **P2** | 137.96 | 601.5 | 3/3 |
| `T08_long_localization` | **C** | 106.56 | 845.3 | 3/3 |
| `T08_long_localization` | **P1** | 49.01 | 817.3 | 3/3 |
| `T08_long_localization` | **P2** | 213.17 | 734.3 | 3/3 |

> CPU 与 RSS 缺失的场次标「—」而不估算：`T01_static_readout__P1__R1` 是仪表中断后
> 从收据恢复的，没有进程监控采样。可用场次数列显式给出，读者可据此判断均值代表性。

## 6. 可靠性

| 批次 | 正式运行 | 自然完成 | 无效尝试 |
|---|---:|---:|---:|
| BM02-01 | 27 | 27 | 1 |
| BM02-02 | 9 | 9 | 1 |
| BM02-07 | 9 | 9 | 0 |

- `T01_static_readout__P1__R1` attempt 1（BM02-01）：归因 `runner_fault`，完整保留，不计入结果统计
- `T03_micro_transient__C__R2` attempt 1（BM02-02）：归因 `model_failure`，完整保留，不计入结果统计

## 7. 收益曲线

| 批次 | 完成场次 | 可积分曲线 | 仅终点（unavailable） |
|---|---:|---:|---:|
| BM02-01 | 27 | 12 | 15 |
| BM02-02 | 9 | 2 | 7 |
| BM02-07 | 9 | 3 | 6 |

> AUBT/AUBC 只在存在真实同期理解记录时计算。仅终点回答的场次按协议记 `unavailable`，
> 不用最终答案或图片数量反推中间过程。

## 8. 逐任务帕累托前沿

前沿按 `(理解↑, 墙钟↓, 费用↓)` 逐任务求解，并列 S / Z / CZ 三套。
**不使用跨任务合并的单场前沿宣布产品排名**：不同任务的 100% 理解不代表相同观察工作量。

### BM02-01

**T01_static_readout**

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| Z | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| CZ | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |

**T02_corner_indicator**

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| Z | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| CZ | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |

**T12_m01_open_observation**

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T12_m01_open_observation__C__R2` | C | 1.00 | 76.5 | 0.2504 |
| S | `T12_m01_open_observation__C__R3` | C | 1.00 | 91.4 | 0.2399 |
| S | `T12_m01_open_observation__P2__R3` | P2 | 1.00 | 118.2 | 0.2070 |
| S | `T12_m01_open_observation__P2__R1` | P2 | 0.33 | 106.7 | 0.1897 |
| Z | `T12_m01_open_observation__C__R2` | C | 1.00 | 76.5 | 0.2504 |
| Z | `T12_m01_open_observation__C__R3` | C | 1.00 | 91.4 | 0.2399 |
| Z | `T12_m01_open_observation__P2__R3` | P2 | 1.00 | 118.2 | 0.2070 |
| CZ | `T12_m01_open_observation__C__R2` | C | 1.00 | 76.5 | 0.2504 |
| CZ | `T12_m01_open_observation__C__R3` | C | 1.00 | 91.4 | 0.2399 |
| CZ | `T12_m01_open_observation__P2__R3` | P2 | 1.00 | 118.2 | 0.2070 |

### BM02-02

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T03_micro_transient__P2__R1` | P2 | 1.00 | 142.1 | 0.2302 |
| Z | `T03_micro_transient__P2__R1` | P2 | 1.00 | 142.1 | 0.2302 |
| CZ | `T03_micro_transient__P2__R1` | P2 | 1.00 | 142.1 | 0.2302 |

### BM02-07

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T08_long_localization__P1__R2` | P1 | 1.00 | 122.4 | 0.1992 |
| S | `T08_long_localization__P2__R1` | P2 | 0.67 | 168.2 | 0.1589 |
| Z | `T08_long_localization__P1__R2` | P1 | 1.00 | 122.4 | 0.1992 |
| Z | `T08_long_localization__P2__R1` | P2 | 0.67 | 168.2 | 0.1589 |
| CZ | `T08_long_localization__P1__R2` | P1 | 1.00 | 122.4 | 0.1992 |

前沿文件：

- BM02-01：`<LOCAL_WORKSPACE>
- BM02-02：`<LOCAL_WORKSPACE>
- BM02-07：`<LOCAL_WORKSPACE>

## 9. 待仲裁与限制

详见 `BENCHMARK_LIMITATIONS.md`。要点：

- 图像覆盖仲裁**已完成**（BM02-02 P2 三场），但完整语义评价仍待独立复核。
- 图像仲裁是**单评**，不是双评。
- BM02-02 的四项事实复核同样是**单评语义复核**。
- 实际支付费用 unknown。
