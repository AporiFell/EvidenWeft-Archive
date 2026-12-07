# SO-02 · 最小规模完整产品真实 Agent 验证方案 (`SO02_EXPERIMENT_PLAN`)

> **当前状态**：SO-02 工程实现、DSH 宿主 6 场景验收、语义分解、缓存键审计与 6 轨迹离线重放均已全部完成（**`paid_model_calls = 0`**），**等待用户审核并明确批准预算上限；本阶段停止于此，绝不自动发起任何真实付费实验。**

---

## 1. 设计依据与总体边界

1. **为什么优先选取 `T02`、`T12`、`T08` 三项任务（最小 3 场核心验证）**：
   - **`T02_corner_indicator`（SO-02 空间需求执行首要命中项）**：离线重放工具墙钟由 `136.50 s` 降至 `22.71 s`（`-83.4%`，`6.01×`），CPU 减半（`-56.2%`）。在 `SO01-C` 真实运行中，模型等待仅 `71.02 s`、总费用仅 `CNY 0.1378`，唯独 `observation_query` 单次工具耗去 `129.49 s` 导致总耗时滞留 `205.69 s`（略慢于 `P1` 的 `198.7 s`）。在 SO-02 下实测，可直观验证完整产品能否在**零退化、半成本（`~CNY 0.14` vs `P1 0.28`）**下突破总墙钟瓶颈、独立领跑三目标帕累托前沿，并观察 Agent 是否收敛至更轻量的 `D2` 请求。
   - **`T12_m01_open_observation`（开放观察无先验 ROI 回归与收益稳定性项）**：离线重放显示无 ROI 的 `observation_query` 已加速至 `3.54 s`（首图延迟 `11.13 s → 5.82 s`），但全片 `catalog_search(D1/D3/D4/D5)` 仍诚实保留全帧计算（`~50 s`）。需在真实 Agent 下检验：无预先提示具体待查区域时，SO-02 的局部/全局作用域隔离与完整交付是否保持 `3/3` 事实覆盖、`0` 误判与连续过程可观测性（`AUBC / AUBT`）。
   - **`T08_long_localization`（240s / 2,400 帧长视频端到端验证项）**：离线重放原样回放 Round 1 历史调用时，工具总耗时仅从 `287.93 s` 降至 `263.41 s`（`-8.5%`），因为历史 Round 1 Agent 未配备 `observation_query` 而全片盲扫 `change_search` (`79.20 s`) + `change_triggers` (`141.36 s`)。真实运行 SO-02 产品（`dynamic` 揭示 + `observation_query` ROI + `evidence_view_pack` + `source_resample` 去重）能首次真实检验：**长视频上完整产品自主选择局部观察路线后，端到端壁钟（Round 1 基线 `758.20 s`）、首次原图延迟（Round 1 `350.18 s`）、工具报错（Round 1 `7` 次）与成本（Round 1 `CNY 0.4257`）的实际变化，以及对抗 `P1 (134.73 s / CNY 0.1967)` / `P2 (174.98 s / 1 Overclaimed)` 时的前沿位置演化。**
2. **明确排除项与合规承诺**：
   - **不开展模块消融**（不跑 `A` / `B` 内部拆分，仅跑完整产品 `VisuReach-SO02 (C)`）；
   - **不冻结/不强制策略**（不向 Agent 暗示必须使用 `roi`、`roi_local` 或 `evidence_view_pack`，保持完整工具自由与 `dynamic` 揭示）；
   - **不改写历史冻结记录**：继续保留 `CP01`（`<LOCAL_VBM01_RUNTIME>/runs*`）与 `CP02 / SO01`（`<LOCAL_VBM01_RUNTIME>/runs_so01`）原状，`T02` / `T12` 与 `CP01-C / SO01-C / P1 / P2` 做回归与前后演化对照，`T08` 与历史 Round 1 `C / P1 / P2` 做跨版本诊断对照（声明 `T08` 由 Round 1 `static` 配置升级为 `SO-02` 标准 `dynamic` 产品配置）。

---

## 2. 实验配置、参照基线与评价体系

### 2.1 被测构建与运行时锁定
- **唯一待测条件**：完整产品 `VisuReach-SO02 (C)`（输出独立目录 `<LOCAL_VBM01_RUNTIME>/runs_so02`）
  - **dsh-visureach**：[SO02_RELEASE_CANDIDATE_LOCK.json](../locks/SO02_RELEASE_CANDIDATE_LOCK.json) 锁定的 `optimization/so02-spatial-demand @ cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a`（已安装至 `<LOCAL_VBM01_RUNTIME>/install\visureach-so02`）
  - **EvidenWeft**：`optimization/so02-spatial-demand @ dc61f595626f8285dc757536d4e5f46039d4b161`（已安装至 `<LOCAL_VBM01_RUNTIME>/so02-venv`）
  - **运行时参数**：沿用冻结产品参数 `ic01=true`, `fullSourceIndex=true`, `demandScope="scope"`, `sampleFps=5`, `frameLimit=0`, `disclosureMode="dynamic"`；模型路由、生成参数及任务 Prompt 与 `SO-01` 完全一致。

### 2.2 三任务精确历史参照基线

