# BM02-01 · EXPERIMENT_RESULTS

- 生成时间：2026-12-09T08:02:08+08:00
- 批次：BM02-01 第一批（M01_static_board）
- 计划场次：**27**；完成：**27**；干净零错误完成：**26**
- 累计代理费用（统一峰值定价）：**CNY 7.3247**
- 被反驳主张合计：**1**

## 1. 执行总览

每场实验使用独立操作系统进程、独立冷缓存、同一份原始素材、同一份冻结任务文本、
完全相同的观察模型路由。9/9 零付费隔离预检在任何付费调用之前通过。

| 项目 | 值 |
|---|---|
| 观察模型 | `deepseek-account / deepseek-flash` |
| 推理档位 | `reasoningEffort=max` |
| 输出上限 | `maxTokens=32768` |
| 素材 SHA-256 | `35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1` |
| 实验安全超时 | 1200 s（触发 0 次） |
| 累计 token | 9,699,726 |

## 2. 逐任务 × 逐产品汇总

### T01_static_readout

| 产品 | 场次 | 干净零错误 | 理解均值 | 理解 min/max | 耗时中位 (s) | 耗时 min/max | 费用中位 (CNY) | 费用合计 | 反驳主张 |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|
| **C** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 89.6 | 88.4 / 105.8 | 0.2747 | 0.7499 | 0 |
| **P1** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 112.1 | 66.8 / 161.4 | 0.2782 | 0.8318 | 0 |
| **P2** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 69.8 | 56.1 / 134.3 | 0.1226 | 0.4373 | 0 |

### T02_corner_indicator

| 产品 | 场次 | 干净零错误 | 理解均值 | 理解 min/max | 耗时中位 (s) | 耗时 min/max | 费用中位 (CNY) | 费用合计 | 反驳主张 |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|
| **C** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 87.7 | 78.2 / 111.6 | 0.2655 | 0.7186 | 0 |
| **P1** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 149.5 | 128.2 / 181.6 | 0.3742 | 1.1036 | 0 |
| **P2** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 210.1 | 177.2 / 223.9 | 0.3666 | 1.1124 | 0 |

### T12_m01_open_observation

| 产品 | 场次 | 干净零错误 | 理解均值 | 理解 min/max | 耗时中位 (s) | 耗时 min/max | 费用中位 (CNY) | 费用合计 | 反驳主张 |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|
| **C** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 91.4 | 76.5 / 106.9 | 0.2504 | 0.7679 | 0 |
| **P1** | 3 | 3/3 | 1.00 | 1.00 / 1.00 | 124.5 | 122.2 / 137.5 | 0.2939 | 0.8912 | 0 |
| **P2** | 3 | 2/3 | 0.78 | 0.33 / 1.00 | 118.2 | 106.7 / 179.3 | 0.2070 | 0.7119 | 1 |

## 3. 全部 27 场明细

