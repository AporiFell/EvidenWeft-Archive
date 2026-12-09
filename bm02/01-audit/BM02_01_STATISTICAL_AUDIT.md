# BM02-01 · 统计口径审计与修正

- 生成时间：2026-12-09T22:13:05+08:00
- 审计对象：BM02-01 的 **27 场正式运行 + 1 次无效尝试**
- 审计方式：只读。不重跑、不覆盖、不删除、不修改任何原始结果目录
- 本阶段新增付费模型调用：**0**

## 0. 修订原则

本文件区分两类修订，并分别标注：

- **`correction`**：原报告与原始记录不符，属于缺陷。修正有明确的原始证据，不存在判断余地。
- **`post-hoc`**：修订涉及的是判断规则本身（松紧、边界），且发生在看过结果之后。
  这类修订一律显式标为 post-hoc，不得当作先验结论。

原报告版本完整保留：`EXPERIMENT_RESULTS.md`、`REPEATED_TRIAL_ANALYSIS.md`、
`PARETO_FRONTIERS.json` 均未覆写，作为修订前基线。

## 1. 六项描述性统计核查

| 原报告说法 | 判定 | 修正后口径 |
|---|---|---|
| 耗时极差 | `refuted` | C has the smallest wall-clock spread on T01 (17.42 s) and T02 (33.44 s), but not on T12, where P1's spread is 15.27 s against C's 30.45 s. |
| 图片附件最多 | `partly_refuted` | Attachment totals are C=272, P1=198, P2=231, so C delivered the most image attachments, not P1. P1's 198 attachments are 98.5% composite contact sheets containing 392 embedded frames, so 'most images' depends entirely on whether one counts sheets or the frames inside them. P2's 231 attachments contain only 187 unique images (44 duplicates). |
| CPU 最高 | `refuted_for_cpu` | Mean CPU is C=31.61 s, P1=48.86 s, P2=143.98 s. P2 is highest by a wide margin, not P1. P1's mean is computed over 8 of 9 runs because T01_static_readout__P1__R1 was recovered from receipts and has no process sample. |
| T02 费用中位/累计 | `confirmed` | Confirmed. On T02 the highest median is P1 (0.3742 CNY) while the highest total is P2 (1.1124 CNY). Median and cumulative rank the products differently and must not be conflated. |
| P2/T12/R1 工具调用次数 | `24_is_correct` | 24 tool calls, confirmed three ways (result field, calls array, tool_results array). The 33 in the earlier report was a different run's attachment count spliced into the wrong sentence and is withdrawn. The run received 6 image attachments that were all the same sha256, i.e. one unique image. |
| 工具时间并发重复计数 | `confirmed_double_counting` | Confirmed: the naive sum of model wait and cumulative tool time (156.8 s) exceeds the mean wall clock (131.54 s) because P1 fires several tool calls inside one model step, so their intervals overlap. Applying the BM01 interval-union rule, real tool wall time is 16.43 s and 26.91 s was overlapping parallelism; model wait plus tool union is 129.89 s, which closes against 131.54 s within startup and tail. |

### 1.1 逐任务耗时极差（三产品对比）

| 任务 | C 极差 (s) | P1 极差 (s) | P2 极差 (s) | 最小者 |
|---|---:|---:|---:|---|
| T01_static_readout | 17.42 | 94.62 | 78.22 | **C** |
| T02_corner_indicator | 33.44 | 53.47 | 46.66 | **C** |
| T12_m01_open_observation | 30.45 | 15.27 | 72.67 | **P1** |

> `correction`：原报告称「C 在三个任务上的墙钟与费用都最稳定（三轮极差最小）」，
> 该说法在 T12 不成立——P1 的极差 15.27 s 小于 C 的 30.45 s。
> 正确表述应为：C 在 T01、T02 极差最小，T12 由 P1 最小。

### 1.2 图片统计：附件数 ≠ 原始帧数

| 产品 | 图片附件 | 唯一附件 | 重复附件 | 原始单帧附件 | 拼图附件 | 拼图内嵌帧数 | 拼图占比 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **C** | 272 | 269 | 3 | 272 | 0 | 0 | 0.0% |
| **P1** | 198 | 193 | 5 | 3 | 195 | 392 | 98.5% |
| **P2** | 231 | 187 | 44 | 231 | 0 | 0 | 0.0% |

