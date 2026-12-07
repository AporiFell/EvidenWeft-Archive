# VisuReach-BM01 · Round 2 实验准备与预算方案 (ROUND2_EXPERIMENT_PLAN)

- **方案状态**: **待用户批准后执行付费调用**（`authorized = false`，当前准备与预检阶段 `paid_model_calls = 0`）
- **基线检查点**: `checkpoint-01-autonomous-observation`（不开展新算法研究，不修改冻结源码、不合并 `main`、不发布 Release、不修改 Round 1 `<LOCAL_VBM01_RUNTIME>/runs\*` 20 场历史轨迹）
- **评价协议版本**: `2.0.1-cp01-round2-frozen`（[BENCHMARK_PROTOCOL.md](../protocols/BENCHMARK_PROTOCOL.md) · [METRIC_SPECIFICATION.md](../protocols/METRIC_SPECIFICATION.md) — 已冻结口径修订，不修改三个核心项目实现）

---

## 1. Checkpoint 01 精确版本锁与条件控制 ([RELEASE_CANDIDATE_LOCK.json](../locks/RELEASE_CANDIDATE_LOCK.json))

| 条件 | 插件 / 运行时 | 仓库与分支 | 精确锁定 Commit / Tag | 关键配置与隔离控制 |
|---|---|---|---|---|
| **A** | `@local/dsh-video-observer@0.7.0-rc.1` (`timeCondition`) | `AporiFell/dsh-visureach` (`bm01/cr08-integrated`) | `2fe76fa319725e721e1aaba15c351603e00504ff` *(tag `checkpoint-01-autonomous-observation`)* | `demandScope="scope"`, `disclosureMode="static"`（7 基础时间工具），`frameLimit=0` |
| **B** | VisuReach + `EvidenWeft` (`CR-08 scope`) | 同上 + `AporiFell/EvidenWeft` (`bm01/cr08-win-fix`) | `2fe76fa3` + `3661b42377c85ae2eda134d25758ced35620fd3c` *(同 Tag)* | `demandScope="scope"`（禁止未经请求后台全量计算），`disclosureMode="dynamic"`（初始 **8** 工具，动态注册至 38），`frameLimit=0` |
| **C** | VisuReach + `EvidenWeft` + `PrediLoom` | 同上 + `AporiFell/PrediLoom` (`fix/pl04-constraint-propagation`) | `2fe76fa3` + `3661b423` + `9e212088c930bce2e02d24ef74dbc337ab0a0726` *(同 Tag)* | 与 B **完全相同的动态披露机制**，额外开放 `requirement_query` / `requirement_expand`（初始 **10** 工具），不强迫调用 PL，`frameLimit=0` |
| **P1** | `dsh-video-storyboard` | `SAOS-3624/dsh-video-storyboard` | `0.8.3` / `7fa3d7be93bbadda1699b602486e55bb7a9414eb` | 保留原生 8 工具与默认宫格/预算/zoom 策略 |
| **P2** | `watch-skill` | `oxbshw/watch-skill` | `1.4.3` / `f1317c8fe64744a606c31867b05fbbe3144268c6` (`core-v1.4.3`) | 保留原生 `watch-skill serve` MCP、隔离 `WATCHSKILL_DATA_DIR` 与原生采样/去重限制 |

- **统一生成路由**：`provider = "deepseek-account"`, `model = "deepseek-flash"`, `reasoningEffort = "max"`, `maxTokens = 32768`，单场看门狗超时 `1200s`，标准化参考区间 `B_ref = CNY 1.00`、`T_ref = 900s`。

---

## 2. Batch 1 全部十场无付费预检实测结果 (`paid_model_requests = 0`)

经升级后的 [bm01_round2_runner.py](../tools/bm01_round2_runner.py) `--preflight-only` 与进程树资源采样器 [win_proc_monitor.py](../tools/win_proc_monitor.py) 在 10 个独立隔离会话中实机预检完成（完整收据存于 `<LOCAL_VBM01_RUNTIME>/cr08_accept\round2_preflight.json`）：

| Slot ID | Init -> Final Tools | Wall (s) | CPU Total (s) | Peak RSS (MiB) | Paid Calls |
|---|---:|---:|---:|---:|---:|
| `T09_real_bottle_flip__A` | `7 -> 7` | 51.687 | 3.172 | 174.906 | 0 |
| `T09_real_bottle_flip__B` | `8 -> 15` | 32.160 | 2.188 | 177.293 | 0 |
| `T09_real_bottle_flip__C` | `10 -> 17` | 32.299 | 2.172 | 187.160 | 0 |
| `T09_real_bottle_flip__P1` | `8 -> 8` | 32.142 | 1.828 | 170.941 | 0 |
| `T09_real_bottle_flip__P2` | `42 -> 42` | 31.741 | 5.688 | 336.383 | 0 |
| `T05_relation_evolution__A` | `7 -> 7` | 32.606 | 2.500 | 193.828 | 0 |
| `T05_relation_evolution__B` | `8 -> 15` | 32.752 | 2.828 | 196.895 | 0 |
| `T05_relation_evolution__C` | `10 -> 17` | 33.247 | 3.219 | 195.766 | 0 |
| `T05_relation_evolution__P1` | `8 -> 8` | 31.689 | 2.234 | 189.137 | 0 |
| `T05_relation_evolution__P2` | `42 -> 42` | 31.856 | 6.750 | 338.891 | 0 |

