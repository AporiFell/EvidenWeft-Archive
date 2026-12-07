# SO-02 · 缓存合并、异常中断与损坏恢复报告 (`SO02_CACHE_RECOVERY_REPORT`)

本报告记录 SO-02 在批持久化存储格式、跨查询缓存隔离、计算中断续算及盘上缓存损坏恢复的确定性验收结果（证据见 [so02_extra_verification.json](../evaluations/so02_extra_verification.json) 与 [test_so02_spatial_demand.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/tests/test_so02_spatial_demand.py)）。

---

## 1. 存储结构与原子提交设计

1. **关系缓存合并（[_WindowRelationStore](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/relations.py#L46-L130)）**：
   - 将 CP02 中每帧对写入 `4` 个独立 `.json.gz`（每对 `4` 次 `NamedTemporaryFile + os.fsync`，`T02` 合计 `8,104` 次刷盘、`9,331` 个缓存文件），重构为按 30 秒原片窗口组织的批分段日志 `windows/win-{w}-seg-{seq}-{uuid}.zlib`（每 `_BUNDLE_FLUSH_BATCH = 128` 个新算帧对经 `write_bytes_atomic` + `os.fsync` + `replace` 原子发布一次）。
   - 窗口计算结束且段数 `> 0` 时，原子压实为单一 `windows/win-{w}.bundle.zlib`，仅在 `bundle` 原子替换成功**之后**再删除已归并的旧 `seg` 文件。
   - 同时保留对历史逐对 `.json.gz`（`tracks/groups/R3/R4`）的只读兼容回退，并补充 `R0`、`R1`、`spatial_groups` 持久化缓存。
2. **栅格缓存合并（[demand.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/demand.py#L85-L185)）**：
   - 取消 `600` 个逐帧零散 `.raw` 文件写入，改为 `storage/rasters/{rgb24,bgr24}/batch-{tag}.pak` 先落二进制数据并 `fsync`，随后原子提交 `batch-{tag}.idx.json`；任何未提交 `.pak` 在无 `.idx.json` 时自动不可见。
   - **文件数量实测变化**：
     - `T02`: `9,324` → **`26` 个**（减少 **`358.6×`**，仅关系+索引+双格式 2 对 pak/idx）；`T02` 纯 `D2` ROI 仅 **`20` 个**文件、`104.28 MB`；
     - `T05`: `9,444` → **`25` 个**（减少 **`377.8×`**）。

---

## 2. 缓存隔离与跨查询复用验证

| 隔离维度 | 隔离键机制 | 实测验证结果 |
|---|---|---|
| **CP01 / CP02 vs SO-02** | `ic01_bridge.py` `_runtime_identity` 计算整个运行时包与插件 Python 文件 SHA-256 生成 `runtime_key` | SO-02 自动落入独立 `<sha>-source-<runtimeKey>` 目录，绝不读写或污染 CP01/CP02 缓存 |
| **不同 ROI / `ranking_scope`** | `demand.js` 在 `roi_local` 时将 `(roi, ranking_scope)` 编入请求目录 `digest`；`indexing.py` 使用 `nominations/roi-{roi_digest}-{window}-{d}.json` | `ROI_A` 与 `ROI_B` 各自隔离 `catalog.json` 与 `nominations`，同时安全复用共享 `rasters/` 与 `registration/`（`0` 重复解码，`749/749` 次配准命中） |
| **`global_filtered` vs `roi_local`** | 全帧与 `global_filtered` 读写标准 `nominations/{window}-{d}.json`；`roi_local` 读写 `roi-{digest}` | 全帧不被 `roi_local` 污染；`readComputedScope` 分离汇报 `full_frame_computed_dimensions` 与 `roi_scoped_computations` |
| **`guarded_roi` vs `global` 关系** | `relations.py` 将可选 `guarded_roi` 隔离至 `root_cache/guarded-{roi_digest}-pad{pad}` | 改变局部特征配额的 `guarded_roi` 永不覆盖标准全局 `R0/R1/R3` 缓存 |

---

## 3. 中断续算与损坏恢复实测结果

### 3.1 真实语料 `T02`（`corpus/media/bm01_static_board.mp4`, `2,026` 对）双故障注入实测

在 [run_so02_extra_checks.py](../tools/run_so02_extra_checks.py#L96-L137) 中对完整 `T02` (`R0+R1+R3+R4`) 执行连续双故障测试：
1. **故障 A（计算中途崩溃 + 残余临时文件）**：通过注入点在第 `500` 对 `source_tracks` 抛出异常中断进程，并在 `windows/` 残留未提交临时文件 `.win-0.bundle.zlib.pending.crash`。
   - **实测结果**：中断前已按批刷盘 **`3` 个已提交分段**（共 `384` 对），所有旧临时 `.pending*` 在恢复启动时被自动清理（`stale_pending_cleaned: true`）。
2. **故障 B（盘上已提交分段截断损坏）**：在恢复重启前，人工将中间分段 `win-0-seg-0001-7d7341f0.zlib` 截断为原始字节的 `1/2` 模拟磁盘静默/半写损坏。
   - **恢复重跑结果**：
     - `_WindowRelationStore` 精确隔离并丢弃 `1` 个损坏分段（`corrupt_cache_segments_discarded = 1`），保留其余完好分段复用 **`tracks_reused = 256`、`R0_reused = 76`**；
     - 仅重算缺失与受损坏分段影响的 **`1,770` 对 `tracks` + `520` 对 `R0`**，并在窗口结束后原子压实为单一 `win-0.bundle.zlib`；
     - 最终恢复出的 `routes.json` (`per_pts`) 与全新无中断 `CP02` 基线 **100% 字节一致**（`recovered_routes_exact_eq_CP02: true`）。

### 3.2 合成多关系片（含 `R1/R3/R4` 活跃组）中断与主包损坏恢复

在 [test_so02_spatial_demand.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/tests/test_so02_spatial_demand.py#L222-L260) 中额外验证了含非空 `R1/R3/R4` 组关系的 `bundle` 截断恢复：`win-0.bundle.zlib` 截断至 `1/3` 字节后自动触发 `corrupt_cache_segments_discarded == 1`，全量重算并完整还原所有 `R0/R1/R3/R4` 路由（与未损坏全量基线严格相等）。