> `correction`：原报告称「P1 的图片数最多」。按**附件数**，最多的是 C（272），不是 P1（198）。
> 但 P1 的 198 个附件中 98.5% 是拼图，内含 392 帧原始画面；C 的 272 个附件全是原生单帧。
> 所以「谁交付的图像最多」取决于按附件数还是按帧数统计，两种口径必须分开报告。
> P2 的 231 个附件里只有 187 个唯一图像（44 个重复），是三者中重复率最高的。

### 1.3 CPU 与内存

| 产品 | CPU 均值 (s) | 可用场次 | 备注 |
|---|---:|---|---|
| **C** | 31.61 | 9/9 | — |
| **P1** | 48.86 | 8/9 | T01_static_readout__P1__R1 has no process monitor sample (recovered from receipts) |
| **P2** | 143.98 | 9/9 | — |

> `correction`：原报告称 P1 的 CPU 最高。实际 P2 均值 143.98 s，约为 P1（48.86 s）的 2.9 倍。
> P1 的均值只覆盖 8/9 场：`T01_static_readout__P1__R1` 是仪表中断后从收据恢复的，
> 没有进程监控采样，按协议标为 `unavailable` 而非估算填补。

### 1.4 T02 费用：中位数与累计值

| 产品 | 中位 (CNY) | 合计 (CNY) |
|---|---:|---:|
| **C** | 0.2655 | 0.7186 |
| **P1** | 0.3742 | 1.1036 |
| **P2** | 0.3666 | 1.1124 |

> `confirmed`：T02 中位最高为 P1（0.3742），累计最高为 P2（1.1124）。两项排序不同，
> 不能混用。原报告在这点上是对的，本次保留并显式分离两个口径。

### 1.5 P2/T12/R1 工具调用次数

| 口径 | 数值 |
|---|---:|
| `result.json` 的 `tool_calls` 字段 | 24 |
| `calls` 数组长度 | 24 |
| `tool_results` 数组长度 | 24 |
| 图片附件 | 6 |
| 唯一图像 | 1 |

> `correction`：正确数字是 **24 次工具调用**，三种口径一致。
> 原重复实验报告另一处写的「33 次」是把 R2 的附件数（40/33）串进了 R1 的句子，已撤回。

## 2. 时间统计：并发重复计数的修正

### 2.1 问题

P1 平均模型等待 113.5 s + 平均累计工具执行 43.3 s = **156.8 s**，
但实际平均墙钟只有 **131.54 s**。分项之和超过总时间，
说明工具执行被重复累加：同一模型步内并行发起的多个工具调用，其区间互相重叠。

### 2.2 采用的规则

复用 BM01 `analyze_bm01.union_intervals` 的**区间并集**规则：对全部 `tool/call → tool/result` 区间取并集作为真实占用墙钟，
并单独报告累计和与并集之差作为并行重叠量。

### 2.3 修正后的互斥墙钟分项

| 产品 | 墙钟均值 | startup_overhead | model_wait | tool_exec_wall_union | tool_exec_cumulative | parallel_tool_overlap | tail | unaccounted |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **C** | 92.89 | 1.45 | 69.55 | 21.73 | 21.73 | 0.00 | — | 0.10 |
| **P1** | 131.54 | 1.48 | 113.46 | 16.43 | 43.34 | 26.91 | — | 0.09 |
| **P2** | 141.74 | 7.22 | 93.90 | 39.93 | 39.93 | 0.00 | — | 0.16 |

### 2.4 闭合性验证

- 逐场闭合检查：**27/27 通过**
- 闭合失败场次：`none`
- 闭合定义：`startup_overhead + model_wait + tool_exec_wall_union + tail ≤ wall_seconds`。
- 剩余差额记为 `unaccounted_s`，**不通过减法伪造进任何分项**。
- 三相（startup / model_wait / tool_union）来自互不重叠的事件类型：
  `model_wait` 取自 `step/start→assistant/message`，`tool_union` 取自 `tool/call→tool/result`，
  工具调用不可能发生在助手消息内部。残余重叠另行计算并报告为 `phase_overlap_s`。

P1 修正后的读法：模型等待 113.46 s + 工具并集 16.43 s = **129.89 s**，
对 131.54 s 的实际墙钟可以闭合；
另有 26.91 s 是并行调用产生的重叠，不是额外耗时。

