# SO-02 · 真实 DSH 宿主端到端验收报告 (`SO02_HOST_ACCEPTANCE_REPORT`)

本报告记录 `@local/dsh-video-observer@0.7.0-rc.2` (`<LOCAL_VBM01_RUNTIME>/install\visureach-so02`) 与 `evidenweft-runtime==0.7.0rc2` (`<LOCAL_VBM01_RUNTIME>/so02-venv`) 在 **真实 DeepSeek Harness (`--profile sdk` / `ctx.tools` / `attachment-local` / `session-persistence-jsonl` / `storage-json`)** 下的全模式离线宿主验收结果（[so02_stage1_verify.json](<LOCAL_VBM01_RUNTIME>/so02_accept/so02_stage1_verify.json)，`paid_model_requests = 0`）。

---

## 1. 六模式全量宿主执行摘要

| 宿主验收模式 | 结论 | 初始→最终工具数 (`Schema 字节`) | 执行墙钟 (`s`) | 付费模型调用 |
|---|---|---|---|---:|
| **`C_so02_full_accept`** (`dynamic`, `M02`, ROI + 重叠 ROI + `R0/R1/R3/R4` + 组合裁图 + 溯源 + VFR/重叠复用) | **`passed`** | `11` (`12,716 B`) → `19` (`18,950 B`) | `49.237 s` | **`0`** |
| **`C_vfr_and_static_accept`** (非均匀 VFR 对齐 + 同像素不同 PTS 分离) | **`passed`** | `11` (`12,716 B`) → `11` (`12,716 B`) | `33.611 s` | **`0`** |
| **`B_dynamic`** (`dynamic`, 隐藏 `requirement_query/expand`) | **`passed`** | `9` (`10,366 B`) → `9` (`10,366 B`) | `37.807 s` | **`0`** |
| **`C_static`** (`static` 全量注册) | **`passed`** | `42` (`35,917 B`) → `42` (`35,917 B`) | `37.799 s` | **`0`** |
| **`C_dynamic_fallback`** (动态回退全量注册) | **`passed`** | `42` (`35,917 B`) → `42` (`35,917 B`) | `37.918 s` | **`0`** |
| **`P2_pure_visual_isolation`** (`watch-skill==1.4.3` 纯视觉 MCP 隔离校验) | **`passed`** | `19` (`10,448 B`) → `19` (`10,448 B`) | `31.802 s` | **`0`** |

---

## 2. SO-02 新增空间需求与关系契约宿主实测核查 (`C_so02_full_accept`)

1. **`video_open` 零自动视觉计算**：`opened.visual_computation === "uncomputed"`，`750` 源帧未产生任何 `.png`、`.raw`、`.pak`、`.zlib`、`routes.json` 或 `complete.json`。
2. **`observation_query` 空间计算范围完整披露**：
   - 调用 `{ start: 12.0, end: 16.0, roi: [80, 160, 460, 200], intent: "custom_open_unlisted_intent" }`：
     - 返回 `computed_dimensions: ["D2"]`，`full_frame_computed_dimensions: []`，`roi_scoped_computations.length == 1`；
     - `output_roi_native_xywh: [80, 160, 460, 200]`，`actual_computed_region_native_xywh: [0, 32, 668, 456]`，`support_neighborhood_px: 32`；
     - `global_shared_context` 明确列出 `["full_frame_phase_registration", "global_area_denominator", "global_sharpness_quality"]`；
     - `ranking_scope: "roi_local"`，`parity_with_global_filtered: false`，`uncomputed_scope.outside_roi_note` 明确标注护城河外区域保持 `"uncomputed"`。
3. **重叠 ROI 查询共享解码与配准复用**：
   - 紧接查询 `{ start: 12.0, end: 16.0, roi: [200, 180, 300, 160] }`：
     - `demand_cache_hit: false`（独立 `catalog.json` 不串缓存），`roi_scoped_computations.length == 2`；
     - **`raster_emitted_by_decoder == 0`**（零重解），**`registration_cache_hits == 749`**。
4. **`global_filtered` 保留与越界严格拒绝**：
   - 传入 `ranking_scope: "global_filtered"` 后 `parity_with_global_filtered: true` 且 `full_frame_computed_dimensions` 正确登记 `"D2"`；
   - 越界 ROI `[1200, 700, 200, 200]` 抛出拒绝错误（含 `never clamped`）。
5. **显式关系零静默省略（含 `R1`）**：
   - 传入 `relations: ["R0", "R1", "R3", "R4"]` 时，`mapped_relations` 与 `computed_relations` 均完整包含全部 4 通道，`relation_spatial_scope: "full_frame_global"`，并直接返回零图片 `relation_candidates` 摘要。
6. **SO-01 全部既有宿主不变量保持通过**：
   - 动态按需解锁 `11 -> 13 -> 19`；`delivery_request` 等距双侧候选与 `nearest_after/nearest_before` 对齐；`evidence_view_pack` `scale=1` 宿主附件校验 `pixel_parity_max_diff = 0`、`host_attachment_dimensions_verified = true`；`evidence_reference` 与 `observation_record(claim_scope="visual_region")` 溯源检验通过；`VFR` 与静态同像素多 PTS (`identical_pixel_different_pts_count >= 2`) 全部通过；`P2` 严格暴露 `16` 个纯视觉工具、`0` 个禁用工具泄露。
