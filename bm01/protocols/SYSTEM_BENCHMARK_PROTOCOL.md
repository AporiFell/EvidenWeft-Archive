# VisuReach-BM01 · 整体视觉观察系统评价协议 (SYSTEM_BENCHMARK_PROTOCOL)

- **协议版本**：`3.0.0-holistic-system`（继承 `2.0.1-cp01-round2-frozen` 全部严谨底座并完成整体系统重构与指标口径修复）
- **基线版本锁**：`checkpoint-01-autonomous-observation`（不改动冻结实现：VisuReach `2fe76fa3` + EvidenWeft `3661b423` + PrediLoom `9e212088`；对照 `P1=0.8.3`、`P2=1.4.3`）
- **分析与出图实现**：[analyze_bm01.py](../tools/analyze_bm01.py)（已在 Round 1 `20` 场 + Round 2 Batch 1 `10` 场共 `30` 条轨迹零付费复跑验证通过）

---

## 一、研究范式重构准则

1. **整体系统视角（Holistic Product Evaluation）**：
   - 将 **VisuReach + EvidenWeft + PrediLoom（完整产品形态 = 条件 `C`）** 评价为一个整体自主视觉观察系统。
   - **停止以单个内部模块（如单独 `EvidenWeft`、`PrediLoom`）的独立增益、调用率或消融必要性作为主要研究问题**；内部工具与模块仅用于定位整体观察链路中的阻塞点与故障根因。
   - 保留历史全部 `A/B/C` 实验资产用于纵向追踪与根因追溯；**后续产品级新实验默认采用三条件对照：`C`（完整 VisuReach 系统）、`P1`（Storyboard）、`P2`（Watch-skill）**。
2. **自主路由与非偏袒原则**：
   - **不强制使用任何工具或算法**（保持 `disclosureMode="dynamic"`, `frameLimit=0`, `mandatory=false`）。
   - **不得仅因某个内部模块未被调用就判定系统有缺陷**；**不得仅因单步观察未立即抬升事实覆盖率就判定观察无效**（充分肯定阴性排假、竞争解释核查与未知边界确认）。
   - 评价任务须保持产品中立，优先选用**同片异目标**与**同首尾异过程**任务组，禁止设计偏袒 VisuReach 内部高级能力的考题。

---

## 二、标准七大评价维度与主要动态方法（保留与继承）

沿用 [METRIC_SPECIFICATION.md](../protocols/METRIC_SPECIFICATION.md) 的冻结七大维度框架，严禁主观加权合成总分：

1. **核心三目标帕累托前沿（理解收益 $\uparrow$、实际耗时 $T_{\text{wall}}\downarrow$、经济成本 $\text{CNY}\downarrow$）**：
   - 严格分立 **终稿可交付层 (`Final Outcome`)** 与 **观察过程可达层 (`In-Observation Achievable`)**；
   - 两层均统一并行输出 **普通帕累托前沿 (`Standard`)** 与 **零错误严格前沿 (`Zero-Error Strict`, `refuted + overclaimed == 0`)**。
2. **非单调收益曲线、时间切片与实时系数**：
   - 仅依据同期公开中间解释（`public_intermediate`）、已入账 `observation_record` 与终稿文本构造检查点序列 $(t_k, c_k, U_k)$，允许理解上升或因错下降；
   - 主时间指标采用 $\text{AUBT}(T_{\text{ref}}=900\text{s})$，并附 `30/60/120/300/600/900s` 切片与 $\text{AUBC}(B_{\text{ref}}=\text{CNY }1.00)$ 及零错误严格版（`_clean`），辅以观察实时系数 $\text{RTF} = T_{\text{wall}} / D_{\text{video}}$；
   - 严格区分 **实际观测检查点**、**ZOH 阶跃保持积分假设 (`step_hold_assumption`)** 与 **未知区间**；缺失早期同期说明的轨迹统一标 **`unavailable`**，绝不补造。
3. **独立安全性与证据闭环**：
   - `refuted_claims_count`、`overclaimed_assertions_count`、`unknown_preservation_rate` 与 `target_fact_pts_coverage_rate`、`delivered_image_reply_rate`、`cited_delivered_evidence_rate`、`correct_understanding_final_retention_rate` 全部独立成列。

---

## 三、指标口径修复记录（已在 `analyze_bm01.py` 实装并验证 `30/30` 通过）

在离线审计全部 `30` 条历史轨迹时发现 `6` 项具体统计口径问题，现已按“不补造缺失数据、保留原数据真实面貌”原则全部修复验证：

