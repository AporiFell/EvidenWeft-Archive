# SO-02 · 完整产品工程性能汇总与最小验证准备总览 (`SO02_PRODUCT_PERFORMANCE_SUMMARY`)

> **口径与状态声明**：本汇总整合阶段一工程验收（[SO02_PERFORMANCE_REPORT.md](SO02_PERFORMANCE_REPORT.md)）、补充口径与缓存键审计（[SO02_SUPPLEMENTARY_PERFORMANCE_AND_CACHE_AUDIT.md](SO02_SUPPLEMENTARY_PERFORMANCE_AND_CACHE_AUDIT.md)）及六条真实轨迹离线重放（[SO02_OFFLINE_REPLAY_REPORT.md](SO02_OFFLINE_REPLAY_REPORT.md)），全程 **0 次付费模型调用**。所有冻结版本锁、历史运行目录（`runs*`）及竞品实现保持完全未改动，**不自动启动新的真实 Agent 实验**。

---

## 1. 候选版本锁与验证工具链清单（全部冻结可复现）

- **版本锁文件**：[SO02_RELEASE_CANDIDATE_LOCK.json](../locks/SO02_RELEASE_CANDIDATE_LOCK.json)
  - **`dsh-visureach`**：`optimization/so02-spatial-demand @ cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a`（`@local/dsh-video-observer@0.7.0-rc.2`，打包 [local-dsh-video-observer-0.7.0-rc.2.tgz](<LOCAL_VBM01_RUNTIME>/pack/so02/local-dsh-video-observer-0.7.0-rc.2.tgz)）
  - **`EvidenWeft`**：`optimization/so02-spatial-demand @ dc61f595626f8285dc757536d4e5f46039d4b161`（`evidenweft-runtime==0.7.0rc2`，打包 [evidenweft_runtime-0.7.0rc2-py3-none-any.whl](<LOCAL_VBM01_RUNTIME>/pack/so02/evidenweft_runtime-0.7.0rc2-py3-none-any.whl)）
  - **`Checkpoint 01` & `Checkpoint 02 (SO-01)`**：保持只读冻结，未合并 `main`。
- **完整确定性验证与复现脚本**：
  - 宿主 6 场景与回归验收：`run_so02_stage1_accept.py` → [so02_stage1_verify.json](<LOCAL_VBM01_RUNTIME>/so02_accept/so02_stage1_verify.json)（6/6 PASS）
  - 空间等价 / 断点恢复 / 单点对比：`run_so02_parity_and_perf.py`、[run_so02_extra_checks.py](../tools/run_so02_extra_checks.py) → [so02_cp02_head_to_head_benchmark.json](../evaluations/so02_cp02_head_to_head_benchmark.json)、[so02_extra_verification.json](../evaluations/so02_extra_verification.json)
  - 同语义 6 矩阵与缓存审计：[run_so02_sem_decomp.py](../tools/run_so02_sem_decomp.py) → [so02_semantic_decomposition_and_cache_audit.json](../evaluations/so02_semantic_decomposition_and_cache_audit.json)
  - 6 轨迹离线重放：[run_so02_trace_replay.py](../tools/run_so02_trace_replay.py) + [so02_trace_replay_probe.mjs](../tools/so02_trace_replay_probe.mjs) → [so02_trace_replay_comparison.json](../evaluations/so02_trace_replay_comparison.json)

---

## 2. 完整产品当前性能表现汇总（工程层面，不含模型等待）

