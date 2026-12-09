# BM02-01 · EXPERIMENT_PROTOCOL

**批次**：BM02-01（第一批）
**范围**：3 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = 27 场真实 Agent 观察
**素材**：`M01_static_board`（`bm01_static_board.mp4`，1280×720，25 fps，600 帧，24.0 s）
**冻结日期**：2026-12-09（本文件在任何正式实验结果产生之前写定）

---

## 1. 研究问题

BM02 的长期目标是「每类视频 × 八类观察需求 × 三个完整产品 × 三轮独立重复」。
本批次只覆盖 `M01_static_board` 上的三个冻结任务，对应三类观察需求：

| 任务 | 观察需求类型 | 冻结任务文本来源 |
|---|---|---|
| `T01_static_readout` | 定位 / 状态确认（静态字段读取 + 变化否定对照） | `bm01/corpus/TASK_MANIFEST.public.json` |
| `T02_corner_indicator` | 过程追溯 / 反向定位（局部单元状态序列） | 同上 |
| `T12_m01_open_observation` | 开放观察（无预设部件） | 同上 |

研究对象是**完整产品**，不做 VisuReach 内部组件消融，不以某个内部工具的调用率评价产品。

- **C** = VisuReach（VisuReach + EvidenWeft + PrediLoom）
- **P1** = dsh-video-storyboard
- **P2** = watch-skill（纯视觉隔离边界内）

## 2. 冻结版本

| 组件 | 版本 / 提交 |
|---|---|
| VisuReach | `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe`，包 `0.7.0-rc.3`，SHA-256 `e44ecdcd…c3d66` |
| EvidenWeft | `323df669bb806984e18c25b3a75756504d646491`，`0.7.0rc3`，SHA-256 `11555c63…3ffc5` |
| PrediLoom | `9e212088c930bce2e02d24ef74dbc337ab0a0726`，`0.4.0rc1`，SHA-256 `4c94947e…76894c` |
| Storyboard (P1) | `0.8.3`，`7fa3d7be93bbadda1699b602486e55bb7a9414eb` |
| Watch-skill (P2) | `1.4.3`，`f1317c8fe64744a606c31867b05fbbe3144268c6` |
| 素材 | `bm01_static_board.mp4`，SHA-256 `35bfdcd5…2ad2dd1` |

产品实现不修改。工作树不进入产品仓库。

## 3. 隔离设计

### 3.1 结构性隔离（不是提示词约束）

每一场实验 = **一个全新操作系统进程** = **一个新会话** = **一个被测产品**。

用的机制是宿主原生的 **agent preset** 概念：一个 preset 就是一份"这个 Agent 挂哪些插件"的声明。
本批次把它落实到**进程级 composition**：每场的 Cordis patch overlay 只插入该产品的插件行，
其余产品行根本不出现。因为一个进程内只创建一个观察 Agent，该 Agent 能看到的产品工具
集合在结构上等于该产品的完整原生工具面，不可能看到另一个产品。

比"多 preset 同进程切换"更强的一点：同进程切换仍共享一个 host 进程、一份服务注册表和
一份可能的进程级缓存；进程级隔离连这些都不共享。因此隔离在构造上成立，而不是靠 Agent 遵守。

### 3.2 三份产品工具面（实测）

| 产品 | 工具数 | 工具 |
|---|---:|---|
| C | 11 | `video_open`, `catalog_search`, `delivery_request`, `source_resample`, `observation_query`, `observer_guide`, `observation_goal`, `observation_coverage`, `evidence_list`, `requirement_query`, `requirement_expand` |
| P1 | 8 | `video_probe`, `video_storyboard`, `video_index`, `video_locate`, `video_zoom`, `video_subtitles`, `video_danmaku`, `video_help` |
| P2 | 16 | `mcp__watch_skill__` × 16 纯视觉工具（见 3.3） |

### 3.3 Watch-skill 纯视觉工具隔离（沿用 BM01 已建立规则）