| Run ID | 产品 | 轮 | 状态 | 干净 | U | 墙钟 (s) | 费用 (CNY) | 工具调用 | 图片 | 唯一图 | 进程记录 |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| `T01_static_readout__C__R1` | C | 1 | completed | ✓ | 1.00 | 89.6 | 0.1886 | 19 | 17 | 17 | endpoint_only |
| `T01_static_readout__P1__R1` | P1 | 1 | completed | ✓ | 1.00 | 161.4 | 0.3917 | 21 | 18 | 18 | endpoint_only |
| `T01_static_readout__P2__R1` | P2 | 1 | completed | ✓ | 1.00 | 56.1 | 0.0906 | 9 | 8 | 4 | dense_contemporaneous_checkpoints |
| `T01_static_readout__P1__R2` | P1 | 2 | completed | ✓ | 1.00 | 112.1 | 0.2782 | 17 | 14 | 14 | dense_contemporaneous_checkpoints |
| `T01_static_readout__P2__R2` | P2 | 2 | completed | ✓ | 1.00 | 69.8 | 0.1226 | 14 | 11 | 7 | dense_contemporaneous_checkpoints |
| `T01_static_readout__C__R2` | C | 2 | completed | ✓ | 1.00 | 105.8 | 0.2865 | 20 | 29 | 29 | dense_contemporaneous_checkpoints |
| `T01_static_readout__P2__R3` | P2 | 3 | completed | ✓ | 1.00 | 134.3 | 0.2242 | 34 | 32 | 28 | endpoint_only |
| `T01_static_readout__C__R3` | C | 3 | completed | ✓ | 1.00 | 88.4 | 0.2747 | 22 | 36 | 35 | dense_contemporaneous_checkpoints |
| `T01_static_readout__P1__R3` | P1 | 3 | completed | ✓ | 1.00 | 66.8 | 0.1619 | 18 | 15 | 15 | endpoint_only |
| `T02_corner_indicator__P1__R1` | P1 | 1 | completed | ✓ | 1.00 | 149.5 | 0.3742 | 38 | 34 | 32 | dense_contemporaneous_checkpoints |
| `T02_corner_indicator__P2__R1` | P2 | 1 | completed | ✓ | 1.00 | 223.9 | 0.4345 | 58 | 42 | 37 | endpoint_only |
| `T02_corner_indicator__C__R1` | C | 1 | completed | ✓ | 1.00 | 78.2 | 0.1823 | 16 | 23 | 23 | dense_contemporaneous_checkpoints |
| `T02_corner_indicator__P2__R2` | P2 | 2 | completed | ✓ | 1.00 | 177.2 | 0.3113 | 39 | 35 | 31 | dense_contemporaneous_checkpoints |
| `T02_corner_indicator__C__R2` | C | 2 | completed | ✓ | 1.00 | 87.7 | 0.2655 | 15 | 44 | 44 | dense_contemporaneous_checkpoints |
| `T02_corner_indicator__P1__R2` | P1 | 2 | completed | ✓ | 1.00 | 128.2 | 0.2881 | 20 | 19 | 19 | endpoint_only |
| `T02_corner_indicator__C__R3` | C | 3 | completed | ✓ | 1.00 | 111.6 | 0.2707 | 12 | 35 | 33 | endpoint_only |
| `T02_corner_indicator__P1__R3` | P1 | 3 | completed | ✓ | 1.00 | 181.6 | 0.4413 | 49 | 41 | 38 | endpoint_only |
| `T02_corner_indicator__P2__R3` | P2 | 3 | completed | ✓ | 1.00 | 210.1 | 0.3666 | 37 | 34 | 29 | endpoint_only |
| `T12_m01_open_observation__P2__R1` | P2 | 1 | completed | ✗ | 0.33 | 106.7 | 0.1897 | 24 | 6 | 1 | endpoint_only |
| `T12_m01_open_observation__C__R1` | C | 1 | completed | ✓ | 1.00 | 106.9 | 0.2776 | 19 | 28 | 28 | endpoint_only |
| `T12_m01_open_observation__P1__R1` | P1 | 1 | completed | ✓ | 1.00 | 124.5 | 0.3311 | 30 | 26 | 26 | endpoint_only |
| `T12_m01_open_observation__C__R2` | C | 2 | completed | ✓ | 1.00 | 76.5 | 0.2504 | 19 | 37 | 37 | sparse_contemporaneous_checkpoints |
| `T12_m01_open_observation__P1__R2` | P1 | 2 | completed | ✓ | 1.00 | 137.5 | 0.2939 | 20 | 18 | 18 | endpoint_only |
| `T12_m01_open_observation__P2__R2` | P2 | 2 | completed | ✓ | 1.00 | 179.3 | 0.3152 | 44 | 40 | 33 | endpoint_only |
| `T12_m01_open_observation__P1__R3` | P1 | 3 | completed | ✓ | 1.00 | 122.2 | 0.2662 | 17 | 13 | 13 | dense_contemporaneous_checkpoints |
| `T12_m01_open_observation__P2__R3` | P2 | 3 | completed | ✓ | 1.00 | 118.2 | 0.2070 | 28 | 23 | 17 | dense_contemporaneous_checkpoints |
| `T12_m01_open_observation__C__R3` | C | 3 | completed | ✓ | 1.00 | 91.4 | 0.2399 | 10 | 23 | 23 | endpoint_only |

## 4. 速度分解（产品级）

