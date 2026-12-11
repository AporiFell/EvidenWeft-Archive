# Reproducibility and interpretation / 复现与解读边界

[English](#english) · [中文](#中文) · [BM02](BENCHMARK.md)

This clarification was added after the frozen BM02 Preview 02 publication. It changes no historical observations, scores, coordinates, figures, or protocol locks.

## English

### Timing, cost and relative performance

- **Non-tool elapsed time, including model wait and end-to-end wall time, is reference-only.** Network fluctuations during testing, provider-side scheduling/load, generation variance and host overhead can affect these measurements. The published records do not isolate or quantify the contribution of network variance. Do not interpret model wait as pure model inference latency or the difference between products as a causal algorithm speedup.
- **Tool wall time is the separately measured interval union**, not the sum of overlapping calls. It is a more direct local engineering indicator, not a hardware-independent guarantee: hardware, OS, dependencies, storage, cache state, concurrency and the workload selected by the agent can change it. Any external service used by a tool may introduce network effects as well. Compare matched inputs and request traces for isolated engineering performance.
- **Hardware-side performance is not guaranteed reproducible.** Absolute time, CPU time, peak RSS, memory and I/O behavior are environment-dependent. All performance numbers and Pareto memberships are descriptive, relative to the recorded tasks, product versions, conditions and runs. Neither absolute metrics nor the relative ordering are guaranteed to transfer to other hardware, providers or workloads.
- Cost is the primary economic metric, calculated from recorded token classes with a common frozen price schedule and exchange rate, not a verified provider bill. [DeepSeek's peak/off-peak API pricing](https://api-docs.deepseek.com/quick_start/pricing/), account route and pricing changes may affect actual charges. Monetary figures are relative reference values under the frozen pricing assumptions only. Token usage is supplementary; model-generated usage may vary.

### Model-side reproducibility

A recorded provider/model route and request settings do not guarantee a frozen backend, deterministic generation, identical tool calls, evidence acquisition, answers, scores, token use or latency. Fresh agent runs may differ even with identical prompts and tool versions. Model-side reproducibility is not guaranteed. The full benchmark measures a complete agent-tool system, not isolated algorithm correctness.

### Algorithm-side reproducibility

Distinguish three scopes:

1. **Publication regeneration:** the pinned publication script can recompute the reported aggregate/diagnostic tables and figures from archived inputs without model calls. This is not a repeat of agent observations or a promise of bit-identical rendering across environments.
2. **Controlled algorithm and tool replay:** deterministic regression and fixed-request replay are supported for the documented cases, given identical source bytes or fixtures, exact code/runtime versions, relevant dependency builds, parameters, seeds where applicable, initial state/cache policy, and request sequence. Compare documented invariants (such as source PTS, candidate sequences and evidence hashes where specified) rather than transient session IDs, paths or timing. This is evidence of scoped reproducibility, not a universal guarantee.
3. **Cross-environment equivalence:** not established. Decoding, floating-point arithmetic, native libraries, threading, random or optional semantic-model operations and hardware differences may affect outputs. Exact hashes or numerical tolerances must be specified and tested per output; no blanket bitwise guarantee is made. Private sources or labels are not necessarily available to third parties. Missing inputs must be reported, not silently substituted.

### Existing evidence (not new validation)

The [B0 configuration](https://github.com/AporiFell/EvidenWeft/blob/main/benchmark/B0.json) pins runtime identity, sampling configuration and random/hash seeds; [workflow](https://github.com/AporiFell/EvidenWeft/blob/main/WORKFLOW.md) documents source hashes and access limits. CP04 [host acceptance](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_HOST_ACCEPTANCE_REPORT.md) records EvidenWeft deterministic regressions 9/9, cache checks 2/2, PrediLoom tests 39/39 and Windows SDK scenarios 9/9. [Semantic regression](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_SEMANTIC_REGRESSION_REPORT.md) records six matched CP03/CP04 historical request traces, 316/316 matching attachment hashes, 303/303 matching original-frame receipts and five matching candidate PTS sequences. These are scoped cross-version consistency checks, not proof of universal same-version determinism. See the [version lock](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json) and [known limits](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_INTEGRATION_REPORT.md), including equal-length PAK corruption and withheld acceptance packages.

## 中文

### 耗时、费用与相对性能

- **除工具耗时外的耗时数据（含模型等待及端到端总耗时）仅供参考。** 测试期间的网络波动、服务端调度或负载、生成差异及宿主开销均可能影响记录。公开记录未独立隔离或量化网络波动的贡献。模型等待时间不是纯模型推理耗时，产品间总耗时差异也不能直接归因为算法加速。
- **工具耗时单独记录，采用工具执行区间并集**，不重复累加并行调用。它更直接反映本地工程开销，但不是与硬件无关的指标：硬件、操作系统、依赖、存储、缓存、并发及 Agent 所选调用负载均可能影响结果。涉及外部服务的工具亦可能受网络影响。隔离工程性能应采用相同输入及固定请求轨迹对照。
- **不保证硬件侧性能可复现。** 绝对耗时、CPU 时间、峰值 RSS、内存及 I/O 表现受运行环境影响。所有性能数据和帕累托前沿归属仅描述当时任务、产品版本、测试条件及实测运行的相对表现，不保证换用硬件、服务方或负载后绝对指标或相对排序仍一致。
- 费用为主要经济指标，按记录的 Token 分项及统一冻结单价、汇率计算。[DeepSeek API 采用峰谷定价](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)，实际费用可能随计费时段、账户路线及价格政策变化。金额仅为冻结计价假设下的相对参考，并非实际账单。Token 用量作为辅助指标，模型生成用量可能不同。

### 模型侧复现

记录服务方、模型路由及请求参数，并不等于锁定后端模型实现或确定性生成。即使提示词和工具版本一致，重新运行 Agent 也可能产生不同的工具调用、证据获取、回答、评分、token 用量及耗时。**不保证模型侧可复现。** 完整产品基准衡量的是 Agent 与工具组成的系统，不是独立算法正确性。

### 算法侧复现

应区分三种范围：

1. **报告重建：** 固定的发布脚本支持从归档输入重新计算汇总、诊断表和图，无需模型调用。这不是重新运行 Agent 实验，也不保证跨环境图表逐字节一致。
2. **受控算法与工具重放：** 对已记录的确定性回归及固定请求轨迹，在源字节或合成夹具、源码/运行时、相关依赖构建、参数、适用的随机种子、初始状态/缓存策略及请求序列一致时，支持受控复跑验证。按已定义的源 PTS、候选序列、证据哈希等不变量检查，而不要求临时会话 ID、路径及耗时相同。这是有限范围的可复现证据，不是无条件保证。
3. **跨环境一致性：** 尚未建立全面保证。解码、浮点运算、原生依赖库、线程调度、随机或可选语义模型操作及硬件差异均可能影响输出。逐位一致或数值容差应针对具体输出定义并验证。部分私有原片及标注未公开，第三方可能不具备完整复跑条件；缺失输入应明确记录，不得静默替代。

### 已有验证证据（非本次新增测试）

[B0 配置](https://github.com/AporiFell/EvidenWeft/blob/main/benchmark/B0.json)固定运行时身份、采样配置、随机种子与哈希种子；[工作流程](https://github.com/AporiFell/EvidenWeft/blob/main/WORKFLOW.md)说明源哈希与素材访问边界。CP04 [宿主验收](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_HOST_ACCEPTANCE_REPORT.md)记录 EvidenWeft 确定性回归 9/9、缓存检查 2/2、PrediLoom 测试 39/39、Windows SDK 场景 9/9。[语义回归](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_SEMANTIC_REGRESSION_REPORT.md)记录 CP03/CP04 六条固定历史请求轨迹对照、316/316 个附件哈希一致、303/303 条原图收据一致、五次候选 PTS 序列一致。这属于限定范围的跨版本一致性验证，并非任意条件下同版本确定性的证明。参见[版本锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_RELEASE_CANDIDATE_LOCK.json)与[已知限制](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/research/isi-integration/ISI_INTEGRATION_REPORT.md)，包括 PAK 等长损坏检测边界和被扣留的验收包。
