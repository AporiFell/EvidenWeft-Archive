# SO-01 · 工程实现报告 (`SO01_IMPLEMENTATION_REPORT`)

- **目标分支**：`optimization/so01-observation-economy`（基于 `checkpoint-01-autonomous-observation` 独立分叉）
- **远端提交**：`1925c3ae783ec4454f7282151e43709d72021147` (`origin/optimization/so01-observation-economy`)
- **冻结不变基线**：
  - `checkpoint-01-autonomous-observation` (`2fe76fa319725e721e1aaba15c351603e00504ff`) 未修改
  - `EvidenWeft` (`3661b42377c85ae2eda134d25758ced35620fd3c`) 与 `PrediLoom` (`9e212088c930bce2e02d24ef74dbc337ab0a0726`) 未修改（未引入任何新通用视觉算法或模块消融）
  - 历史全部 51 场真实运行轨迹与 Checkpoint 01 安装目录 `<LOCAL_VBM01_RUNTIME>/install\visureach-cr08` 完整保留

---

## 1. 变更文件清单（共 7 个文件，`+900 / -96` 行）

| 文件 | 变更内容摘要 |
|---|---|
| `video_observer_offline060/python/evidence.py` | 新增 `crop_pack`：支持 `scale=1`（原生 `1:1` 像素无重采样直贴）与显式 `scale > 1`（Lanczos 放大）双模式多 ROI 自动分页拼接；仅在每个瓦片上方预留 `22px` 独立标题条（绝不覆盖图像内容区）；保存 PNG 后自动重载逐瓦片核验 `pixel_parity_max_diff` 与 `pixel_parity_mae`；越界严格抛出异常拒绝，不静默裁框。 |
| `video_observer_offline060/integration.js` | 注册 `evidence_view_pack`（最多 `1..24` 视图），保留原有 `evidence_crop` 不变；支持按 `evidence_id` 或当前会话已交付 `pts` 绑定原图、原生 Hash 校验、主机 `backend.attach` 尺寸/哈希双校验、`derived_view_pack` 账本落盘与逐格 `derived_id` 派发；明确声明 PNG 像素无损不等同于模型视觉理解无损。 |
| `video_observer_offline060/proof.js` | 扩展 `reference(...)` 以同时检索 `derived_image` 与 `derived_view_pack.tiles[].derived_id`，确保打包派生切片在 `evidence_reference` 与 `observation_record` (`visual_region`) 下拥有完全等价的父原图 (`ev-*`) 与 `panel_xywh` 溯源契约。 |
| `video_observer_offline060/index.js` | (1) `delivery_request`：新增 `nearestPtsMatches` 与可选 `snap_mode` (`strict`/`nearest_before`/`nearest_after`/`nearest`) 及 `reuse_existing`；等距离对称点精确输出双侧候选 (`equidistant_tie: true`, `bilateral_candidates`)；常规请求默认主动交付 (`redelivered_active_recheck`) 并识别不同时点相同像素 (`identical_pixels_different_pts`)。<br>(2) `source_resample`：新增 `allow_duplicates`；默认基于 `(video_sha256, pts)` 复用已交付 `ev-*` 引用避免窗口重叠重传，传入 `allow_duplicates=true` 时无条件重发原图 PNG，绝不假定历史附件始终存在于上下文；不同 `pts` 的静态同像素帧正常交付。<br>(3) `observation_coverage` & `readComputedScope`：分离输出 `delivered_pts`（含主动复查计数、同像素不同时点计数）、`computed_scope`（含 `computed_dimensions` / `uncomputed_dimensions`）、`roi_coverage`、`sampling_gaps` 与 `evidence_supported_summary`，严禁把稀疏采样包络表述为完整连续观察。 |
| `video_observer_offline060/ic01_tools.js` | 注册 `observation_query`（开放自由文本 `goal`/`intent`，不做枚举硬限制）；仅按请求边界通过 `prepare(b, ...)` 按需触发轻量范围维度计算（默认 `video_open` 仍零视觉计算），显式返回 `computed_scope`、`uncomputed_scope`、`candidates`、`delivered_in_window` 与 `further_investigation`（含动态解锁指引）。 |
| `video_observer_offline060/ic01_plugin.js` | 将 `observation_query` 加入 `IC01_CORE_AUTONOMOUS_TOOLS`，保证动态会话从第 1 步即拥有低负担统一入口，同时保留全量动态按需解锁（`evidence_crop` + `evidence_view_pack` 等）。 |
| `video_observer_offline060/capability_catalog.json` | 在 `original_access.localized_crop` 下登记 `["evidence_crop", "evidence_view_pack"]` 并新增 `evidence_view_pack` 与 `observation_query` 完整目录元信息。 |

---

## 2. 边界不变量核验

1. **原图主权与无上限**：`delivery_request` / `source_resample` 仍支持全片任意合法原片 `pts` 访问，`frameLimit = 0` 未改变。
2. **不自动触发全维扫描**：`video_open` 默认 `analysis_status === 'uncomputed'`；`observation_query` 在局部查询时仅激活对应最小能力维度（如 `['D2']`），完整列出 `uncomputed_dimensions`。
3. **不自动停止/不删除证据**：所有新字段与复用引用仅提供客观状态依据，绝无自动中止或清理机制。
4. **Watch-skill 原生零侵入**：竞争产品 `watch-skill==1.4.3` 算法与源码未做任何改动，纯视觉边界通过外部启动器 [watch_skill_pure_visual_mcp.py](../tools/watch_skill_pure_visual_mcp.py) 过滤 FastMCP 工具表实现。