watch-skill 1.4.3 原生注册 39 个 MCP 工具，其中 23 个可执行外部命令、读写文件、发起 HTTP、
探测宿主、启动浏览器/实时流捕获。这些能力会让 P2 在不看图的情况下解题，测的就不是视觉观察。
因此 P2 一律经 `tools/watch_pure_visual_mcp.py` 包装启动：在 MCP 注册前从 FastMCP 注册表
剔除 23 个非纯视觉工具，仅保留 16 个录像视觉工具。**不修改 watch-skill 源码**。
`verify_contract`、`loop_*`、`capture*`、`doctor`、`workspace_*`、`*_live` 等全部不可调用，
也不在工具清单中出现——不是"被拒绝"，是"不存在"。

### 3.4 统一禁止的通用能力

无论哪个产品，以下一律禁用（用宿主 composition 的行 id 关闭，不是提示词要求）：

Shell（`bash`/`pwsh`）、通用文件读写与搜索（`fs`/`fs-search`）、网络（`web_search`/`web_fetch`）、
子代理与编排（`subagent*`/`workflow`/`ralph`）、交叉任务记忆（`skill*`/`agent-instructions`）、
目标与计划工具（`goal`/`plan-mode`/`todo`）、实验管理与评价工具、MCP 资源清单
（`mcp-resources`，会暴露第二产品的 surface 元数据）、会话外发镜像（`session-log-deepseek`）、
OTel 遥测、图片卸载。

### 3.5 观察 Agent 得不到什么

不提供：其他产品工具、其他轮次或子代理答案、历史实验结果、评分锁/标准答案、源码、
任意文件读取、Shell、网络搜索、实验管理工具、跨任务经验注入、共享记忆。

### 3.6 隔离验证

正式实验前必须跑完 9 场景零付费预检（`--preflight`）。每个场景断言：
1. 实际 provider 调用拦截数 ≥ 1 且 `paid_model_requests == 0`；
2. 初始工具面不含 24 个禁用通用工具中任一个；
3. 初始工具面不含其他两个产品的任一工具；
4. 产品自身能力探针可用（C：`video_open` 零计算 + 原生帧交付；P1：`video_probe` + dry-run；
   P2：纯视觉工具清单）。
任一断言失败即不得进入正式实验。

## 4. 模型与生成参数

| 项 | 值 |
|---|---|
| 实验管理 Agent | `deepseek-v4.1-flash`（root，本会话） |
| **被测观察 Agent** | `deepseek-account` / **`deepseek-flash`** / `reasoningEffort=max` / `maxTokens=32768` |

**三个产品、三个任务、九轮全部使用完全相同的观察路由。**每场实验在 `request/header`
事件上逐次核对实际 provider、model、reasoningEffort、maxTokens 与锁一致；不一致立即中止该场并记为失败。

与 BM01 的模型配置一致性：BM01 冻结路由同为 `deepseek-account / deepseek-flash /
max / 32768`。本批次沿用同一路由，**不构成独立模型批次**；但主模型标识仍按实际值单独记录，
若后续核验发现漂移，则在 `RESEARCH_STATE.json` 中改标独立批次并禁止把差异归因于产品升级。

## 5. 执行顺序（已冻结）

串行执行，同一时刻只有一个观察进程，避免 CPU/内存/磁盘竞争污染速度维度。

轮换顺序：

| 轮次 | 顺序 |
|---|---|
| 第 1 轮 | C → P1 → P2 |
| 第 2 轮 | P1 → P2 → C |
| 第 3 轮 | P2 → C → P1 |

任务起始产品轮换（执行前固定，非事后选择）：

| 任务 | 起始偏移 |
|---|---|
| `T01_static_readout` | 0（第 1 轮从 C 起） |
| `T02_corner_indicator` | 1（第 1 轮从 P1 起） |
| `T12_m01_open_observation` | 2（第 1 轮从 P2 起） |

完整 27 场顺序见 `RUN_INDEX.json` 的 `plan` 数组，该数组在本文件冻结时即已固化，
且 `bm02_runner.ordered_plan()` 由同一常量生成，不因结果好坏重排。

## 6. 每场实验条件

