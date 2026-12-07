# SO-01 · 最小验证实验与预算审批计划 (`SO01_EXPERIMENT_PLAN`)

> **当前状态**：**阶段 1 零付费工程实现、DSH 宿主验收、打包与远端推送已 100% 完成 (`paid_model_requests = 0`)**；采用 **方案 ②** 进行第 2 阶段最小可控实验准备，**等待用户明确批准付费预算上限后才可执行**。

---

## 1. 阶段 1 确定性门禁状态（已全量通过）

1. **版本锁定**：`optimization/so01-observation-economy@1925c3ae783ec4454f7282151e43709d72021147`，完整记录于 [SO01_RELEASE_CANDIDATE_LOCK.json](../locks/SO01_RELEASE_CANDIDATE_LOCK.json)。
2. **宿主 6 场景确定性回归（[so01_stage1_verify.json](<LOCAL_VBM01_RUNTIME>/so01_accept/so01_stage1_verify.json)）**：全部 **6/6 PASS**（`C_so01_full_accept`, `C_vfr_and_static_accept`, `B_dynamic`, `C_static`, `C_dynamic_fallback`, `P2_pure_visual_isolation`）。
3. **五任务真实语料预检（[so01_task_preflight.json](<LOCAL_VBM01_RUNTIME>/so01_accept/so01_task_preflight.json)）**：`T09, T11, T07a, T02, T12` (`Condition C`) 全部 **5/5 PASS**，`video_open` 严格零计算、`11 -> 13` 工具动态解锁、`paid = 0`。

---

## 2. 阶段 2 执行方案（已选定 **方案 ②**：五场完整 VisuReach 优化回归实验）

- **执行条件**：仅跑 `VisuReach-SO01 (C)` × 5 场（`<LOCAL_VBM01_RUNTIME>/runs_so01`），与冻结同原片、同任务、同模型路由下的历史 `CP01-C` 基线做 **诊断性前后对照**。
- **统计边界声明**：由于样本量与单次随机性限制，**仅将历史 `CP01-C` 基线作为诊断性前后对照，绝不将单次运行结果宣称为严格因果证明或独立留出成绩**；评价协议冻结为 `2.0.1-cp01-round2-frozen`，评阅零付费。

### 2.1 对照基准核对（`CP01-C` 已核实精确基线统计）

| Task ID | 观测负载特征 | CP01-C Clean | CP01-C Wall (s) | CP01-C Model Wait (s) | CP01-C Proxy CNY | 交付图像 (唯一 / 重复 / 重复率) | `stop_rationality` | SO-01 重点验证点 |
|---|---|---:|---:|---:|---:|---|---|---|
| `T09_real_bottle_flip` | 208 帧高并发短片 | True (`5/5`基线) | 358.784s | 349.854s | **0.7815** | 90 (70 / **20** / 22.2%) | `redundant_loop_tail` | 方向 C `source_resample` 重叠复用 + 间距摘要 |
| `T11_m09_competing_trajectory` | 208 帧精细追踪竞争 | True | 489.085s | 467.948s | **0.8241** | **134** (105 / **29** / 21.6%) | `rational_complete` | 方向 A 多视图面板 + 方向 C 复用（且观察模型读面板视觉准确度是否持平） |
| `T07a_endpoints_active` | 500 帧边界 + 空隙排查 | True | 283.194s | 253.640s | **0.3046** | 51 (48 / 3 / 5.9%) | `productive_post_coverage_verification` | 方向 B 近邻提示/显式对齐（消除 `pts=7900` 单步 `0.0960 CNY` 误碰报错）并保持有效后置验证 |
| `T02_corner_indicator` | `M01` 600 帧角落灯定位 | True | 207.282s | 154.365s | **0.2732** | 28 (28 / 0 / 0.0%) | `rational_complete` | 方向 B `observation_query` 是否轻量触发 (`D2` 替代 `D1–D6` 过计算) + 近邻对齐 |
| `T12_m01_open_observation` | `M01` 600 帧开放观察 | True | 123.109s | 107.130s | **0.1766** | 15 (15 / 0 / 0.0%) | `rational_complete` | **零退化回归对照**：开放任务效率与零谬误是否保持 |
| **5 场基线合计** | — | **5 / 5** | **1461.454s** | **1332.937s** (`91.2%`) | **2.3600 CNY** | **318** (266 / **52** / **16.35%**) | — | `outputTokens = 185,237`, `totalTokens = 2,854,691` |

### 2.2 实验控制器与预算审批请求

- **执行入口**：[bm01_so01_runner.py](../tools/bm01_so01_runner.py)（硬性要求 `--run-approved --cap-cny <正向金额>`，缺省拒绝发起任何付费模型请求）
- **单场熔断上限**：`CNY 0.90 / slot`（考虑 `T11` 长下文波动，推荐 `--per-run-cap-cny 1.10`）
- **建议总预算上限**：**`CNY 4.00`**（基线同 5 场历史成本 `CNY 2.3600`，留 `~CNY 1.64` 安全冗余防长上下文单步超调；每场完成后立即持久化 `result.json`、`sdk-receipts.jsonl`、`auto_summary.json` 与 `SO01_RUN_SUMMARY.json`）。
- **备注**：如需同期补测开启 [watch_skill_pure_visual_mcp.py](../tools/watch_skill_pure_visual_mcp.py) 的 3 场受逃逸影响 `P2` 任务 (`T02, T07a, T11`)，可在后续或本次另行批准约 `+CNY 2.50` 单独追加。

> 等待用户明确批准付费预算上限后启动。在此之前严格保持 `paid_model_calls = 0`。
