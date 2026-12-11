# BM02 comparison products and baseline selection / 对照产品与选择依据

[English](#english) · [中文](#中文) · [Benchmark](BENCHMARK.md)

This is a post-publication explanation of the comparison products and the methodological rationale for their inclusion, based on their pinned upstream documentation and the existing BM01/BM02 protocols. It is not a newly frozen pre-registration, market survey, or change to the original experiment.

## English

### Comparison products

| ID | Upstream project | Tested version / source | License | Observation approach |
|---|---|---|---|---|
| P1 | [SAOS-3624/dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) | [0.8.3 / 7fa3d7be](https://github.com/SAOS-3624/dsh-video-storyboard/tree/7fa3d7be93bbadda1699b602486e55bb7a9414eb) | Apache-2.0 | Scene-aware sampling, compact storyboard images, timestamped manifests, targeted zoom and optional transcript-based localization |
| P2 | [oxbshw/watch-skill](https://github.com/oxbshw/watch-skill) | [1.4.3 / f1317c8f](https://github.com/oxbshw/watch-skill/tree/f1317c8fe64744a606c31867b05fbbe3144268c6) | MIT | Persistent video indexing, frame retrieval, OCR/transcripts and timestamped evidence queries, with targeted reinspection |

Storyboard is a native DeepSeek Harness (DSH) plugin. Its pinned implementation combines shot-boundary detection and accumulated visual-change sampling, varying tile sizes with local cut density. An agent can inspect the storyboard and independently request a more detailed temporal window. Watch Skill is a broader agent perception and verification engine with MCP, CLI and other interfaces; its indexed-video workflow supports searching, asking questions and revisiting specific moments. It also offers capture, live and verification functions outside this benchmark's scope. It is not SAOS-3624/dsh-watch-together.

### Why these baselines?

- **Relevant, usable alternatives:** both provide agent-callable video observation and follow-up inspection tools, rather than only a fixed frame sampler or an isolated model. Both can be integrated into the DSH evaluation host.
- **Complementary approaches:** Storyboard emphasizes compact, scene-aware visual representation and economical overview-to-detail inspection. Watch Skill emphasizes persistent multimodal indexing, retrieval and timestamped evidence. Together they offer meaningful contrasts to VisuReach's evidence catalog, source-frame access and goal-conditioned observation.
- **Continuity and auditability:** both were already registered in the [BM01 plugin inventory](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/protocols/PLUGIN_INVENTORY.md) and retained by the [holistic system protocol](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/protocols/SYSTEM_BENCHMARK_PROTOCOL.md); BM02 freezes the same comparator versions and compares complete observation workflows under common tasks and recorded model settings. No claim is made that they are the most popular, universally strongest, or exhaustive alternatives.

Both baselines are allowed to choose their own legitimate observation tools and refine their own inspection. The study does not assume that either lacks autonomous tool use. Results evaluate the selected product configurations, not individual algorithms, all possible tunings, or every feature of the upstream projects.

### Tested configuration and fairness boundaries

- P1 uses the unmodified pinned Storyboard implementation with default configuration, exposing eight native DSH tools. Optional capabilities are subject to the installed environment and local-video tasks.
- P2 uses the pinned Watch Skill engine through its native stdio MCP interface in DSH, not the entire DeepWatch workspace or DSH bundle. The earlier inventory records compatibility and image-delivery reasons for selecting this interface.
- P2's source implementation is unmodified, but the experiment applies a [registry allowlist](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/tools/watch_pure_visual_mcp.py) before MCP startup: 16 of 39 tools remain available. The other 23, including general verification, command/file/HTTP access, capture and live/workspace functions, are excluded from the recorded-video task. This is a deliberate capability restriction, not a claim that the removed tools are intrinsically undesirable. The wrapper and environment adaptations are part of the evaluated configuration.
- General-purpose shell, file access, web search and other answer shortcuts are restricted for all products. Product tools are isolated per process/session; source video, task text and recorded observation route are matched. No cumulative image cap or forced tool sequence is imposed. Isolation concerns the model-visible interface, not an OS sandbox certification. See the [protocol](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/EXPERIMENT_PROTOCOL.md), [version lock](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/EXPERIMENT_LOCK.json) and [isolation report](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/PLUGIN_ISOLATION_REPORT.md).

### Interpretation

The two baselines are selected relevant alternatives, not a representative sample of every video-understanding system. VisuReach's maintainers conduct the benchmark, and independent external validation is still needed. Baseline versions are frozen historical snapshots; later versions and other configurations may behave differently. The comparison does not establish universal superiority. BM02 includes positive results for both baselines as well as limitations and failures of all evaluated systems. Upstream projects are independent; inclusion implies neither affiliation nor endorsement.

## 中文

### 两个对照产品是什么？

| 编号 | 原始项目 | 被测版本与源码 | 许可证 | 主要观察路线 |
|---|---|---|---|---|
| P1 | [SAOS-3624/dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) | [0.8.3 / 7fa3d7be](https://github.com/SAOS-3624/dsh-video-storyboard/tree/7fa3d7be93bbadda1699b602486e55bb7a9414eb) | Apache-2.0 | 镜头感知采样、紧凑分镜图、带时间戳清单、局部放大、可选字幕定位 |
| P2 | [oxbshw/watch-skill](https://github.com/oxbshw/watch-skill) | [1.4.3 / f1317c8f](https://github.com/oxbshw/watch-skill/tree/f1317c8fe64744a606c31867b05fbbe3144268c6) | MIT | 持久化视频索引、帧检索、OCR/转录、带时间戳证据查询与定点回查 |

Storyboard 是 DeepSeek Harness（DSH）的原生视频观察插件。冻结版本结合镜头切点检测与画面变化积分补帧，并根据局部切点密度调整分镜格子尺寸。Agent 可先获取紧凑分镜概览，再自主选择时间区间放大观察。

Watch Skill 是覆盖感知与验证的 Agent 工具引擎，提供 MCP、CLI 等接口。它将视频转为可检索的持久化索引，支持提问、证据检索和指定时刻回看，也包含本次评测范围之外的录制、实时观察与验证功能。注意：此处的 Watch Skill 并非 SAOS-3624 的 dsh-watch-together。

### 为什么选它们？

- **任务与生态相关性：** 两者均提供 Agent 可调用的视频观察与后续回查工具，均能接入 DSH 实验宿主，是具有实际使用价值的完整观察方案，而不是简单固定帧采样器。
- **技术路线互补：** Storyboard 侧重紧凑的镜头感知视觉表达和概览到细节的经济观察；Watch Skill 侧重持久化多模态索引、检索与带时间戳证据。这两条路线可与 VisuReach 的证据目录、原图回源及目标驱动观察构成有意义的对照。
- **研究连续性与可审计性：** 两者早已登记于 [BM01 插件清单](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/protocols/PLUGIN_INVENTORY.md)，并由[整体系统协议](https://github.com/AporiFell/EvidenWeft-Archive/blob/e7735762fd1abdf306a3c689bf4430e86d3575ee/bm01/protocols/SYSTEM_BENCHMARK_PROTOCOL.md)保留为对照；BM02 延续冻结版本，在相同任务和记录的模型配置下比较完整观察流程。这里不声称它们是市场份额最高、普遍最强或穷尽所有替代方案。

两者都允许 Agent 自主选择合法工具和继续回查，不预设其缺少自主性。对比针对被测产品配置，不是独立算法消融、全部可能的调参配置或上游产品的全部功能。

### 实际测试配置与公平性边界

- P1 使用未修改的冻结 Storyboard 实现及默认配置，暴露 8 个原生 DSH 工具。可选能力受实际安装环境和本地视频任务限制。
- P2 使用冻结 Watch Skill 引擎的原生 stdio MCP 接口接入 DSH，而非完整 DeepWatch 工作区或 DSH bundle。此前插件清单记录了选择该接口的兼容性及图像交付原因。
- P2 源码未修改，但实验在 MCP 启动前应用[注册白名单](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/tools/watch_pure_visual_mcp.py)：39 个工具中保留 16 个，排除其他 23 个，包括通用验证、命令/文件/HTTP 访问、录制、实时及工作区功能。这是为限定录像观察任务而实施的能力限制，并非认为被移除的工具本身没有价值。外部启动封装及环境适配属于被测配置的一部分。
- 所有产品均限制通用 Shell、文件访问、网页搜索等非观察解题途径；逐场隔离进程和会话，使用相同视频、任务文本和记录的观察模型路由。不强制指定工具序列或累计收图上限。隔离仅针对模型可见接口，不等于操作系统级沙箱认证。详见[实验协议](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/EXPERIMENT_PROTOCOL.md)、[版本锁](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/EXPERIMENT_LOCK.json)与[隔离报告](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01/PLUGIN_ISOLATION_REPORT.md)。

### 解读边界

本说明为发布后补充的选择依据解释，依据冻结上游文档与已有实验协议，不冒充新增的事前注册、市场调研或原实验修改。两个对照是相关的备选方案，不代表整个视频理解领域。Benchmark 由 VisuReach 维护者组织，仍需独立第三方验证。版本固定为历史快照，新版本及不同配置可能有不同表现。BM02 保留各产品的优势、局限与失败记录，不宣称普遍领先。引用上游项目不意味着合作、隶属或背书。