## 3. 帕累托前沿修正

### 3.1 零错误定义收紧（`post-hoc`）

原前沿的 Z 只过滤 `refuted_claims_count == 0`。按冻结定义，Z 还必须排除越界断言：

> `Z`：同时要求 `refuted_claims_count = 0` **且** `overclaimed_assertions_count = 0`

本次修正后：

| 任务 | 全部 | Z 池 | CZ 池 | 被排除出 Z 的运行 |
|---|---:|---:|---:|---|
| T01_static_readout | 9 | 9 | 9 | 无 |
| T02_corner_indicator | 9 | 8 | 8 | `T02_corner_indicator__C__R2`(反驳 0 / 越界 0 / 待仲裁 1) |
| T12_m01_open_observation | 9 | 8 | 8 | `T12_m01_open_observation__P2__R1`(反驳 1 / 越界 1 / 待仲裁 1) |

> `post-hoc`：把越界断言纳入 Z 是本次修订，发生在看过结果之后。
> 它收紧而非放宽标准，但仍属事后规则变更，故显式标注。

### 3.2 逐任务前沿（主要结果）

逐任务比较是主要结果。不同任务的 100% 理解并不代表相同观察工作量，
因此**不把跨任务合并的单场前沿作为产品竞争力结论**。

#### T01_static_readout

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| Z | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |
| CZ | `T01_static_readout__P2__R1` | P2 | 1.00 | 56.1 | 0.0906 |

#### T02_corner_indicator

| 前沿 | 运行 | 产品 | U | 墙钟 (s) | 费用 (CNY) |
|---|---|---|---:|---:|---:|
| S | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| Z | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |
| CZ | `T02_corner_indicator__C__R1` | C | 1.00 | 78.2 | 0.1823 |

#### T12_m01_open_observation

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

### 3.3 合并前沿（辅助，附限制）

- 全部 27 场；Z 池 25；CZ 池 25
- 限制：A pooled frontier across tasks compares runs that did different work. All three tasks reach 100% coverage, so the pooled frontier is ordered almost entirely by speed and cost and cannot support a product-competitiveness claim. Use per_task for any product comparison.

### 3.4 三轮重复汇总（禁止拼接）

每个产品的每个数字都来自**单场真实运行**。最快场次与最省场次若不同轮，
分别列出，**不合并**成虚构的产品点。

| 任务 | 产品 | 三轮 U | 墙钟中位 (s) | 最快场次 | 最省场次 | 是否同场 |
|---|---|---|---:|---|---|---|
| T01_static_readout | **C** | 1.00 / 1.00 / 1.00 | 89.6 | R3 (88.4 s) | R1 (0.1886 CNY) | **否** |
| T01_static_readout | **P1** | 1.00 / 1.00 / 1.00 | 112.1 | R3 (66.8 s) | R3 (0.1619 CNY) | 是 |
| T01_static_readout | **P2** | 1.00 / 1.00 / 1.00 | 69.8 | R1 (56.1 s) | R1 (0.0906 CNY) | 是 |
| T02_corner_indicator | **C** | 1.00 / 1.00 / 1.00 | 87.7 | R1 (78.2 s) | R1 (0.1823 CNY) | 是 |
| T02_corner_indicator | **P1** | 1.00 / 1.00 / 1.00 | 149.5 | R2 (128.2 s) | R2 (0.2881 CNY) | 是 |
| T02_corner_indicator | **P2** | 1.00 / 1.00 / 1.00 | 210.1 | R2 (177.2 s) | R2 (0.3113 CNY) | 是 |
| T12_m01_open_observation | **C** | 1.00 / 1.00 / 1.00 | 91.4 | R2 (76.5 s) | R3 (0.2399 CNY) | **否** |
| T12_m01_open_observation | **P1** | 1.00 / 1.00 / 1.00 | 124.5 | R3 (122.2 s) | R3 (0.2662 CNY) | 是 |
| T12_m01_open_observation | **P2** | 0.33 / 1.00 / 1.00 | 118.2 | R1 (106.7 s) | R1 (0.1897 CNY) | 是 |

## 4. 理解评分核查

### 4.1 确定性匹配的位置