| 测量层次与对照范围 | `CP02` 实测 | `SO-02` 实测 | 净变化与语义归因 |
|---|---:|---:|---|
| **单点 `T02` 完整请求（严格同语义 `global_filtered`, `D2+R0/R1/R3/R4`）** | `133.5340 s` / `9,324` 文件 | **`19.7051 s`** / **`25`** 文件 | **`6.78×`** 纯工程同语义加速（批写、静止对前置剪枝、共享解码），CPU `-65.7%`，内存 `-355.46 MB` |
| **单点 `T02` 完整请求（`roi_local` `D2` + 全局关系）** | `133.5340 s` | **`19.3523 s`** / `26` 文件 | 比 `global_filtered` 快 `0.3528 s`，关系臂保持 `full_frame_global` |
| **单点 `T02` 纯 `D2` 无关系（`global_filtered` / `roi_local`）** | `9.6841 s` / `617` 文件 | **`3.5305 s`** / **`2.8395 s`** | 纯 `D2` 同语义 `2.74×`；切入 `roi_local` 再缩 `-19.6%`（`parity=false`） |
| **单点 `T05` 重关系演化（`4..18s`, `D2+R0..E`, `global_filtered`）** | `107.8520 s` / `9,444` 文件 | **`23.6163 s`** / **`25`** 文件 | **`4.57×`**（跳过 `1,113` 静止对，`5,407` 路由 + `317` `E` 链逐条全等） |
| **连续会话 `T02` 4 连查（冷查+复查+平移ROI+无ROI全帧）** | `142.2396 s` / `9,331` 文件 | **`24.3980 s`** / **`42`** 文件 | **`5.83×`**；重叠平移 ROI `12.4522 s → 1.4268 s`（`0` 解码、`599/599` 配准与 `406/406` `R0` 复用） |
| **SO-01 五条完整轨迹离线重放合计（`T02, T12, T07a, T09, T11`）** | `228.1582 s` 工具墙钟<br>`10,748` 文件 | **`108.9249 s`** 工具墙钟 (`-52.3%`)<br>**`356`** 文件 (`-96.7%`) | `first_original_frame` 均值 `3.8552 → 2.8271 s` (`-26.7%`)；CPU `205.89 → 166.58 s`；**`237/237` PNG 字节一致** |
| **`T08` 4 分钟长视频（`240s, 2400f, 47 calls`）历史轨迹重放** | `287.9319 s` / `7,385` 文件 | **`263.4065 s`** (`-8.5%`) / **`2,617`** 文件 | 首图 `96.24 → 82.10 s`；`computation-units` **`4,856 → 88` (`-98.2%`)**；`context_resample(ROI)` **`1.99×`**；**`79/79` PNG 一致** |

### 当前体系的性能边界（客观诊断）
1. **全局遗留工具与非空间扫描仍由全长计算主导**：在 `T12`（全片无 ROI `catalog_search D1/D3/D4/D5` 占 **`49.98 s / 65.61 s`**）与历史 `T08`（全片无 ROI `change_search + change_triggers` 占 **`220.55 s / 263.41 s`**）中，`SO-02` 严格守住“不对无 ROI 请求盲裁剪”边界，因此工具耗时下降温和；真正能否压缩长视频工具开销，取决于自主 Agent 在具备 `observation_query(roi=...)` 的完整 `SO-02` 产品下所选路径。
2. **双路 `rgb24/bgr24` 栅格一致性无损保证**：在需要关系光流时采用单次 FFmpeg 解码 `split` 分流（避免独立 scaling 的 ±4 灰阶偏移）；在仅需变更维度 `D` 时仅保存 `rgb24`，节省内存与解码成本。
3. **语义与后续请求隔离已严格到位**：`global_filtered` 允许全帧命中（`~0.003 s`），`roi_local` 严格按 `(ranking_scope, roi)` 隔离缓存（`T07a` 实测零跨区误命中），且明确下游差异不可由离线重放直接替代。

---

## 3. 下一轮真实 Agent 最小验证计划与预算汇总

完整设计见 [SO02_EXPERIMENT_PLAN.md](../plans/SO02_EXPERIMENT_PLAN.md)，关键参数如下：

- **被测对象**：完整 `VisuReach-SO02 (C)`（**无模块消融**、**不强制工具选择**、冻结 `2.0.1` 七维体系 + 真实 `AUBC/AUBT` + `[S]/[Z]/[CZ]` 三目标帕累托前沿对照 `CP01-C / SO01-C / P1 / P2`）。
- **推荐主方案（方案 ①：3 场核心验证 — `T02 + T12 + T08`）**：
  - `T02` 验证工程端到端提速是否推动总墙钟反超 `P1` 并独占 `[S/Z/CZ]` 前沿；
  - `T12` 验证无 ROI 开放观察零退化与过程可观测性保持；
  - `T08` 首次实测 `SO-02 (dynamic)` 在 240s 长视频上的自主定位收敛速度、首次原图延迟及无二次告警误报稳定性；
  - **预算申请**：硬熔断总上限 **`CNY 2.00`**（历史同 3 场参考合计数 `CNY 0.8640`，含 `CNY 0.15` 在途预留后有效守卫 `CNY 1.85`，单槽上限 `CNY 0.90`）。
- **可选扩展方案（方案 ②：追加 `T07a + T11` 共 5 场）**：
  - **预算申请**：硬熔断总上限 **`CNY 3.20`**（单槽上限 `CNY 1.10`）。

> **停止确认**：全部测量数据、版本锁、重放工具及验证计划已归档完毕；**零付费模型调用，未启动任何新实验**，等待下一步指令。
