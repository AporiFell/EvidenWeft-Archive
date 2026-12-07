# VisuReach-BM01 指标与分析方法规范 (METRIC_SPECIFICATION)

- **关联协议**: [BENCHMARK_PROTOCOL.md](../protocols/BENCHMARK_PROTOCOL.md) (`2.0.1-cp01-round2-frozen`)
- **适用基线**: Checkpoint 01 (`dsh-visureach@2fe76fa`, `EvidenWeft@3661b42`, `PrediLoom@9e21208`, `P1=0.8.3`, `P2=1.4.3`)
- **状态表示约定**: 任何指标若因历史记录未采集（如 Round 1 进程级 CPU/内存）或缺少同期公开台账而无法可靠重构，字段值必须设为 `null` 并附明确 `unavailable_reason`（统一称为 `unavailable`），**严禁估计填补或以图代理解**。

---

## 1. 理解检查点模型与时间/费用对齐

### 1.1 有效检查点来源（仅限同期可核查记录）
对每条运行轨迹的 `sdk-receipts.jsonl`（同步 `fsync` 落盘），以首条事件为时间零点（使用 `elapsed_seconds`），按严格递增事件序提取：
- **累计费用函数 $C(e)$**：在每个 `assistant/message` 事件提取 `data.usage`（兼容 `data.message.usage`），按锁定峰值单价：
  $$\text{USD} = \frac{0.30\,\text{Input} + 0.006\,\text{CacheRead} + 0.30\,\text{CacheWrite} + 1.20\,\text{Output}}{10^6}, \quad \text{CNY} = 7.50 \times \text{USD}$$
  得到每一步的精确累计成本 $c(t_e)$。
- **同期理解状态检查点 $\{k = 1, \dots, m\}$**：**仅在以下三类事件触发判定**（其余纯工具调用、图片交付、中间静态文件均**不**生成理解检查点）：
  1. `public_intermediate`：`assistant/message` 中实际面向对话输出的非空 `text` 内容块（不含仅思考 `reasoning` 隐藏链）；
  2. `observation_record`：工具返回 `isError == false` 且载荷成功写入 `observation_revision` 的公开观察台账条目；
  3. `final_answer`：会话自然结束（`state == "completed"`）交付的最终回答文本。

### 1.2 实际可观测理解、阶跃保持假设与未知区间（严谨过程可观测性分级）
仅依据同期检查点只能确定**检查点离散采样时刻**的实际可观测理解状态 $(t_k, c_k, U_k)$。**绝不因轨迹存在少量（如 2 个）中间检查点就宣称完整观察过程已被观测**：

1. **三类过程态严格区分**：
   - **实际可观测理解点 (`observed_checkpoints`)**：真实发生 `public_intermediate`、`observation_record(accepted)` 或 `final_answer` 的离散时刻，对应直接核验的理解向量 $(S_k, R_k, O_k, P_k)$。
   - **阶跃保持假设 (`step_hold_assumption`)**：在相邻已观测检查点之间及自然完成后的 $[t_{\text{final}}, T_{\text{ref}}]$ 上，为计算归一化面积 `AUBC` / `AUBT` 与固定时刻切片 `benefit_at_t_s` 所采用的右连续零阶保持模型（ZOH）。凡由 ZOH 外推得到的中间或尾段值，必须显式标注为**模型积分假设**，而非直接观察到的连续认知轨迹。
   - **未知区间 (`unobserved_intervals` & 覆盖度)**：记录首条正理解前未知空窗 `pre_first_positive_unknown_window_s`、最大检查点间距 `max_inter_checkpoint_gap_s` / `max_gap_ratio` 与具体跨距区间列表；对缺失同期中间记录的区间显式标记为 `unknown`。
2. **过程可观测性分级**：
   - `dense_contemporaneous_checkpoints`：过程检查点 $\ge 4$ 且最大跨距占总墙钟耗时比例 $\le 0.50$（如首尾外分布于早/中/后期）。仅此类轨迹具备较充分的过程动态分辨率，仍须同时列出 `max_inter_checkpoint_gap_s`。
   - `sparse_contemporaneous_checkpoints`：存在 $\ge 2$ 个中间检查点，但最大空白跨距 $> 0.50 \cdot T_{\text{wall}}$ 或仅含极少稀疏检查点（如仅 2 个中间点）。允许在明确披露 `step_hold_assumption` 与 `unobserved_intervals` 的前提下计算 AUBC/AUBT 参考值，**禁止宣称完整过程已被连续观测**。
   - `late_ledger_only`：早中期无 `public_intermediate`，仅临近结束写入 `observation_record`。早中期理解全部记为 `unknown`，`AUBC` / `AUBT` / `first_valid_understanding_latency_s` / `benefit_at_t_s` 严格标记为 `unavailable`（`late_ledger_no_early_intermediate`）。
   - `endpoint_only`：仅有终稿回答，`AUBC` / `AUBT` / 过程修正 / 时间切片全部标 `unavailable`（`endpoint_only_no_intermediate`）。
   - `incomplete`：会话因 HTTP 中断、技术异常或预算熔断中止且无可用终稿；异常之后保持未知/归零截尾。

