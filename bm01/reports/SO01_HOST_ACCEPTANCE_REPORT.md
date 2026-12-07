# SO-01 · 真实 DSH 宿主端到端验收报告 (`SO01_HOST_ACCEPTANCE_REPORT`)

本报告基于 **真实 DeepSeek Harness (`--profile sdk` / `ctx.tools` / `attachment-local` / `session-persistence-jsonl` / `storage-json`)** 在关闭全部付费模型路由 (`ctx.llm.prepareCall/stream` 熔断) 条件下的直接宿主执行记录：[so01_stage1_verify.json](<LOCAL_VBM01_RUNTIME>/so01_accept/so01_stage1_verify.json)。

---

## 1. DSH 动态工具披露与增量注册实测

- **初始静态 core (`C`)**：`11` 个工具 (`11,884` Schema 字节) —— 在 `CP01-C` `10` 个基础上新增 `observation_query`，`evidence_crop`、`evidence_view_pack` 等其余 31 个能力处于 `deferred` 状态，不占用初始提示上下文。
- **动态按需解锁实测 (`observer_guide({capability: 'original_access.localized_crop'})`)**：
  - 宿主通过 `ctx.agent.ctx.tools.register(...)` 即时暴露 `["evidence_crop", "evidence_view_pack"]`，会话 Schema 从 `11` 扩增至 `13` (`13,938` 字节)；随后解锁 `observation_ledger` 扩增至 `19` (`18,118` 字节)。
- **回退与静态模式**：`C_static` 与 `C_dynamic_fallback` 均正确注册 `42` 个工具 (`35,085` 字节)；`B_dynamic` 正确隐藏 `requirement_query`/`requirement_expand`，暴露 `9` 个工具 (`9,534` 字节)。

---

## 2. 宿主附件交付尺寸、PNG 完整性与引用溯源

1. **宿主附件落盘尺寸一致性**：`index.js` (`attachPng`) 与 `integration.js` (`evidence_view_pack`) 经由真实 DSH `attachments.saveImage` 校验：**交付 `attachmentId` SHA-256、PNG MIME 与图片宽高严格等于请求面板像素 (`1:1` 无压缩无缩放)**。
   - 实测 `C_so01_full_accept` 中 3 视图组合 (`scale=1`) 经宿主落盘为 **`1` 张 `22,183 B` 面板**，宿主回传 dimensions 与 `crop_pack` 输出一致 (`host_verified: true`)，像素最大绝对差 **`pixel_parity_max_diff = 0`** (`MAE = 0.0`)。
   - 显式放大 (`scale=2`) 将 `[90, 180, 200, 100]` 精确放大为 **`400×200`** 瓦片，通过宿主维度校验。
2. **越界与作用域防呆**：
   - `evidence_view_pack` 越界坐标 `[1200, 700, 200, 200]` 在调用 Python 前严格报错拒绝（含 `never silently clamped`）。
   - `proof.js` + `observation_record` 对 `evidence_view_pack` 返回的瓦片 `derived_id` 执行强制作用域检验：`claim_scope: 'visual'` 严格拒绝，`claim_scope: 'visual_region'` 通过，且 `evidence_reference` 准确返回父原图 `parent_evidence_id` 与原始 `pts`。

---

## 3. 缓存隔离、近邻对齐与上下文重载契约

1. **跨视频 / 跨会话缓存隔离**：
   - `C_vfr_and_static_accept` 同会话从 `vfr_test.mp4` 切换 `video_open` 到 `static_test.mp4` 时，两个源拥有各自独立 SHA-256 缓存命名空间与账本过滤，互不串帧。
2. **近邻与 VFR 对齐实测**：
   - 25 FPS 等距点 `pts=20`（居中于 `0` 与 `40`）：`strict` 默认报错返回 `equidistant_tie: true` 与双侧 `[0, 40]`；显式 `snap_mode='nearest_after'` 交付 `pts=40` (`requested_pts=20`)，`snap_mode='nearest_before'` 交付 `pts=0` (`requested_pts=20`)。
   - VFR 非均匀流 (`vfr_test.mp4`, `7` 帧) 上请求 `pts=250` 时正确列出左右不等距候选 (`bilateral_candidates`) 并完成 `snap_mode='nearest'` 交付。
3. **重叠复用 vs 显式重送 vs 静态同像素分离**：
   - `source_resample` `[1.0, 2.0] (6帧)` 后再查 `[1.4, 2.4] (6帧)`：复用 `4` 个重合 PTS 引用 (`[REUSED] ev-*`)，仅新附 `2` 张 PNG。
   - 传入 `allow_duplicates: true` 后完整重新交付 `6` 张 PNG；主动调用 `delivery_request([14400])` 正常标记 `active_recheck` 并交付 PNG。
   - 静止测试片 `static_test.mp4` 上 `0.0s/1.0s/2.0s` 三个不同 `pts`（像素完全相同）全部 `3/3` 正常交付，并记录 `identical_pixel_different_pts_count = 2`。
