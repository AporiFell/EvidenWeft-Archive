# EvidenWeft Archive

<img align="right" src="assets/brand/logo.svg" width="104" alt="EvidenWeft Archive 标识" />

**面向自主、可溯源视频观察的研究证据归档。**

[English](README.md) · [完整基准报告](BENCHMARK.md) · [冻结源报告](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK.md) · [历史归档索引](INDEX.md) · [归档发布](https://github.com/AporiFell/EvidenWeft-Archive/releases)

本仓库保存 VisuReach 研究生态的实验报告、冻结协议、复现工具、负面结果与来源记录。软件源码分别由 [VisuReach](https://github.com/AporiFell/dsh-visureach)、[EvidenWeft](https://github.com/AporiFell/EvidenWeft) 和 [PrediLoom](https://github.com/AporiFell/PrediLoom) 维护。

## BM02 — 自主视频观察基准

**Preview 02 · 63 次正式观察 · 7 项冻结任务 · 4 个视频来源 · 3 个完整产品**

**对照产品与选择依据。** [dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard)（P1，v0.8.3）是采用镜头感知分镜压缩及局部放大的 DSH 原生插件；[watch-skill](https://github.com/oxbshw/watch-skill)（P2，v1.4.3）通过 MCP 提供持久化视频索引、证据检索与回查。两者均支持 Agent 自主选择工具和继续观察，技术路线互补，且延续 BM01 的冻结对照。P1 使用默认配置；P2 使用原生 MCP 引擎，在录像观察隔离规则下开放 39 个工具中的 16 个，并非完整 DeepWatch 工作区。[对照产品、选择依据与公平性边界](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/BASELINES.md#中文)。

| 系统 | 平均受证据支持的事实覆盖率 | 语义 CZ | CZ 且无观测工具错误 | 代理费用（CNY） |
| --- | ---: | ---: | ---: | ---: |
| VisuReach CP04 | 100.0% | 21/21 | 19/21 | ¥8.5630 |
| [Storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) | 98.8% | 20/21 | 13/21 | ¥8.4690 |
| [Watch-skill](https://github.com/oxbshw/watch-skill) | 82.1% | 11/21 | 11/21 | ¥5.8563 |

![完整产品帕累托前沿](https://raw.githubusercontent.com/AporiFell/EvidenWeft-Archive/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_product.svg)

BM02 研究 Agent 如何获取、回查并以视觉证据支撑观察结论，同时考虑成本、时间、工具可靠性与资源开销之间的权衡。这是完整系统基准，而非视觉语言模型排行榜。每个产品运行 21 次；预览共完成计划中的 63/117 次运行，且仅有一段真实短视频。上述结果仅描述冻结任务，不能证明通用视频理解优势。

**费用说明：** 以人民币代理费用为主要经济指标，所有场次按记录的各类 Token、统一冻结单价及汇率计算。[DeepSeek API 采用峰谷定价](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)，实际费用可能随计费时段、价格政策及账户路线而变化。因此该金额仅供相对成本比较参考，并非实际账单或现行报价。[补充 Token 分项及独立前沿](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/TOKEN_USAGE.md)。

**耗时与复现边界：** 除工具耗时外的耗时（含模型等待与端到端总耗时）受网络波动及服务端、宿主等因素影响，仅供参考。工具耗时单独计量，但仍受负载和硬件影响。性能与帕累托前沿仅代表记录条件下的相对表现，不保证绝对指标或相对排序跨环境成立。不保证模型侧与硬件侧复现；算法和工具仅在已记录的受控范围内支持复跑验证。[完整复现与解读说明](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/REPRODUCIBILITY.md#中文)。

| 入口 | 内容 |
| --- | --- |
| [BENCHMARK.md](BENCHMARK.md) | 完整公开报告（英文）：协议、结果、帕累托图、局限性与复现方法 |
| [诊断 JSON](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/PARETO_DIAGNOSTICS.json) | 逐运行坐标与工程诊断前沿 |
| [冻结 BM02 源码](https://github.com/AporiFell/EvidenWeft-Archive/tree/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02) | 权威发布目录与支撑记录 |
| [历史索引](INDEX.md) | 以往研究阶段、归档发布包与校验值 |

## 复现报告

使用冻结源码树，而不是仅供阅读的文档副本：

```sh
git clone https://github.com/AporiFell/EvidenWeft-Archive.git
cd EvidenWeft-Archive
git checkout --detach e78cdabf09af45101ff4cc1f4b5b4337db8edf12
node bm02/benchmark/tools/bm02_publish.mjs
```

该命令使用已归档数据重新生成报告，无需模型调用；它**不会**重新执行原始模型观察实验。

## 归档规则

历史 Release 保存按类别组织的研究记录、校验值及来源记录。参见 [INDEX.md](INDEX.md)、[WORKFLOW.md](WORKFLOW.md) 与 [AGENTS.md](AGENTS.md)。私有视频、凭据及受限制资料不默认允许再次分发；应遵循各数据集及产物的许可证和来源说明。

[VisuReach](https://github.com/AporiFell/dsh-visureach) · [EvidenWeft](https://github.com/AporiFell/EvidenWeft) · [PrediLoom](https://github.com/AporiFell/PrediLoom) · [研究归档](https://github.com/AporiFell/EvidenWeft-Archive)

[分支与版本索引](BRANCH_REGISTRY.md) · [品牌素材](assets/brand/)