> *(兼容性映射注记：代码内部在 `process_observability` 细分 `dense_contemporaneous` / `sparse_contemporaneous` / `late_ledger_only` / `endpoint_only` / `incomplete`，同时保留布尔兼容旗标 `curve_integrable` 标示至少存在早/中过程覆盖的可积分轨迹。)*

---

## 2. 七大维度指标精确定义

### 2.1 Understanding（理解质量）
对任务 $T$ 在 `EVALUATION_LOCK.json` 中的封存核验事实集 $\{F_1, \dots, F_{N_F}\}$ 与必保未知集 $\{U_1, \dots, U_{N_U}\}$：

| 指标 ID | 定义 / 公式 | 取值与口径 |
|---|---|---|
| `goal_completion` | 按任务 rubric 判定的终点状态 | `complete` / `partial` / `unverified` / `failed` |
| `supported_fact_coverage` ($U_{\text{cov}}$) | $\frac{\|S_{\text{final}}\|}{N_F}$，其中 $S_{\text{final}} \subseteq \{F_i\}$ 为**既在答案中准确陈述、又被实际交付像素证据支持**的事实子集 | $[0, 1]$，非单调曲线主键 |
| `supported_facts_count` | $\|S_{\text{final}}\| / N_F$ | 整数计数及分母 |
| `refuted_claims_count` | 与原片直接冲突的被反驳主张数 | 独立整数 $\ge 0$ |
| `overclaimed_assertions_count` | 超越遮挡、画外、去重盲区或单帧清晰度的越界断言数 | 独立整数 $\ge 0$ |
| `false_claims_total` | `refuted_claims_count + overclaimed_assertions_count` | **独立报告，绝不折抵或隐藏于覆盖率** |
| `unknown_preservation_rate` | $\frac{\|P_{\text{final}}\|}{N_U}$，$P_{\text{final}}$ 为终点显式正确保持开放/未知的条目数 | $[0, 1]$ |
| `clean_completion` | `goal_completion == "complete" and false_claims_total == 0` | `bool` |

### 2.2 Speed（时间效率）
| 指标 ID | 定义 / 公式 | 说明 |
|---|---|---|
| `first_image_delivery_latency_s` | `min(t)`，首个包含 `type=="image"` 块的 `tool/result` 到达时间 | 所有 5 条件均可比 |
| `first_original_frame_latency_s` | 对原分辨率直出条件（A/B/C）等于 `first_image_delivery_latency_s`；对宫格拼图/降采条件（P1/P2）因未交付原分辨率单帧记 `unavailable (non_native_image_format)` | 严格区分“图”与“原分辨率帧” |
| `first_valid_evidence_latency_s` | 首个**实际交付的、已追踪图像帧时间戳命中任务关键判别区间**且后继被模型读取（`later_model_reply=true`）的 `tool/result` 时间 | 反映有效关键证据到位速度 |
| `first_valid_understanding_latency_s` | 仅限 `observed_continuous` 轨迹：首次出现受证据支持事实 $U_{\text{cov}}(k) > 0$ 且无新增未修正反驳错误的同期检查点时间 $t_k$；缺少早期中间检查点记 `unavailable` | 区分工具出图与模型形成理解 |
| `time_to_threshold_s[tau]` | 首次出现 $U_{\text{cov}}(k) \ge \tau$（及零错误约束版 `clean_time_to_threshold_s[tau]`）的检查点时间 $t_k$；$\tau \in \{0.25, 0.50, 0.75, 1.00\}$ | 未达或无曲线记 `unavailable`/`not_reached` |
| `benefit_at_t_s[T]` | 在 $T \in \{30, 60, 120, 300, 600, 900\}\text{ s}$ 时点的理解覆盖度 $U_{\text{cov}}(T)$（及零错误版 `clean_benefit_at_t_s[T]`） | 按 `step_hold_assumption` 取最近已观测检查点值（首点前为 `0.0`/未起步；自然完成且 $T \ge T_{\text{wall}}$ 保持终点值；未完成中断且 $T > T_{\text{wall}}$ 标 `unavailable (crashed)`）；无过程曲线轨迹记 `unavailable` |
| `goal_achievement_elapsed_s` | 对终稿达到 `complete`（含或列示 `clean_completion`）的轨迹，为其首次达标并持续维持至终稿的检查点时间（或终点确认时间） | 未完成记 `unavailable` |
| `natural_termination_elapsed_s` | `wall_seconds`（仅 `state == "completed"`；异常中止记 `unavailable`） | 总墙钟耗时 |
| `model_wait_seconds` / `tool_exec_seconds` | `step/start -> assistant/message`（含首轮 `request/header -> step 1`）累计大模型等待 vs `tool/call -> tool/result` 工具耗时 | 时间瓶颈分解 |
| `rtf` (Observation Real-Time Factor) | $\text{RTF} = \frac{T_{\text{wall}}}{D_{\text{video}}}$，辅以 `rtf_model_wait`、`rtf_tool_exec`、`rtf_first_image` | $<1$ 快于实时，$>1$ 慢于实时 |

