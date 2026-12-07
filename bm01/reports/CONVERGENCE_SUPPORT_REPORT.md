# SO-01 · 观察收敛支持与尾部口径修正报告 (`CONVERGENCE_SUPPORT_REPORT`)

本报告对应研究方向 **C（观察收敛支持）** 以及 Benchmark `analyze_bm01.py` 中 **达标后长尾指标口径修订**。核心边界：**仅向 Agent 提供紧凑客观的状态/重复/区间决策依据，绝不自动替 Agent 停止观察，绝不设置累计看图上限。**

---

## 1. 会话级重复证据与已查/未查区间审计

### 1.1 历史 `C` 轨迹重复图像交付真实分布（6 重点任务离线精确审计）

| Focus Run | 总交付图像 | 唯一图像 | 重复图像数 (重复率) | 总图像体积 | 重复图像体积 (占比) | 重复来源工具分布 | 离线跟踪/去重耗时 |
|---|---:|---:|---:|---:|---:|---|---:|
| `R2:T09_real_bottle_flip__C` | 90 | 70 | **20 (22.2%)** | 15.09 MB | **3.32 MB (22.0%)** | `source_resample: 17`, `delivery_request: 3` | 2.6 ms |
| `B2:T11_m09_competing_trajectory__C` | 134 | 105 | **29 (21.6%)** | 21.42 MB | **4.69 MB (21.9%)** | `source_resample: 29` | 3.8 ms |
| `B2:T07a_endpoints_active__C` | 51 | 48 | 3 (5.9%) | 3.01 MB | 0.18 MB (5.9%) | `source_resample: 3` | 1.6 ms |
| `R2:T05_relation_evolution__C` | 78 | 73 | 5 (6.4%) | 3.14 MB | 0.20 MB (6.4%) | `source_resample: 5` | 2.5 ms |
| `B2:T02_corner_indicator__C` | 28 | 28 | 0 (0.0%) | 3.71 MB | 0.00 MB (0.0%) | `{}` | 1.0 ms |
| `B2:T12_m01_open_observation__C` | 15 | 15 | 0 (0.0%) | 2.10 MB | 0.00 MB (0.0%) | `{}` | 0.6 ms |

- 全量 13 场 `C` 轨迹共交付 `820` 张图，其中 **`97` 张 (`11.8%`) 为上下文中已出现过的完全相同 PNG**（仅 `T09` 与 `T11` 两片即贡献 `49` 张、合计 **`8.01 MB`**）。

---

## 2. 方向 C：紧凑决策支持状态设计（非强制、无上限）

### 2.1 会话级去重保护 (`duplicate_guard` 默认建议，支持显式重载)
- 在会话台账中按 `(video_sha256, pts, roi_key)` 维护已交付索引 `ev-*` 与图像 `sha256`。
- 当 `source_resample` 或 `delivery_request` 命中当前会话 **已交付完全一致的原图（且未显式传入 `allow_duplicates=true` / `force_redeliver=true`）** 时：
  - **不再重复编码同一张原始大图 PNG** 塞入工具图像附件块；
  - 改为在响应 `envelope` 内返回 **紧凑复用指针**，例如：
    `pts=1371 (1.371s): already_delivered -> reuse ev-00e0b5d66a90 (in context; pass allow_duplicates=true if re-attach needed)`。
  - 若一次 `source_resample` 请求的 8 个采样点中有 5 个已在先前上下文交付，则仅返回 3 张真正未看原图 + 5 条紧凑复用引用，**既保留 100% 证据可引用性与自主复查自由，又零成本切断重复 PNG 膨胀**。

### 2.2 紧凑覆盖状态摘要 (`compact_coverage_state`)
在 `source_resample`、`delivery_request` 与 `observation_coverage` 尾部附加一行约 **`125–169` 字符** 的机器可读覆盖摘要（离线重放生成平均仅耗时 **`0.6–3.8 ms`**）：

```json
{
  "unique_frames_seen": 70,
  "dup_frames_skipped_or_reused": 20,
  "covered_pts_spans": [[0, 6913]],
  "uncovered_pts_gaps_gt_0_5s": [],
  "max_inter_frame_gap_ms": 133
}
```