- 新的观察会话（新 session id、新进程）。
- 独立冷应用缓存：每场自有 `cache/`、`data/`、`watch-data/`、`tmp/`；不复用任何历史运行目录。
- 相同原始素材（同路径、同 SHA-256，逐场核对）。
- 相同任务文本（逐字取自冻结 manifest；prompt 的 SHA-256 记录在 `result.json`）。
- 对应产品的原生合法能力（不改产品、不加提示词工具引导）。
- `frameLimit = 0`，无累计图片上限，不因图片数量自动终止观察。
- 不要求观察 Agent 使用任何特定工具、采样方法、空间范围或观察路线。
- 统一实验安全超时 1200 s（沿用 BM01 机制），触发时记录为 `experiment_safety_watchdog`，
  不归因于产品。

## 7. 提示词构造

```
观察目标视频文件：<素材绝对路径>

观察任务：
<冻结任务文本，逐字>

回答要求：
<冻结 common_answer_instruction，逐字>
```

除此之外不加任何内容。**不**提示工具名、采样建议、预期观察路线、答案要点，
也不提及其他轮次、其他产品或"这是第几轮"。

## 8. 评价框架（沿用 BM01 冻结七维协议 v2.0.1）

1. **Understanding** — 理解质量（受支持事实覆盖、被反驳主张、越界断言、未知保留率、干净完成）
2. **Speed** — 实际速度（墙钟、首次原图延迟、模型等待、工具耗时、RTF）
3. **Cost** — 经济成本（峰值代理费用、token 分项、交互成本）
4. **Evidence** — 证据质量及可追溯性（发现量、PTS 覆盖、交付引证率、最终保留率）
5. **Autonomy** — 观察自主性（补盲尝试、有效补盲、盲区闭环、过程修正、停止合理性）
6. **Reliability** — 可靠性（自然完成率、工具合同失败、引用完整性、异常恢复）
7. **Resources** — 资源消耗（CPU、峰值 RSS、持久化字节、可重建缓存字节）

**统一记录口径**：实际工具调用、模型等待、墙钟、首次原图延迟、图片数量、重复附件、
真实 token 用量、错误、证据引用、CPU、内存、缓存。

实际支付费用与统一定价下的代理费用分开记录；免费额度不意味着资源成本为零。

## 9. 统计口径

三轮重复用于降低单次偶然性的影响，**不宣称由此证明统计显著性**。

逐任务、逐产品汇总：三轮完整零错误成功次数、理解质量均值/最小/最大、实际耗时中位数/最小/最大、
费用中位数及累计费用、观察路线差异、错误及未完成情况、单场帕累托前沿与汇总结果。

保留全部 27 场原始结果：不删除极端值，不因某轮成绩不理想而补跑覆盖。

**失败归因分离**：运行器故障、外部服务中断、模型失败、产品自身失败分别记录，不合并为同一原因。

## 10. 过程指标与帕累托

保留三目标帕累托前沿（理解↑、实际耗时↓、费用↓）：**S** 标准前沿、**Z** 零错误前沿、
**CZ** 完整且零错误前沿。

保留真实收益—时间曲线、收益—成本曲线及 AUBT/AUBC。

**仅在存在真实同期理解记录时计算过程指标**。不从图片数量或最终答案倒推虚构理解过程。
过程可观测性按 BM01 分级（dense / sparse / late-ledger / endpoint-only / incomplete），
并明确标注 ZOH 阶跃保持假设为模型积分假设而非连续观测。

## 11. 评阅

评阅阶段**不使用额外付费模型**。使用冻结规则 + 证据核验 + 独立盲评。
无法可靠判定的内容保留待评阅状态（`pending_review`），不强行给分。

## 12. 持久化与断点恢复

每场结束立即持久化（不等 27 场全跑完）：唯一运行 ID、任务/轮次/产品条件、实际模型与插件版本、
原始会话收据、观察结果、性能/资源/费用/证据记录、完成状态与异常原因。

独立 `RUN_INDEX.json` 维护 `not_started / running / completed / failed / interrupted`。
任何后续会话可依据该索引继续，不重复已完成实验。

每个任务 9 场完成后形成一次持久检查点。

## 13. 禁止事项（本批次自我约束）

不修改冻结产品实现；不做性能优化、新算法研究或模块消融；不切换观察模型；
不调用未授权付费 API；不提前向观察 Agent 透露标准答案或预期路线；不执行本批次之外的任务。
遇影响公平性、隔离性或数据完整性的阻塞，保留已完成结果并停止。