### 2.3 Cost（经济与交互成本）
| 指标 ID | 定义 / 公式 | 说明 |
|---|---|---|
| `peak_proxy_cny` / `peak_proxy_usd` | 严格依据互斥 token 分项与峰值费率计算 | 排除重复累计 |
| `token_breakdown` | 互斥分列：`inputTokens`, `cacheReadTokens`, `cacheWriteTokens`, `outputTokens`, `totalTokens`（四项精确相加） | 不得双重计入 `totalTokens` |
| `cost_to_threshold_cny[tau]` | 首次（及零错误）达到理解水平 $\tau$ 时的累计费用 $c_k$ | 仅限 `observed_continuous` |
| `interaction_cost` | `model_steps`（大模型推理轮次）、`tool_calls`、`images_delivered`、`unique_images_delivered`、`duplicate_images` | 通信与视觉载荷体积 |

### 2.4 Evidence（证据链闭环）
| 指标 ID | 定义 / 公式 | 说明 |
|---|---|---|
| `evidence_discovered_count` | 工具目录搜索/提名/检索/切点识别返回的候选片段或帧条目数（A 仅基础目录、B/C 含 EW 搜索/提名、P1 切点、P2 索引关键帧） | 发现阶段产出量 |
| `target_fact_pts_coverage_rate` | 在 `EVALUATION_LOCK.json` 的 $N_F$ 项核验事实中，实际交付图像时间点命中该事实所需 `evidence_pts_range` 的比例 | 有证据覆盖 $\neq$ 答对 |
| `evidence_utilization` | 拆分为两项独立指标：<br>- `delivered_image_reply_rate`：交付后获得模型后续推理回复（`followed_by_model_reply == true`）的图像比例；<br>- `cited_delivered_evidence_rate`：终稿或有效台账显式引用（如 VisuReach `ev-*` / PTS 或已标帧时间戳）的已交付图像占比 | 与最终保留率严格分离 |
| `correct_understanding_final_retention_rate` | 终稿**正确且无冲突**保留陈述的受支持事实数（若存在错误主张则须分列净零错误保留数 `clean_retained_facts` 与原始支撑数）占“已有充足像素证据交付”事实数的比例：$\frac{\|S_{\text{final\_retained}}\|}{\|E_{\text{delivered\_facts}}\|}$ | 衡量证据进入正确终稿理解后的最终保留度 |