| 产品 | 首图延迟均值 (s) | 首图中位 (s) | 模型等待均值 (s) | 工具执行均值 (s) | 模型等待占墙钟 |
|---|---:|---:|---:|---:|---:|
| **C** | 8.39 | 7.70 | 69.5 | 21.7 | 74.9% |
| **P1** | 7.14 | 6.64 | 113.5 | 43.3 | 86.2% |
| **P2** | 16.16 | 15.88 | 93.9 | 39.9 | 66.2% |

墙钟的绝大部分是模型等待而不是工具执行。这符合 BM01 的结论，也说明
跨产品比较不能把工具耗时当作总耗时。

## 5. 资源消耗（产品级）

| 产品 | CPU 均值 (s) | CPU 峰值 (s) | RSS 均值 (MiB) | RSS 峰值 (MiB) | 持久化均值 (B) | 可重建缓存均值 (B) |
|---|---:|---:|---:|---:|---:|---:|
| **C** | 31.61 | 42.66 | 675.8 | 914.6 | 4477321 | 120517412 |
| **P1** | 48.86 | 99.14 | 802.7 | 1755.8 | 2437401 | 0 |
| **P2** | 143.98 | 253.72 | 594.1 | 730.4 | 530334 | 32018585 |

## 6. 证据与自主性

| 产品 | 图片均值 | 重复附件均值 | 盲区回查均值 | 回查有效均值 | 首图后继续工作 |
|---|---:|---:|---:|---:|---:|
| **C** | 30.2 | 0.3 | 9.1 | 5.8 | 9/9 |
| **P1** | 22.0 | 0.6 | 20.8 | 19.9 | 9/9 |
| **P2** | 25.7 | 4.9 | 6.2 | 0.1 | 9/9 |

## 7. 可靠性

| 产品 | 自然完成 | 工具错误合计 | 异常恢复合计 | 路由核验通过 | 收据撕裂 |
|---|---:|---:|---:|---:|---:|
| **C** | 9/9 | 0 | 0 | 9/9 | 0 |
| **P1** | 9/9 | 4 | 3 | 9/9 | 0 |
| **P2** | 9/9 | 0 | 0 | 9/9 | 0 |

## 8. 未完成与异常记录

以下尝试被保留为审计证据，**不计入**任何结果统计：

- `T01_static_readout__P1__R1` attempt 1 — 归因 `runner_fault`；归档于 `invalidated_runs/T01_static_readout__P1__R1__attempt1/`
  - Observation was terminated by the experiment operator mid-turn after the runner's completion classifier was found to mis-parse the host turn/end reason object. The wire shows 20 tool calls and 17 image deliveries but zero assistant output, so no answer exists. No product conclusion may be drawn from this attempt.

27 场正式运行全部自然完成，无超时、无外部服务中断、无模型失败、无产品崩溃。

## 9. 观察路线差异

三个产品的观察路线在结构上不同，这是产品能力差异的直接体现，不是提示词造成的：

- **C**：VisuReach 先绑源（零计算），再按需查询目录提名、局部/全局作用域与需求检索，原图按 exact PTS 直出 1280×720，并可用 `source_resample` 重采区间。
- **P1**：Storyboard 以 `video_probe` 探底后按窗口生成拼图（`video_storyboard` / `video_zoom`），推理主要发生在拼图格子上；单帧放大是它的高分辨率手段。
- **P2**：watch-skill 先 `watch_video` 建立索引与报告，再用 `get_moment` / `ask_video` 拉取片段；返图是 512×288 预览，且去重策略会大幅减少可用帧。

## 10. 费用口径说明

`peak_proxy_cny` 是按互斥 token 分项与固定单价计算的**可比代理费用**，不是服务方账单。
本批次未获取服务方对账单，因此“实际支付费用”一栏留待用户自行核对；
代理费用与资源成本按协议分开记录，免费额度不视为零成本。

| Token 类别 | 数量 | 单价 (USD/1M) |
|---|---:|---:|
| `inputTokens` | 892,147 | 0.30 |
| `cacheReadTokens` | 8,258,048 | 0.006 |
| `cacheWriteTokens` | 0 | 0.30 |
| `outputTokens` | 549,531 | 1.20 |