| 任务 ID (`source`, 帧数) | 对照版本 | Clean | 事实 / 误判 / 未知 | 总墙钟 (`Wall s`) | `Model Wait` / `Tool Exec` (`s`) | 首次原图 (`s`) | 代理费用 (`CNY`) | 工具调用 `(Err)` | 主要对比假说 |
|---|---|---:|---|---:|---|---:|---:|---:|---|
| **`T02_corner_indicator`**<br>(`M01`, `24s`, `600f`) | `CP01-C` | `Yes` | `3/3`, `0`, `2/2` | `207.282` | `154.365` / `51.0` | `14.000` | `0.2732` | `24 (1)` | 基线对照 |
|  | `SO01-C (CP02)` | `Yes` | `3/3`, `0`, `2/2` | `205.694` | `71.023` / `133.023` | `10.525` | **`0.1378`** | **`9 (0)`** | 检验 `tool_exec` 骤降能否带来端到端总墙钟逼近/超越 `P1 (198.7s)` |
|  | `P1` / `P2` | `Yes/Yes` | `3/3`, `0`, `2/2` | `198.7` / `313.3` | — | `7.78` / `16.71` | `0.2761` / `0.3985` | `22(1)` / `25(1)` | 三目标帕累托竞争 |
| **`T12_m01_open_observation`**<br>(`M01`, `24s`, `600f`) | `CP01-C` | `Yes` | `3/3`, `0`, `1/1` | **`123.109`** | `107.130` / `14.2` | `17.290` | **`0.1766`** | `11 (0)` | 零退化开放观察与经济性对照 |
|  | `SO01-C (CP02)` | `Yes` | `3/3`, `0`, `1/1` | `202.071` | `131.503` / `68.414` | `24.404` | `0.3005` | `23 (0)` | 验证连续中间汇报 (`AUBC=0.8195`, `AUBT=0.8747`) 与无退化 |
| **`T08_long_localization`**<br>(`M08`, `240s`, `2400f`) | `Round1-C` (`static`) | `Yes` | `3/3`, `0`, `1/1` | `758.201` | `253.556` / `502.168` | `350.180` | `0.4257` | `47 (7)` | 跨代对比长视频 `tool_exec`、`first_image`、`RTF`、`AUBT (0.4398)` 与误报率 |
|  | `Round1-P1` / `P2` | `Yes/No` | `3/3, 0` / `3/3, 1` | `134.730` / `174.984` | — | — | `0.1967` / `0.1849` | `15(1)` / `13(0)` | `P1` 居 `[S, Z, CZ]` 前沿、`P2` 存在 `1 Overclaimed` |

### 2.3 冻结评价体系与产出规范
继续沿用冻结评价协议 `2.0.1`（**评阅阶段 0 次付费模型调用**）：
1. **七大维度完整采计**：`Understanding`、`Speed`（含 `first_original_frame_latency_s`, `model_wait`, `tool_exec`, `rtf`）、`Cost`、`Evidence`（含真实 `bytes` / `pixels` / `citation_integrity` / `duplicate_images`）、`Autonomy`（含盲区补采、反证验证、停止合理性）、`Reliability`、`Resources`（OS CPU + 峰值 RSS + 持久化/缓存字节），并补充记录 SO-02 新增遥测字段 `ranking_scope`（`global_filtered` vs `roi_local`）与 `computed_region`。
2. **收益—时间 / 收益—成本曲线**：严格仅对真实存在同期 `public_intermediate` 检查点的 `observed_continuous` 轨迹绘制阶梯曲线与积分 **`AUBC`**、**`AUBT`**；`endpoint_only` 轨迹绝不伪造中间得分。
3. **三目标帕累托前沿**：在目标 `(U ↑, Wall ↓, Proxy CNY ↓)` 下同时报告 **标准前沿 (`[S]`)**、**零错误非支配前沿 (`[Z]`: `false_claims == 0`)** 与 **完整正确非支配前沿 (`[CZ]`: `false_claims == 0` 且 `complete`)** 对照 `CP01-C / SO01-C / P1 / P2`。

---

## 3. 执行方案选项与预算熔断控制（等待审批）

沿用带硬熔断守卫的协调器机制（需显式 `--run-approved --cap-cny` 且实装 `CNY 0.15` 全局在途超调预留），提供最小执行方案如下：

- **推荐主方案（方案 ①：最小 3 场核心验证 — `T02 + T12 + T08` × `VisuReach-SO02`）**：
  - 历史同 3 场参照总费用：`0.1378 + 0.3005 + 0.4257 = CNY 0.8640`。
  - **申请批准总预算上限**：**`CNY 2.00`**（含 `CNY 0.15` 在途预留后有效总守卫 `CNY 1.85`；单槽熔断上限 `CNY 0.90 / slot`，足以安全容纳长视频 `T08` 多轮视觉上下文）。
  - 预计执行墙钟：约 `8–15 分钟`（视 `T08` 自主探索轮次而定）。
- **可选扩展方案（方案 ②：5 场扩展验证 — 追加 `T07a` 与 `T11`）**：
  - 若希望同期在真实 Agent 中观察 `T07a` 的“先 `roi_local` 后无 ROI `global_filtered`”混合查询表现与 `T11` 零回归表现，可将批次扩至 `T02, T12, T08, T07a, T11` 共 5 场（历史总费 `~CNY 1.7573`，建议批准预算上限 **`CNY 3.20`**，单槽 `CNY 1.10`）。

> **当前停步状态**：已就绪所有离线对比数据与方案规范，**零付费模型调用**，未创建或运行任何新付费轨迹；等待用户确认采用 **方案 ①（`CNY 2.00`）** 或 **方案 ②（`CNY 3.20`）** 后，再由专用 runner 脚本启动执行。