---

## 3. 实验与评阅分项预算计划（取得用户批准后启动）

### 3.1 观察实验预算（严格分离）

| 批次 | 目标任务与条件 | 独立会话数 | 估算均值（参考 R1） | 建议预算上限 (`--cap-cny`) | 备注 |
|---|---|---:|---:|---:|---|
| **Batch 1（本轮优先）** | `T09_real_bottle_flip` (`A, B, C, P1, P2`) + `T05_relation_evolution` (`A, B, C, P1, P2`) | **10 场** | ~CNY 0.43/场 | **CNY 5.50** | 单场熔断 `--per-run-cap-cny = 2.50`；预估总额 `CNY 3.80 – 5.20` |
| **Batch 2（保留待批）** | `T07a_endpoints_active` + `T07b_endpoints_control`（5 条件配对） | **10 场** | ~CNY 0.43/场 | **CNY 5.50** | 不自动启动，待 Batch 1 完成复盘后单独申请 |
| **Batch 3（保留隔离）** | 单变量隔离 `I1–I4`（[run_model_isolation.py](../tools/run_model_isolation.py)） | 14 次短调用 | ~CNY 0.04–0.06/次 | **CNY 1.20** | 不自动启动 |

### 3.2 预算熔断与在途模型请求超额风险核查（协议修订第 7 项）

经核查 [bm01_round2_runner.py](../tools/bm01_round2_runner.py) 源码，**预算熔断确实可能因在途模型请求产生有限超额费用**：
1. **单步末尾反应式计量超额**：DSH 宿主仅在单步 LLM 调用完整结束并发射 `assistant/message` 后才会回报 `usage`；若当前已接近 `slot_cap`，该在途单步完成后产生的最后一次增量可能越过 `slot_cap`（`deepseek-flash` 下常规单步约 `CNY 0.01–0.15`；极端无缓存高上下文 `32k output` 理论单步上限约 `CNY 0.56`）。
2. **强杀在途连接账单偏差**：触发 `budget_guard` / `watchdog` 时调用 `host.close(orderly=False)` 终止本地宿主进程；若此时已有服务端 HTTP 请求在途生成，远端账户实际扣费可能高于本地 `sdk-receipts.jsonl` 已落盘代理汇总。
3. **工程收紧措施（已实装于 `bm01_round2_runner.py`）**：
   - 将最小残余启动门禁从 `CNY 0.10` 提升至 `min_slot_start_cny = CNY 0.25`；
   - 当本场受总预算余量约束（`remaining < per_run_cap`）时，启用 `soft_step_reserve_cny = CNY 0.08` 提前触发 `guard_trigger = slot_cap - 0.08`，压缩末步跨线风险；
   - 在每场 `result.json` 明确记录 `slot_cap_cny`、`slot_budget_overshoot_cny` 与 `in_flight_llm_on_close`。

### 3.3 评阅与统计费用（零付费默认方案）

| 评阅环节 | 工具 / 方式 | 预算费用 | 说明 |
|---|---|---:|---|
| **确定性核验、七维统计、时间切片与双帕累托出图** | [analyze_bm01.py](../tools/analyze_bm01.py)、[plot_bm01.py](../tools/plot_bm01.py)、`deterministic_claim_audit.py` | **CNY 0.0000** | 零 LLM 调用 |
| **语义主张与中间检查点评阅（当前锁定）** | 人工 / 本地脚本对照 `EVALUATION_LOCK.json` 逐条核验同期文本与台账 | **CNY 0.0000** | 暂不引入付费评阅调用 |

---

## 4. 每场落盘与最终交付约束

1. 每完成 **1 场**观察立即原子落盘 `sdk-receipts.jsonl`、`result.json`、`auto_summary.json`，同步更新 `ROUND2_SUMMARY.json` 与 `RUN_INDEX.md` 第 5 节（含 `1st Img / Orig (s)`、`Wall (s)`、`RTF`、`CPU (s)`、`Peak RSS (MB)`、`Proxy CNY`）。
2. 如遇上游中断、异常超时或预算熔断，如实记录停机状态与部分收据，不自动扩跑、不静默重构。
3. 全部 10 场完成后运行 `analyze_bm01.py` 与 `plot_bm01.py` 生成最终七维原始指标、非单调收益曲线（缺同期中间台账者标 `unavailable`）、最终结果 vs 观察过程可达帕累托前沿及 8 步错因归因报告，不作超出样本范围的普遍化结论。