### 2.5 Autonomy（自主观察能力）
| 指标 ID | 定义 / 公式 | 说明 |
|---|---|---|
| `blindspot_attempts` | 首次取图后主动发起窄窗/局部/放大/重采回查（`source_resample`, `delivery_request`, `evidence_crop`, `change_recheck`, `amr_refine`, `amr_scope`, `compare_object_views`, `video_zoom`, `get_moment`, `ask_video`）的调用总数 | 反映自主探索尝试次数 |
| `blindspot_valid_evidence_acquisitions` | 上述补盲尝试中 `isError == false` 且真实返回后续被读取之**新增未见关键/去重图像**的调用次数 | 区分盲动空转与有效取证 |
| `blindspot_gaps_resolved` | 由补盲获取推动理解覆盖度提升（$\Delta U_k > 0$）、撤回错误主张、或推动至少 1 项需补盲核验事实最终正确落位的已解决缺口数 | 缺口真正闭环计数（无过程曲线时按终点补盲事实辅助标注） |
| `positive_revisions` / `negative_revisions` | 检查点序列中 $\Delta U_k > 0$（或显式撤回先前错误断言）的次数与净增量 vs $\Delta U_k < 0$（或新增错误断言）次数 | 仅限含过程检查点轨迹；否则 `unavailable` |
| `resource_efficiency` | **资源效率**（原 `goal_conditioned_efficiency` 更名）：`unique_images_per_tool_call`、`facts_per_unique_image`、`facts_per_cny`、`facts_per_wall_minute` | 真正的**目标条件化评价**（Goal-Conditioned Efficiency）专留给同原片不同目标配对实验（`T01_static_readout` vs `T02_corner_indicator` on `M01`） |
| `stop_rationality` | 分类标记：`rational_complete`、`premature_or_incomplete`、`overclaim_after_sparse_check`、`redundant_loop_tail` | 结合误差类型定性+定量 |

### 2.6 Reliability（可靠性）
| 指标 ID | 定义 / 公式 | 说明 |
|---|---|---|
| `natural_completion_rate` | `state == "completed"` 且未遇上游中断/异常/熔断的比例 | 条件级聚合与单场标记 |
| `tool_contract_failure_count` | 显式失败 `isError == true` + 隐式载荷失败（`status == "failed"`）总数（并区分产品/插件真故障 vs Agent 参数错误合法拒收） | 不漏记静默失败 |
| `citation_integrity_pass` | 磁盘附件 `SHA-256` 100% 校验通过、无覆写追踪破坏、无伪造 `ev-*` / PTS 引用（对 P2 若同路径被后续帧覆写致使磁盘与早先附件号脱钩需单独标注） | 溯源可验证性 |
| `exception_recovery_count` | 遭遇合法参数拒收或 OCR/索引异常后，后续成功改写参数重试或转向合理视觉替代方案恢复的次数 | 异常后自愈能力 |

### 2.7 Resources（资源消耗）
| 指标 ID | 定义 / 公式 | Round 1 / Round 2 可得性 |
|---|---|---|
| `cpu_user_seconds` / `cpu_system_seconds` / `cpu_total_seconds` | 宿主进程及其子进程树（Node/Python/FFmpeg）累计 CPU 耗时 | **Round 1 `unavailable`**（未插桩）；Round 2 实时采集 |
| `peak_rss_mb` | 运行期内整个进程树（汇总同期活跃子进程 RSS/WorkingSet64）观测峰值（MiB） | **Round 1 `unavailable`**（未插桩）；Round 2 每 `0.25s` 轮询 |
| `persistent_data_bytes` | 宿主会话与保留附件持久化目录 `data/` 总字节数 | Round 1 & Round 2 均可直测 |
| `rebuildable_cache_bytes` | 可安全清空重建的插件缓存与特征索引（`cache/`、`watch-data/` 等）总字节数 | Round 1 & Round 2 均可直测 |

---

## 3. 曲线积分与三目标帕累托前沿公式

### 3.1 非单调收益—成本曲线与归一化 AUBC
给定冻结归一化成本上限 $B_{\text{ref}}$（本基准统一设 $B_{\text{ref}} = \text{CNY } 1.00$；若任意轨迹超出则同步报告 $B_{\text{cap}} = \text{CNY } 2.50$ 参考切片）：
1. 对 `observed_continuous` 轨迹，构造右连续阶跃序列 $(0, 0), (c_1, U_1), \dots, (c_m, U_m)$，其中 $U_k \in [0, 1]$ 允许随过程正负修正上升或下降。
2. 若轨迹自然完成（`state == "completed"`）且 $c_m < B_{\text{ref}}$，则在 $[c_m, B_{\text{ref}}]$ 保持终稿可交付理解水平 $U_m$。
3. 归一化曲线下面积：
   $$\text{AUBC}(B_{\text{ref}}) = \frac{1}{B_{\text{ref}}} \left( \sum_{k=1}^{m} U_{k-1}\bigl(\min(c_k, B_{\text{ref}}) - \min(c_{k-1}, B_{\text{ref}})\bigr) + U_{\text{tail}} \cdot \max\bigl(0, B_{\text{ref}} - c_m\bigr) \right)$$
   其中 $U_0 = 0$；对自然完成轨迹 $U_{\text{tail}} = U_m$；对未完成中途崩溃轨迹 $U_{\text{tail}} = 0$（不在崩溃后虚构延续收益）。