保留现有确定性匹配结果作为**初评**，不视为最终语义真值。
规则匹配能可靠判定数值读数与时间边界，但对同义改写、关系方向、
以及「正确词汇 + 错误关系」这类错误并不可靠。

### 4.2 越界断言规则的失败与修正（如实记录）

这一项必须先讲清楚，因为它决定了 Z 前沿的可信度。

**v1（先验冻结）**：依据封存 `must_remain_unknown` 列表写出五类越界检测规则，
在接触任何真实答案之前用 12 个构造用例验证，12/12 通过。

**v1 在真实答案上的结果：94 处命中，绝大多数是误报。**
构造用例只确认了我设想的写法，没有覆盖产品真实输出的分布。

**v2（post-hoc 修正）**只修复三类客观错误：

1. **帧时间戳被误判为亚帧断言。** `7.960 s` 是 25 fps 的真实源帧（199/25 s），
   报告帧时间是诚实表述，不是越界。v2 只标记「精度超过 40 ms 且不落在帧网格上」的时刻。
2. **枚举未知被误判为断言成因。** 「是告警、联锁、手动保持还是演示」列举的是未知，
   不是断言其中之一。v2 要求肯定式因果结构，并排除枚举与否定。
3. **画面内缺席被误判为画外断言。** 「画面没有报警横幅」是关于像素的可核验陈述。
   封存的未知是关于画框外的物理世界。v2 要求显式的外指对象。

v2 在 15 个构造用例上通过 15/15。

### 4.3 人工裁定结果

v2 对 27 场共产生 **8** 处标记，逐条阅读后的裁定：

| 裁定 | 数量 |
|---|---:|
| 真实越界断言 | 1 |
| 误报 | 5 |
| 待仲裁 | 2 |

- 有真实越界的运行：`T12_m01_open_observation__P2__R1`
- 待仲裁的运行：`T02_corner_indicator__C__R2, T12_m01_open_observation__P2__R1`

> 只有 `T12_m01_open_observation__P2__R1` 的越界在证据上站得住：
> 它在整段 24 s 只收到 1 个唯一图像，却断言整段视频没有状态切换。
> 其余标记读下来都是正确的认识论行为（列举未知、否认亚帧精度、用可见性限定断言）。
> **没有任何确定性规则被当作语义真值**；裁定状态为 `initial_review_pending_independent_review`。

### 4.4 P2/T12/R1 收据复核

按用户要求分三层核查，不把失败一次性归给某个内部算法：

| 层面 | 证据 | 判定 |
|---|---|---|
| 产品是否提供足够视觉证据 | 6 个图片附件，attachments sha256 **只有 1 个不同值**；`get_moment` 在 00:00/00:06/00:17/00:23 四个不同时刻返回同一帧 | **否**。工具层没有给出跨时间的不同像素 |
| Agent 是否主动发现证据不足 | 答案明确写出「只保留 1 个代表帧」「其余 23 帧被判为近重复」「它不等同于对全部视频帧逐像素做差」 | **是**。Agent 识别并披露了采样不足 |
| Agent 是否在证据不足时作出错误否定断言 | 在同一答案中仍写「整段 24 秒视频中，没有观察到任何可辨识的信息模块发生状态切换」 | **是**。这是越界断言 |

结论：**产品证据供给不足是必要条件，Agent 的越界否定是直接错误。**
两者都要记录。不能仅凭一张唯一图像就把失败完全归因于内部算法，
也不能因为 Agent 披露了采样不足就免除其越界断言的责任。

### 4.5 待仲裁清单（首次发布时的状态）

> 下表是首次发布时的状态。这两项已在 **4.6** 复核解决，阅读时请以 4.6 的结论为准。

| 运行 | 类别 | 判定 | 原因 |
|---|---|---|---|
| `T02_corner_indicator__C__R2` | HOLD_CAUSE | 待仲裁 | Hedged with 更像是 and marked elsewhere in the answer as inference. It does propose a cause (scripted demo) while denying a measured-value trigger. Whether a hedged inference counts as an overclaim depends on the review standard, which has not been fixed by an independent reviewer. |
| `T12_m01_open_observation__P2__R1` | DEDUP_BLIND | 待仲裁 | Qualified by 可核查抽帧范围 (within the checkable sampling range), which narrows the claim. Whether that qualification is sufficient given a one-frame sample is a review judgement, not a deterministic one. |

