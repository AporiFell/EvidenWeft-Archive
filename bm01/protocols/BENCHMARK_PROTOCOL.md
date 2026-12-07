# VisuReach-BM01: Agent 外部视觉工具专项基准与横向对比协议

- **协议版本**: `2.0.1-cp01-round2-frozen`（由 `1.0.0-frozen-pre-paid` 升级并冻结统计修订）
- **基线检查点**: `checkpoint-01-autonomous-observation`
- **工作区**: `bm01`
- **运行时与隔离数据根路径**: `<LOCAL_VBM01_RUNTIME>`（Round 1 冻结运行 `<LOCAL_VBM01_RUNTIME>/runs`，Round 2 隔离运行 `<LOCAL_VBM01_RUNTIME>/runs_r2`）

---

## 1. 研究目标与评价核心原则

VisuReach-BM01 不是传统 VLM 离线视频理解基准。它评价的是**外部视觉观察系统**如何帮助 Agent 在真实工具运行时中自主取得、组织、检索与利用真实视觉证据，并严格区分四类责任边界：

1. **视觉工具缺陷**：采样漏检、索引/检索偏差、接口契约或序列化故障、缓存不一致、图像交付失真或失败。
2. **模型视觉理解缺陷**：关键原图已真实交付且分辨率充足，但模型未能识读像素事实或跨帧误判。
3. **推理缺陷**：单帧识别正确，但跨帧时序、括号、遮挡与因果边界推理错误。
4. **最终整合缺陷**：观察过程中曾获得正确证据或提出正确判断，但最终输出丢失已确认事实、错误修正或给出越界断言。

**强制评价铁律**：
- **严禁任意权重合成总分**：不设置任何主观加权总分或单一综合指数；七大维度与各主/辅指标严格分列报告。
- **不将图片交付等同于理解**：不因为插件输出了某条计算结果、OCR/ASR 文本或交付了关键帧图像，就假定 Agent 实际理解了其中视觉事实。
- **理解状态与过程区间三分**：仅依据同期公开解释（`public_intermediate`）与有效观察台账（Accepted `observation_record`）确定**离散可观测理解点**；区分**实际可观测点**、积分/切片采用的**阶跃保持假设（`step_hold_assumption`）**与缺失记录的**未知区间**，绝不因存在极少（如 2 个）中间检查点就宣称完整理解过程已被观测。
- **允许理解收益下降（非单调性）**：观察过程中如发生负向理解修正、引入反驳性错误或覆盖先前正确认识，理解曲线 $U(t), U(c)$ 允许真实下降，不得截断为单调递增包络。
- **错误主张与越界断言独立报告**：被真实证据反驳的主张（Refuted）与证据不足的越界断言（Overclaimed）必须独立统计并显式标注，不得被事实覆盖率（Supported Fact Coverage）掩盖。
- **帕累托前沿严格区分与双重呈现**：分别输出**最终结果帕累托前沿**与**观察过程可达前沿**；且两层前沿均**统一并行报告普通帕累托前沿与零错误严格前沿**（`refuted + overclaimed == 0`）。
- **禁止接触评测真值与历史曝光污染**：观察 Agent 严禁接触 `EVALUATION_LOCK.json`、人工关键帧清单或目标 PTS；Round 1 已复盘任务（`T03/T04/T06/T08`）与 IC-01 `V02` 仅作历史回归/诊断参考，不冒充独立留出成绩。

---

## 2. Checkpoint 01 基线锁定与五条件实验控制

### 2.1 冻结组件版本锁（不开展新算法研究，不修改核心实现）

