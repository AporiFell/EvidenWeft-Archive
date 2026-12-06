# VisuReach-BM01: Agent 外部视觉工具专项基准与横向对比协议

Version: `1.0.0-frozen-pre-paid`
Workspace: `<bm01-repo>`
Runtime & Cache Root (short path): `<bm01-workdir>`

## 1. 研究目标与评价原则

VisuReach-BM01 不是传统 VLM 离线视频理解基准。它评价的是**外部视觉观察系统**如何帮助 Agent 在真实工具运行时中自主取得、组织、检索与利用真实视觉证据，并区分以下四类责任边界：

1. **视觉工具缺陷**：采样漏检、索引/检索偏差、接口契约或序列化故障、缓存不一致、图像交付失真或失败。
2. **模型视觉理解缺陷**：关键原图已真实交付且分辨率充足，但模型未能识读像素事实或跨帧误判。
3. **推理缺陷**：单帧识别正确，但跨帧时序、括号、遮挡与因果边界推理错误。
4. **最终整合缺陷**：观察过程中曾获得证据或提出正确判断，最终输出丢失已确认事实或给出过强断言。

**严禁事项**：
- 不因为插件输出了某条计算结果或 OCR/ASR 文本，就假定 Agent 已理解该结果。
- 不因为图片成功交付，就假定模型实际注意到了其中所有细节。
- 不设置任意权重将主指标与辅助指标强行折算为单一总分。
- 观察 Agent 严禁接触 `EVALUATION_LOCK.json`、人工关键帧清单或目标 PTS。
- 历史 IC-01 `siphon-sequence` (`V02`) 仅作为已曝光诊断案例保留在基准说明中，不得冒充独立留出测试。

---

## 2. 基线锁定与实验条件

### 2.1 VisuReach / EvidenWeft / PrediLoom 基点

| 组件 | 仓库 | 锁定版本 / Commit | 实装交付物 |
|---|---|---|---|
| VisuReach (`@local/dsh-video-observer`) | `https://github.com/AporiFell/dsh-visureach` | `c5e5ea8b6b999581538efa67d34dee9ebff805c0` (`fix/ic01-observation-recovery`, `0.7.0-rc.1`) | `<ic01-frozen-ref>/pack/local-dsh-video-observer-0.7.0-rc.1.tgz` -> `<ic01-frozen-ref>/install/node_modules/@local/dsh-video-observer/index.js` |
| EvidenWeft (`evidenweft-runtime`) | `https://github.com/AporiFell/EvidenWeft` | `f00a4b30e39160a1a323eaaa88dd73a52e2348af` (`0.7.0rc1`) | `evidenweft_runtime-0.7.0rc1-py3-none-any.whl` in `<ic01-transition-ref>/frozen/venv` |
| PrediLoom (`prediloom`) | `https://github.com/AporiFell/PrediLoom` | `9e212088c930bce2e02d24ef74dbc337ab0a0726` (`0.4.0rc1`) | `prediloom-0.4.0rc1-py3-none-any.whl` in `<ic01-transition-ref>/frozen/venv` |

### 2.2 实验条件矩阵

| 条件 ID | 对照类型 | 工具面 | 独立隔离 |
|---|---|---|---|
| **A** | 控制变量对照（基础时间导航与原片回查） | VisuReach `experimentCondition: "A"`（7 工具） | 每任务独立会话、独立 `<bm01-workdir>/runs/<run_id>` 存储与缓存 |
| **B** | 控制变量对照（完整 EvidenWeft + VisuReach） | VisuReach `experimentCondition: "B"`（38 工具，不含 PrediLoom） | 同上 |
| **C** | 主系统完整条件（VisuReach + EvidenWeft + PrediLoom） | VisuReach `experimentCondition: "C"`（40 工具，额外开放 `requirement_query` / `requirement_expand`） | 同上 |
| **P1** | 原生产品对照（`dsh-video-storyboard` `0.8.3`） | 官方 DSH 插件原生 8 工具（`video_storyboard`, `video_zoom`, `video_probe`, `video_locate`, `video_subtitles`, `video_index`, `video_danmaku`, `video_help`） | 同上，保留其原生采样/像素/宫格上限，不修改其算法 |
| **P2** | 原生产品对照（`watch-skill` `1.4.3`） | 官方 `watch-skill serve` MCP 服务器（经 `@deepseek-ai/dsh-mcp-client` 接入 DSH，保留全部原生工具与 `Image` 块返回；另记录 `@deepwatch/dsh-bundle` `0.1.4` 兼容性限制） | 同上，保留其 `WATCHSKILL_DATA_DIR` 隔离、512px/100帧/2fps/12图上限等原生默认设置 |

所有条件在第二层真实 Agent 观察中严格统一：
- 同一模型路由与生成配置：`deepseek-account` / `deepseek-flash`，`reasoningEffort: "max"`，`maxTokens: 32768`。
- 同一任务公开提示文本（`TASK_MANIFEST.json`）、同一原片路径与 SHA-256、同一 `1200s` 单次会话看门狗超时。
- 不限制 VisuReach 的累计看图数量（`frameLimit: 0`）；保留各竞争插件原生限制并如实登记。
- 每条观察轨迹使用全新独立 DSH 会话，禁用 `plan-mode`、`llm-retry`、bash/fs/web 等无关工具，确保所有视觉信息均来自待测插件。

---

## 3. 四层基准体系