- **设计约束**：
  1. 明确声明「未见不等于不存在，已查密度决定时间分辨率上限」，**不包含**任何 `should_stop: true` 或“覆盖已足够”指令；
  2. 当整片（如 `T09`/`T11` 仅 `6.9s / 208` 帧）已无超过 `0.2s` 的大空隙且连续出现复用指针时，模型自身可凭该客观拓扑直接判断进一步采样无新增信息，从而自然收敛。

---

## 3. `analyze_bm01.py` 达标后行为与长尾指标口径修订

### 3.1 历史口径误标诊断
原 [analyze_bm01.py](../tools/analyze_bm01.py) 仅凭 `post_achievement_wall_s > 0.50 * wall_s and calls_after_ach >= 3` 将 **`T07a_endpoints_active__C`** 与 **`T09_real_bottle_flip__C`**、`T04_before_after_occlusion__B` 一同标为 `redundant_loop_tail`：

- **`T09_real_bottle_flip__C`（真冗余长尾）**：`71.95s` 达标后继续耗费 **`286.8s` (`79.9%` 总墙钟)**，且 `last_unique_image` 到结束耗时 **`176.98s` (`49.3%` 墙钟)**，期间交付 `17` 张重复图（全场重复 **`20/90 = 22.2%`**）。
- **`T07a_endpoints_active__C`（有效边界验证）**：`131.17s` 达标后虽延续 `152.0s`，但期间在 `3.4–3.6s`、`11.2–13.7s`、`15.9–16.4s` 等关键区间获取了 **`26` 张全新唯一图像（仅 `1` 张后置重复，全场重复仅 `5.9%`）**，完成了“未看空隙排查与 `TEST` 灯排除验证”。

### 3.2 已落地的指标与分类升级（51 场全量重跑已验证）
已更新 [analyze_bm01.py](../tools/analyze_bm01.py) 并重新生成全套 JSON/CSV，在不改动任何准确度得分的前提下新增 4 项精细字段并拆分两类终止理性分类：

1. **新增导出字段**（[bm01_metrics_report.json (sys_b2)](../evaluations/system_b2_metrics/bm01_metrics_report.json) 等三份报告及对应 `per_run_metrics.csv`）：
   - `post_achievement_unique_imgs` / `post_achievement_dup_imgs` / `post_achievement_dup_rate`
   - `post_achievement_verification_calls`
2. **细分 `stop_rationality` 判定规则**：
   - **`redundant_loop_tail`**：满足 `(post_last_unique_wall_s > 0.45 * wall_s 且 dup_imgs >= 15)` 或 `(post_achievement_wall_s > 0.50 * wall_s 且 calls_after_ach >= 3 且 (post_achievement_unique_imgs == 0 或 post_achievement_dup_imgs >= 8 或 post_achievement_dup_rate >= 0.30))`。
     → 重算命中：`R2:T09_real_bottle_flip__C` (`post_ach_dup=17`) 与 `R1:T04_before_after_occlusion__B` (`post_ach_dup=10`)。
   - **`productive_post_coverage_verification`**：达标后时长占比 `> 50%` 且调用 `>= 3` 次，但持续获取新唯一证据且重复率低。
     → 重算命中：`B2:T07a_endpoints_active__C` (`post_ach_u=26, post_ach_dup=1`)。

---

## 4. 可确定 vs 待真实验证结论分离

- **已确定验证**：SHA-256 / `(pts, roi)` 去重可在 `< 4 ms` 内精确识别 100% 重复附件并压缩覆盖状态至 `125–169` 字符；`T07a__C` 与 `T09__C` 已通过更新后的 `analyze_bm01.py` 实现稳定、客观的后置区分。
- **待真实 Agent 验证**：Agent 收到 `already_delivered -> reuse ev-*` 提示和 `covered_pts_spans` 后，在 `T09` / `T11` 等短片上是否减少重叠重采并在达标后更早收敛。