| 条件 | 插件 / 运行时 | 仓库与分支 | 锁定提交 / 版本 | 能力配置与隔离控制 |
|---|---|---|---|---|
| **A** | `@local/dsh-video-observer@0.7.0-rc.1` (`timeCondition`) | `AporiFell/dsh-visureach` (`bm01/cr08-integrated`) | `2fe76fa319725e721e1aaba15c351603e00504ff` (Tag `checkpoint-01-autonomous-observation`) | `demandScope="scope"`, `disclosureMode="static"`（基础 7 工具），`frameLimit=0` |
| **B** | VisuReach + `EvidenWeft` | 同上 + `AporiFell/EvidenWeft` (`bm01/cr08-win-fix`) | `2fe76fa3` + `3661b42377c85ae2eda134d25758ced35620fd3c` (同 Tag) | `demandScope="scope"`（禁止未经请求后台全量计算），`disclosureMode="dynamic"`（初始 8 工具，动态按需注册至 38），`frameLimit=0` |
| **C** | VisuReach + `EvidenWeft` + `PrediLoom` | 同上 + `AporiFell/PrediLoom` (`fix/pl04-constraint-propagation`) | `2fe76fa3` + `3661b423` + `9e212088c930bce2e02d24ef74dbc337ab0a0726` (同 Tag) | 与 B **完全相同的动态披露机制**，额外开放 `requirement_query` / `requirement_expand`（初始 10 工具），不强迫调用 PL，`frameLimit=0` |
| **P1** | `dsh-video-storyboard` | `SAOS-3624/dsh-video-storyboard` | `0.8.3` / `7fa3d7be93bbadda1699b602486e55bb7a9414eb` | 保留原生 8 工具与默认宫格/预算/zoom 策略，不修改算法 |
| **P2** | `watch-skill` | `oxbshw/watch-skill` | `1.4.3` / `f1317c8fe64744a606c31867b05fbbe3144268c6` (`core-v1.4.3`) | 保留原生 `watch-skill serve` MCP、隔离 `WATCHSKILL_DATA_DIR`、512px/100帧/`max_fps=2.0`/`response_frame_cap=12` 等原生设置 |

> *(历史对照说明：Round 1 冻结 20 场轨迹运行于 `c5e5ea8b` + `f00a4b30` 全源预计算基线，永久封存不改。)*

### 2.2 统一实验控制与异常预算规则
- **统一模型、任务、原片与生成配置**：全部条件统一使用 `@deepseek-ai/dsh@0.2.0-rc.2` 宿主、`deepseek-account / deepseek-flash`、`reasoningEffort="max"`、`maxTokens=32768`、同一 `TASK_MANIFEST.json` 公开提示词与同一原片（按 SHA-256 校验）。
- **独立会话隔离**：每条 `(task_id, condition)` 运行于独立 `<LOCAL_VBM01_RUNTIME>/runs_r2\<run_id>` 目录；禁用 `plan-mode`、`llm-retry`、fs/bash/web 等无关工具。
- **看门狗与预算区间**：单场会话看门狗超时 `1200s`；单场对比标准化参考预算上限冻结为 `B_ref = CNY 1.00`（同时报告硬熔断 `--per-run-cap-cny = 2.50` 内的完整轨迹）；异常中断与超额风险（反应式单步在途请求超额 / `in_flight_llm_on_close` / HTTP `502` / `budget_guard`）如实记录，禁止静默重试洗白。

---

## 3. 七大正式评价维度

完整数学定义见 [METRIC_SPECIFICATION.md](../protocols/METRIC_SPECIFICATION.md)。

1. **Understanding（理解质量）**：目标完成度（`complete` / `partial` / `unverified` / `failed`）、受真实证据支持的事实覆盖率 $U_{\text{cov}} = |S| / N_F$、独立错误主张数（Refuted + Overclaimed）、未知保留率 $K = |P| / N_U$。
2. **Speed（时间效率）**：首次原图交付延迟（与产品首次附图延迟分列）、首次有效关键证据交付延迟、首次有效理解延迟、达到指定理解水平耗时 $T(\tau)$、**`30/60/120/300/600/900s` 收益切片**、目标达成耗时、自然结束耗时（及 model wait / tool exec 拆解）、观察实时系数 $\text{RTF} = T_{\text{wall}} / D_{\text{video}}$。
3. **Cost（经济与交互成本）**：实际/峰值代理模型费用（CNY/USD）、严格互斥 Token 分项（`inputTokens`, `cacheReadTokens`, `cacheWriteTokens`, `outputTokens`, `totalTokens`）、达到指定理解水平所需成本 $C(\tau)$、交互成本（Model Steps、Tool Calls、附图总数/去重图数/重复图数）。
4. **Evidence（证据链闭环）**：证据发现数、证据交付覆盖率；**严格分离**证据利用率（`delivered_image_reply_rate` 与 `cited_delivered_evidence_rate`）与**已确认正确理解的最终保留率**（`correct_understanding_final_retention_rate`）。
5. **Autonomy（自主观察能力）**：自主补盲**分别统计尝试次数、有效证据获取次数与缺口解决数**；正向/负向理解修正次数及幅度；**资源效率**（`unique_images_per_tool_call`、`facts_per_unique_image`、`facts_per_cny`——真正的**目标条件化评价**专留给同原片不同目标配对实验）；停止合理性。
6. **Reliability（可靠性）**：自然完成率、工具契约合规率（同时统计 `isError=true` 与载荷隐式 `status=failed`）、引用完整性（伪造 ID/越权引用/路径覆写）、异常中断与错误自愈恢复表现。
7. **Resources（计算与存储资源）**：进程树累计 CPU 时间（User / System / Total）、峰值工作集内存（Peak RSS / WorkingSet）、持久化会话与附件存储（`data/`）、可重建插件缓存与索引体积（`cache/`、`watch-data/`）。