### 第一层：确定性工具能力（零模型费用）
不调用任何付费模型，在真实 DSH ToolRuntime / MCP 协议与直接插件入口上验证每个条件的原生接口：
1. 视频打开与源绑定；
2. 原始时间 / PTS 定位；
3. 实际图像获取与 PNG/JPEG 编码校验；
4. 未进入初始目录/摘要的帧是否可访问；
5. 局部范围/局部空间重观察能力；
6. 交付图像分辨率、宽高、SHA-256 与像素保真度；
7. 测量计算及证据引用可追溯性；
8. 冷启动 vs 热缓存耗时与缓存一致性；
9. 异常输入（不存在路径、越界时间、非法参数）与错误恢复；
10. 工具结果序列化（无损 JSON / ContentBlock 校验）；
11. 运行时间、磁盘写入与子进程资源消耗。

只在插件声明支持相应能力时评价具体接口契约；缺失某能力时不直接判产品失败，而是记录其替代合法途径及能力边界。

### 第二层：真实 Agent 自主观察
每条轨迹保存完整 `sdk-receipts.jsonl`（同步 `fsync` 写入 `ReceiptJournal`）、原生 DSH 会话文件、`result.json` 与所有交付图片对象（按 SHA-256 核验）：
- 实际工具调用名与参数；
- 完整工具返回与错误回执；
- 实际交付图片（`type === "image"`）、尺寸、父图与去重统计；
- 重复图片与裁切统计；
- 基于已有证据的后继查询轨迹；
- 同期公开文本解释与最终回答；
- 自然停止/异常中止状态、墙钟耗时、Token 用量与峰值费率折算代理成本。

### 第三层：错误归因（8 步逐项排查）
对最终回答中的每项实质性错误或遗漏，按以下 8 步链条定位并允许多因并存：
1. 原片是否具备足够像素证据？
2. 算法是否检出相关证据或提供可用调查入口？
3. Agent 是否能够检索/发现该入口？
4. Agent 是否实际发起了该证据请求？
5. 图片是否通过工具与宿主真实交付（含 `later_model_reply`）？
6. 已交付图片是否具备足够的视觉支持（分辨率、清晰度、范围）？
7. 模型是否正确识别该视觉事实？
8. 最终整合回答是否正确保留已识别事实与未知边界？

归因标签集：`source_insufficient`、`algorithm_miss`、`discovery_or_retrieval_failure`、`tool_contract_failure`、`agent_observation_decision_failure`、`delivered_image_quality_insufficient`、`model_visual_recognition_failure`、`cross_frame_reasoning_failure`、`final_integration_failure`、`runtime_or_provider_interruption`、`insufficient_evidence_to_attribute`。

### 第四层：模型能力隔离诊断（E1–E4）
针对“已获得足够原图却仍然答错”的失败案例，设计受控短上下文/原图隔离试验（仅在用户批准对应预算后执行）：
- **E1**：将实际轨迹中已交付的图片按原始顺序重新交给同一模型与同一任务，移除多余中间文本干扰，不提供原答案。
- **E2**：将 `EVALUATION_LOCK.json` 中人工确定的最小必要关键原图或前后对照图直接交给同一模型，询问具体像素事实（仅用于错误归因，绝不计入自主观察成绩）。
- **E3**：固定完全相同的图像序列、顺序与问题，比较不同插件元数据/证据表达方式对模型回答的影响。
- **E4**：仅在用户另行批准预算时，在相同证据下引入参考模型对照。

---

## 4. 评价指标与独立评审

### 主要指标（分别报告，不加权合并）
- **观察目标完成度**：按任务封存 rubric 分为 `complete` / `partial` / `unverified` / `failed`。
- **正确且可核验事实数（Supported）**：与真实交付证据一致的实质性主张。
- **被真实证据反驳的主张数（Refuted）**：与原片直接冲突的主张。
- **证据不足却断言为真的主张数（Unsupported/Overclaimed）**：越过遮挡、画外或单帧模糊的断言。
- **观察前后理解变化**：仅在存在同期公开中间解释时记录修正方向与证据来源；无同期记录时记为 `unknown`。
- **自主发现及解决信息缺口**：是否基于初扫识别缺口并主动发起有效回查。
- **正确保留未知**：封存清单中要求保留未知的条目是否正确保持开放。

### 辅助指标（与主要指标严格分列）
- 必要证据实际交付覆盖率；
- 已交付证据正确利用率；
- 有效证据查询成本（工具调用数 / 图片数 / Token）；
- 重复观察成本（重复原图与重复裁切）；
- 工具失败率；
- 自然完成率；
- 实际模型费用与 Token 明细；
- 冷启动与热缓存耗时。

### 独立评审规则
- 匿名化包（剥离条件名、插件名与内部工具名），同一事实的原图与派生裁切合并计证。
- 先逐条判定实质性主张（支持 / 反驳 / 证据不足），再评价观察目标完成度。
- 时间、SHA-256、PTS、容器与地址均采用确定性脚本核验；需要模型辅助评阅的语义项须提前申请预算。

---

## 5. 优化与防过拟合规则

1. 先冻结基线，再基于可复现错误定向优化。
2. 优先修复顺序：工具契约 -> 能力说明与发现 -> 原图/测量引用 -> 元数据组织 -> 冗余输出 -> 实际采样与检索缺陷 -> 缓存与性能。
3. 仅在 Benchmark 明确证明底层视觉算法存在缺陷时才修改 EvidenWeft；仅在实际需求检索出错时才修改 PrediLoom；不因模型误读已充分交付的清晰图像而擅自修改采样算法。
4. 严禁针对封存测试集答案做特化；诊断素材与留出素材严格分离，每次修改保留修复前后对照。