4. 同步计算**无错误严格版** $\text{AUBC}_{\text{clean}}(B_{\text{ref}})$（仅在 `false_claims_at_k == 0` 的时段保留 $U_k$ 贡献，或单独对照输出），避免用高覆盖率掩盖过程错误。

### 3.2 收益—时间曲线、固定时间切片与归一化 AUBT（主指标）
给定冻结归一化时长上限 $T_{\text{ref}}$（统一设为 $T_{\text{ref}} = 900.0\text{ s}$，覆盖 Round 1 最大自然完成时长 `892.613 s`；对于 $\ge 900\text{ s}$ 长轨迹另附 $1200\text{ s}$ 看门狗全窗视图）：
- **主指标 AUBT**：
$$\text{AUBT}(T_{\text{ref}}) = \frac{1}{T_{\text{ref}}} \int_{0}^{T_{\text{ref}}} U(t) \, dt$$
采用与 AUBC 完全一致的右连续阶跃保持模型（`step_hold_assumption`）与异常截尾原则，并同步报告 `aubt_clean_900s`。
- **固定时间切片 (`benefit_at_t_s`)**：在 $T \in \{30, 60, 120, 300, 600, 900\}\text{ s}$ 输出切片覆盖度与零错误严格切片值，便于直观对照早期冷启动与长尾收益收敛。

### 3.3 三目标帕累托前沿（理解收益 $\uparrow$、耗时 $\downarrow$、成本 $\downarrow$）
对任一点 $p = (U_p, t_p, c_p)$ 与 $q = (U_q, t_q, c_q)$：
$p$ 支配 $q$（$p \prec q$）当且仅当：
$$U_p \ge U_q \;\land\; t_p \le t_q \;\land\; c_p \le c_q \;\land\; (U_p > U_q \lor t_p < t_q \lor c_p < c_q)$$
统计程序与图表必须**统一并行输出以下两套帕累托前沿**（并在终稿层与可达层各自拆分）：
1. **普通帕累托前沿 (`standard_pareto_frontier`)**：对满足交付前提（终稿为 `state == "completed"`）的解直接按三目标 `(U_cov, T, C)` 求解非支配集，同时显式附注 `false_claims_total`。
2. **零错误严格前沿 (`zero_error_strict_pareto_frontier`)**：先行过滤保留 **`refuted_claims_count == 0 and overclaimed_assertions_count == 0`** 的无错解，再按 `(U_cov, T, C)` 求解非支配集，严禁让含错误断言的高速低价解支配或掩盖真正可靠的零错误观察结果。

同时保持**最终结果帕累托前沿 $\mathcal{P}_{\text{final}}$**与**观察过程可达前沿 $\mathcal{P}_{\text{achievable}}$**严格分表分图展示。

---

## 4. 预算熔断与在途模型请求超额风险核查口径

`bm01_round2_runner.py` 采取**单步响应后反应式计量（reactive post-step metering）**：仅当 DSH 宿主收到单次模型调用完整返回的 `assistant/message` 事件后，才会触发累计代理费用检查（`used_cny >= slot_cap`）并终止子进程。因此**存在因在途模型请求导致超过理论预算上限的可能性**：
1. **单步末尾自然超额**：若当前已累计接近 `slot_cap`，下一次在途请求完成后产生的单步增量可能越过 `slot_cap`（在 `deepseek-flash` 下常见单步增量为 `CNY 0.01–0.15`；极端高上下文 `32k outputTokens` 无缓存命中情况下理论单步峰值可达 `~CNY 0.56`）。
2. **强杀在途 HTTP 连接**：看门狗或异常中止执行 `proc.kill()` 时，若远端 API 请求已在途处理，账单侧可能按实际服务端生成 Token 计费，而本地 `sdk-receipts.jsonl` 未及写入该未完成轮次的 `usage`（即远端账单 $\ge$ 本地代理统计）。
3. **跨场次剩余启动门槛过低**：为防止在仅剩微薄残余额度时开启完整会话触发大额首步/视觉上下文开销，Runner 设有最小启动余额门禁（`MIN_SLOT_START_CNY = 0.35`）与预算预留告警，并在 `result.json` 中显式登记 `slot_budget_overshoot_cny` 与 `in_flight_abort_risk`。
