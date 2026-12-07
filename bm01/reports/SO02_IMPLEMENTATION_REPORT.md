# SO-02 · Spatial Demand Execution 工程实现报告 (`SO02_IMPLEMENTATION_REPORT`)

- **工程分支与提交**:
  - `EvidenWeft`: 分支 `optimization/so02-spatial-demand`，远端提交 [`dc61f595626f8285dc757536d4e5f46039d4b161`](https://github.com/AporiFell/EvidenWeft/commit/dc61f595626f8285dc757536d4e5f46039d4b161)（基于 `bm01/cr08-win-fix@3661b42377c85ae2eda134d25758ced35620fd3c` 独立分叉，未修改基线）。
  - `dsh-visureach`: 分支 `optimization/so02-spatial-demand`，远端提交 [`cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a`](https://github.com/AporiFell/dsh-visureach/commit/cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a)（基于 `optimization/so01-observation-economy@1925c3ae783ec4454f7282151e43709d72021147` 独立分叉）。
- **冻结基线保护状态**:
  - `checkpoint-01-autonomous-observation` (`tag bf8461defe0d948a2e01eb77e353d2fb0a941f1e` -> `2fe76fa319725e721e1aaba15c351603e00504ff`) 完全未改。
  - `checkpoint-02-observation-economy-candidate` (`tag eda3c9bd2b66c25777a24ee91e1b9bb4a97b2493` -> `1925c3ae783ec4454f7282151e43709d72021147`) 完全未改。
  - `EvidenWeft@3661b42`、`PrediLoom@9e21208`、`P1 (dsh-video-storyboard@0.8.3)`、`P2 (watch-skill==1.4.3)` 以及冻结安装环境 `<LOCAL_VBM01_RUNTIME>/install\visureach-cr08`、`<LOCAL_VBM01_RUNTIME>/install\visureach-so01`、`<LOCAL_VBM01_RUNTIME>/cr08-venv` 完全保持原样。
- **独立隔离打包与安装环境**:
  - Wheel: `<LOCAL_VBM01_RUNTIME>/pack\so02\evidenweft_runtime-0.7.0rc2-py3-none-any.whl`（`93,767` B，SHA-256 `57e32383a313fd021f2214ef5e4e7509bbd9aea9cecb67f88366b2fdfa69654a`），安装至 `<LOCAL_VBM01_RUNTIME>/so02-venv`。
  - Tarball: `<LOCAL_VBM01_RUNTIME>/pack\so02\local-dsh-video-observer-0.7.0-rc.2.tgz`（`487,117` B，`207` 文件，SHA-256 `025694ba969647083ec71f971e79ec510773e7cb9c1255d23a126cb97ce07fa`），安装至 `<LOCAL_VBM01_RUNTIME>/install\visureach-so02`。
  - 本阶段 **0 次付费模型调用**、**0 次新增通用视觉算法**、**未强制减少看图或自动停止**、**未开展模块消融**。

---

## 1. 变更文件清单

### 1.1 `EvidenWeft`（`7` 个文件，`+1,419 / -119` 行）

| 文件 | 核心实现摘要 |
|---|---|
| `pyproject.toml` | 版本号升至 `0.7.0rc2` 以便独立环境锁与缓存隔离。 |
| [clock.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/clock.py#L87-L234) | 新增 `dual_raster_stream` 与 `_select_expressions`：在同一条 FFmpeg 命令中单次解码压缩视频流并通过 `split=2` 分别输出严格 `scale+format=rgb24` 与 `scale+format=bgr24`，彻底消除 `libswscale` 路径差异并避免源帧二次解码。 |
| [demand.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/demand.py#L1-L185) | 新增 `write_bytes_atomic`、`validate_roi_native`、`roi_to_analysis`；改造 `read_rasters` 支持内存 `shared_pool`、批 `.pak + .idx.json` 原子块读写（附历史 `.raw` 与跨目录回退）以及可选双格式单解码。 |
| [indexing.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/indexing.py#L290-L680) | 新增 `_extract_roi_components` 与 `_nominate_guarded_roi`：实现 `D1/D2/D3` 的 ROI 透传、共享全局 `pair_metrics`/`register` 位姿缓存（`storage/registration/`）、全帧面积分母、真实帧边界 `border_px` 检查、连通分量闭合自动全帧扩窗（`closure_expansions`）以及 `D3` `28 px` 边缘护城河；明确区分 `roi_local` 与 `global_filtered`（不同缓存命名空间 `roi-{digest}-{window}-{d}.json`）；保持 `D4/D5/D6` 全局上下文不变；保留 `rgb24 -> COLOR_RGB2BGR` 像素精确度。 |
| [relations.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/relations.py#L1-L820) | 1) 将 `active = len(move) > 0 and count_nonzero(move >= 1.65) >= 3` 前置到 `describe_groups(..., "spatial")`（`R1`）与 `describe_groups(..., "coherent")`（`R3/R4`）之前，在数学可证不影响 `arms`/`reference`/`E`/`routes` 的静止帧对上消去空跑聚簇；<br>2) 新增 `_WindowRelationStore`、`_encode_tracks`/`_decode_tracks`：以 IEEE-754 无损 base64 + `zlib` 窗口批段（每 `128` 对原子 `fsync` 刷盘并在窗尾压实为 `win-{w}.bundle.zlib`）替代 `8,104` 个逐对小文件，支持中断续算、残余 `.pending` 清理、损坏段丢弃重算，并完整缓存 `R0`、`R1`、`R3`、`R4`、`coherent`、`spatial_groups`；<br>3) 接入 `shared_rasters`/`shared_grays` 共享解码池与可选 `guarded_roi`（仅在不包含 `R4/E` 且显式指定时启用，不默认替代 `global`）。 |
| [resampling.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/resampling.py#L278-L285) | `demand_inventory` 的 `read_rasters` 接入 `storage/rasters` 与旧目录回退，复用已有 `bgr24` 批缓存。 |
| [test_so02_spatial_demand.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/tests/test_so02_spatial_demand.py#L1-L260) | 新增 SO-02 确定性单元测试，验证 RGB/BGR 双输出零误差与零重解、ROI 越界拒绝、连通分量跨界闭合扩窗、全局排名竞争与 `roi_local` 分离、重叠 ROI 零重解、R1/R4/E 全路由一致、`R4/E` 强制保留全局、`guarded_roi` 可选分离、以及计算中断+损坏段恢复。 |

### 1.2 `dsh-visureach`（`6` 个文件，`+123 / -10` 行）

| 文件 | 核心实现摘要 |
|---|---|
| `video_observer_offline060/package.json` | 版本号升至 `0.7.0-rc.2`。 |
| [demand.js](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/demand.js#L27-L85) | `resolveDemand` 仅在 `rankingScope === 'roi_local'` 或显式 `relationSpatialMode === 'guarded_roi'` 时将 `roi`/`ranking_scope` 纳入请求 `spec` 与摘要键 `digest`，保留 `global_filtered` 对全局缓存的共享复用及 Arm B `capabilityOnly` 隔离。 |
| [index.js](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/index.js#L232-L286) | 增强 `readComputedScope`：分离汇报 `full_frame_computed_dimensions` 与 `roi_scoped_computations`，防止 Agent 将局部 ROI 计算误当成全帧已计算。 |
| [ic01_tools.js](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/ic01_tools.js#L491-L685) | 1) 为 `observation_query` 新增可选 `ranking_scope` (`roi_local` / `global_filtered`) 与 `relation_spatial_mode` (`global` / `guarded_roi`)，并支持 `'E'` 显式关系枚举；<br>2) 优化 `relations` 参数描述以避免无谓诱导关系计算，同时若显式传入禁用关系则显式报错，绝不静默省略任何已启用的关系维度（包括 `R1`）；<br>3) `computed_scope` / `uncomputed_scope` 清晰分离 `output_roi_native_xywh`、`actual_computed_region_native_xywh`、`actual_computed_region_analysis_xywh`、`support_neighborhood_px`、`global_shared_context`、`ranking_scope`、`parity_with_global_filtered`、`relation_spatial_scope` 及 `outside_roi_note`；<br>4) 显式请求关系时直接附带 `relation_candidates` 摘要（零附图）。 |
| [ic01_bridge.py](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/python/ic01_bridge.py#L389-L428) | `_demand_compute` 创建单请求共享的 `shared_rasters`、`shared_grays`、`motion_cache`；当同时请求 `dimensions`/`wave` 与 `relations` 时自动启用 `dual_formats=True` 单次解码。 |
| [capability_catalog.json](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/capability_catalog.json#L1531-L1546) | 更新 `observation_query` 说明以反映受保护 ROI 按需计算与 `ranking_scope` 契约。 |

---

## 2. 关键技术发现：`RGB24` vs `BGR24` 像素差异处理

在实现共享解码池的过程中，实测发现 FFmpeg `libswscale` 在缩放链路（`640×360` 及 `1280×720` → `320×180`）上，`scale=320:180,format=rgb24` 与 `scale=320:180,format=bgr24` 存在最大 **`4` 个灰度级**的内部舍入差异：
- 若强制把 `compute_relations` 改成消费 `rgb24` 转 BGR，会导致 `T02` 上 `R0` 命中数从 `5` 变为 `10`、`spatial` 记录从 `321` 变为 `325`；
- 若强制把 `index_demand_source` 改成 `bgr24`，会导致 `D1/D2/D3` 的 `local_strength` 相对 `index_full_source`（`rgb24`）出现微小浮点漂移。

**SO-02 工程解法**（见 [clock.py `dual_raster_stream`](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/clock.py#L148-L210)）：当同一次请求同时需要索引与关系计算时，通过单个 FFmpeg 进程执行一次源视频压缩解码，再在过滤图中 `[0:v:0]split=2[s1][s2]` 各自独立做精确 `scale+format=rgb24` 与 `scale+format=bgr24`。实测 `1280×720` `600` 帧单次解码仅耗时 `0.698 s`，且 **`rgb24` 与 `bgr24` 各自与原独立基线字节完全一致（`rgb_exact = True, bgr_exact = True`）**。