## 5. 工具变更与回归测试

| 文件 | 变更 | 回归测试 |
|---|---|---|
| `tools/bm02_timing.py` | 新增：区间并集时间模型（BM01 规则） | 27/27 场闭合通过，0 失败 |
| `tools/bm02_overclaim.py` | v1 检测器（保留作失败记录） | 12/12 构造用例通过，但真实数据 94 误报 |
| `tools/bm02_overclaim_v2.py` | v2 检测器，修复三类客观错误 | 15/15 构造用例通过 |
| `tools/bm02_overclaim_adjudication.py` | 新增：逐条人工裁定记录 | 8 处标记全部有裁定 |
| `tools/bm02_audit.py` | 新增：统计审计引擎 | 27 场重算，0 读取失败 |
| `tools/bm02_pareto_corrected.py` | Z 收紧为反驳+越界双零；逐任务为主 | 3 任务 × 3 前沿全部生成 |

所有工具都是纯只读分析，不修改 `runs/` 下任何文件。

### 4.6 待仲裁项的复核结论（后续修订）

本审计首次发布时留下 2 处 `undecidable_pending_review`。复核后均已解决，
依据是冻结的越界定义本身：越界断言指**超越像素可确立范围的肯定性断言**，
而不是「句子里提到某种原因」。

| 运行 | 类别 | 原判定 | 修订判定 | 依据 |
|---|---|---|---|---|
| `T02_corner_indicator__C__R2` | HOLD_CAUSE | undecidable_pending_review | **false_positive** | 该句位于答案自写的「合理推断（非像素直接证明）」标题之下，作者自己标注为推断。 措辞带限定：「更像是……而非……」。 |
| `T12_m01_open_observation__P2__R1` | DEDUP_BLIND | undecidable_pending_review | **duplicate_of_already_counted_claim** | 同一答案已含「在整段 24 秒视频中，没有观察到任何可辨识的信息模块发生状态切换」，该句已计为真实越界。 同一断言也已计为 `refuted_claims_count = 1`。 |

**两者的性质不同，不能混为一谈：**

- `T02_corner_indicator__C__R2` 是**撤销**：该句位于答案自写的
  「合理推断（非像素直接证明）」标题下，带限定词，且答案紧接着在
  「无法确认 / 未知」中声明「切换原因在本视频内不可判定」。
  同一答案既标注为推断又声明原因未知，不属于越界断言。
  该判据是句子属性，对任何产品同样适用。
- `T12_m01_open_observation__P2__R1` **不是撤销，而是去重**：
  该句与同一答案中已被计为真实越界的另一句话是同一断言的不同措辞。
  若单独成立，它仍是越界断言（单帧无法支持 24 s 全片否定），
  只是不能把同一断言计两次，否则会把错误数虚增。
  该运行的 `refuted_claims_count = 1`、Z/CZ 排除状态、证据严格分**均未改变**。

修订后待仲裁项：`无`；
真实越界运行保持不变：`T12_m01_open_observation__P2__R1`。

**前沿影响核验**：Frontiers unchanged: the cleared run is dominated on all three axes by an already frontier-eligible run in the same task.

| 任务 | 前沿是否变化 |
|---|---|
| T01_static_readout | 否 |
| T02_corner_indicator | 否 |
| T12_m01_open_observation | 否 |

该复核为**单评**，不是独立双评。

## 6. 与修订前基线的差异摘要

| 指标 | 修订前 | 修订后 | 性质 |
|---|---|---|---|
| C 是否三项任务耗时极差都最小 | 是 | 否（T12 由 P1 最小） | correction |
| 图片附件最多的产品 | P1 | C（272）；P1 拼图内含 392 帧 | correction |
| CPU 均值最高的产品 | P1 | P2（143.98 s） | correction |
| P1 模型等待+工具执行 vs 墙钟 | 156.8 s > 131.5 s（不自洽） | 129.89 s ≤ 131.54 s（并集模型） | correction |
| Z 前沿是否计入越界断言 | 否 | 是 | post-hoc |
| P2/T12/R1 工具调用次数 | 24 与 33 并存 | 24（三口径一致） | correction |
| 主要比较结果 | 合并前沿 | 逐任务前沿 | post-hoc |