| 序号 | 问题维度与原缺陷 | 在 `30` 条轨迹中暴露的具体偏差 | 修复后精准口径（已验证通过） |
|---|---|---|---|
| **F1** | **并发工具墙钟双计 & 启动耗时归属 (`Speed`)** | `T03__P1`、`T04__P1`、`T06__P1`、`T09__P1` 中 `model_wait + tool_exec_sum` 超出 `wall_seconds` 达 `+16.6s` 至 `+37.0s`；`P2` 每次存在 `7.3–11.2s` 启动初始化未单列 | 新增区间并集计算 `union_intervals()`：主指标 `tool_exec_seconds` 改用去重叠壁钟并集（另留 `tool_exec_cumulative_s` 与 `parallel_tool_overlap_s`），并增设 `startup_overhead_s`，使 `startup + model_wait + tool_exec_wall_union` 精确闭合 `wall_seconds` |
| **F2** | **`stop_rationality` 漏判反驳错误且缺失长尾标识 (`Autonomy`)** | `T03__P1`、`T05__P1`、`T09__P1` 均有 `Refuted=1` 且 `goal_completion=partial`，旧代码仅查 `overclaimed` 故错标为 `rational_complete`；规范中定义的 `redundant_loop_tail` 也未实现 | 建立严谨层级：`premature_or_incomplete` -> `false_claim_stop_{refuted,overclaimed,both}` -> `under_covered_complete` -> `redundant_loop_tail`（仅当 `clean_completion` 且达标后或末新图后出现长尾冗余重采/重复循环时触发）-> `rational_complete`；同时输出连续收敛诊断字段 `last_unique_image_t_s`、`post_last_unique_wall_s`、`post_achievement_wall_s`、`post_achievement_cny` |
| **F3** | **事实保留率集合交集缺失与全零抹除 (`Evidence`)** | 原 `raw_fact_retention_rate` 缺少 `& fact_pts_hits` 交集检验；且一旦存在 `false_claims > 0`，直接将 `correct_understanding_final_retention_rate` 置 `0.0`，造成“多对少错 (`3/3 + 1 错`) 反而比漏答多 (`1/3`) 得分更低”的解读歧义 | `raw_fact_retention_rate` 修正为 `|S_final ∩ E_delivered| / |E_delivered|`，增设语义明确的 `zero_error_gate_retention_rate` 字段与独立报错计数分开展示，不再模糊单事实召回与全局零错误门禁 |
| **F4** | **`goal_achievement_elapsed_s` 混淆部分完成与完整达成 (`Speed`)** | 仅覆盖 `1/3` 事实的 `T09__P2` 在原列报告 `goal_achievement_elapsed_s = 29.803s`，未与 `3/3` 完整完成耗时区隔 | 保留 `goal_achievement_elapsed_s` 历史字段同时，明确分离 **`full_goal_achievement_elapsed_s`**（仅 `goal_completion=="complete"` 有值，否则 `unavailable`）与 **`clean_goal_achievement_elapsed_s`**（仅 `clean_completion==True` 有值） |
| **F5** | **`blindspot_attempts` 混入常规平铺扫帧 (`Autonomy`)** | `T05__P2` 连续 `41` 次顺序窗扫 `watch_video` 全被计成 `45` 次“自主补盲尝试”；翻页 `cursor>0` 也全算补盲 | 严格区分 **`windowed_scan_calls`**（`watch_video` 顺序扫描与 `source_resample` `cursor>0` 翻页续读）与 **`targeted_blindspot_attempts` / `targeted_blindspot_valid_acquisitions`**（首次图后的定向局部窗、放大、裁切、复核与高帧率加密），并新增 `refutation_verification_calls` 与 `duplicate_image_rate` |
| **F6** | **路径覆写隐蔽性与发现计数对齐 (`Evidence` & `Reliability`)** | `P2` 磁盘覆盖 `frame_000X.jpg` 破坏可回溯性，但 `citation_integrity_pass` 仍示 `True`；协议称 `evidence_discovered_count` 而脚本只记 `discovery_tool_calls` | 新增 `evidence_discovered_items_count`（按实际解析候选条目数统计）与明确状态枚举 `citation_integrity_status`（`pass_immutable_id` / `pass_unhashed_grid` / **`mutable_path_overwrite_hazard`** / `failed_hash_mismatch`） |

---

## 四、同片异目标与需求适配专属评价指标

针对重构后的 **同片异目标任务组**（`M01: T01 vs T02 vs T12`；`M04: T05 vs T10`；`M09: T09 vs T11`），新增组级观察路线适配对比项：

1. **资源自适应跨度（Goal-Conditioned Cost & Time Ratio）**：对比同一原片上简单目标（如 `T01` 状态确认、`T02` 角落定位、`T10` 反向退出定位）与复杂全量目标（`T12` 开放观察、`T05` 全演化）之间的费用比 $C_{\text{targeted}} / C_{\text{broad}}$、耗时比 $T_{\text{targeted}} / T_{\text{broad}}$ 与抽帧比 $N_{\text{uniq,targeted}} / N_{\text{uniq,broad}}$。**合格的自主观察系统在狭域单目标上应明显低于同源宽目标**。
2. **策略分支分化（Route Divergence）**：对比同原片不同目标下各工具族调用占比、采样区间分布重心（如 `T10` 是否真正集中在片尾往回 `18–32s` 而非 `0–12s`）以及 `model_wait` 是否随目标简单化而实质缩减。
3. **非单调排除效率（Exclusion Verification Rigor）**：在 `T07b_endpoints_control` 等阴性/排除验证任务上，单列“排除声明是否附带可验证的采样间隔上界”（有界负控 vs `phash`/跳格过度外推），不将排除验证期间覆盖率稳态的额外确认帧误标为冗余浪费。