---

## 4. 核心动态分析方法（曲线、AUBC/AUBT 与帕累托前沿）

1. **收益—成本曲线与归一化 AUBC**：基于按时间序提取的真实理解检查点序列 $(c_k, U_k)$（含非单调修正），在冻结参考成本区间 $[0, B_{\text{ref}}]$ 上以右连续阶跃积分计算归一化曲线下面积 $\text{AUBC}(B_{\text{ref}}) \in [0, 1]$。
2. **收益—时间曲线、时间切片与归一化 AUBT（主指标）**：在冻结参考时长区间 $[0, T_{\text{ref}}]$（`900s`）上以 `AUBT` 作为主指标，并输出 `30/60/120/300/600/900s` 收益切片；明确区分实际可观测检查点、阶跃保持假设与未知区间。
3. **三目标帕累托前沿（理解收益 $\uparrow$、实际耗时 $\downarrow$、经济成本 $\downarrow$）**：分别计算并独立展示**最终结果帕累托前沿** $\mathcal{P}_{\text{final}}$ 与**观察过程可达前沿** $\mathcal{P}_{\text{achievable}}$，且在两层上**统一并行输出普通帕累托前沿与零错误严格前沿**。
4. **分档达标成本与耗时**：按指定理解阈值 $\tau \in \{0.25, 0.50, 0.75, 1.00\}$ 记录首次达标及“零错误达标（`refuted + overclaimed == 0`）”的耗时与费用。
5. **历史数据兼容性红线**：先在 Round 1 历史 20 场轨迹（`<LOCAL_VBM01_RUNTIME>/runs`）验证统计与绘图脚本；历史未插桩或缺失同期中间说明的指标（如 Round 1 的进程 CPU/峰值内存，以及仅含终点回答、无同期中间台账轨迹的 AUBC/AUBT/过程曲线），**一律显式标记为 `unavailable`**，禁止伪造或插值填补。

---

## 5. 四层评测流程与执行规则

1. **第一层：确定性工具与无付费预检（Paid = 0）**：通过 `bm01_round2_runner.py --preflight-only` 与 CR-08 Windows/Parity/Cold-Start 套件在启动真实 LLM 前验证全部接口契约、动态披露、缓存隔离与预算熔断。
2. **第二层：真实 Agent 自主观察**：严格依据 [ROUND2_EXPERIMENT_PLAN.md](../plans/ROUND2_EXPERIMENT_PLAN.md)，经用户批准预算后仅启动 Batch 1（`T09_real_bottle_flip` 与 `T05_relation_evolution` 各 5 条件，共 10 场，建议总上限 `CNY 5.50`），不自动执行 Batch 2/Batch 3、不扩大实验范围。每完成 1 场立即原子保存 `sdk-receipts.jsonl`、`result.json`、`auto_summary.json`、`ROUND2_SUMMARY.json` 与 `RUN_INDEX.md`。
3. **第三层：匿名化独立评阅与 8 步错因归因**：当前评阅阶段采用零付费方案（确定性脚本核验时间、SHA-256、PTS、工具回执及人工审查 `EVALUATION_LOCK.json`）；不引入未批准的付费评阅模型调用。
4. **第四层：统计汇总与可视化交付**：执行 `scripts/analyze_bm01.py` 与 `scripts/plot_bm01.py`，按任务输出原始七维指标、收益曲线、最终 vs 可达帕累托前沿与逐错因归因报告，不将单次实验结果外推为普遍结论。
