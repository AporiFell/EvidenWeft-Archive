# SO-02 · 空间语义与测量一致性验证报告 (`SO02_SPATIAL_PARITY_REPORT`)

本报告汇总结算自 `EvidenWeft` 单元测试套件（`9/9` 通过，[test_so02_spatial_demand.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/tests/test_so02_spatial_demand.py)）、端到端双版本全集对比（[so02_cp02_head_to_head_benchmark.json](../evaluations/so02_cp02_head_to_head_benchmark.json)）以及补充全臂验证（[so02_extra_verification.json](../evaluations/so02_extra_verification.json)）。所有测试均 **0 次付费模型调用**。

---

## 1. 原型 `R1` 执行状态核实与 SO-02 修正

1. **历史原型差异原因确认**：
   - 在实机 CP02 `T02_corner_indicator__C` 请求中，`observation_query` 传入了 `relations=["R0","R1","R3","R4"]`。由于 `relations.py` 原先未对 `R1` 计入 `stage_counts`，也未缓存 `describe_groups(..., "spatial")`（`plain`），[complete.json](<LOCAL_VBM01_RUNTIME>/runs_so01/T02_corner_indicator__C/cache/observer-index-v5/35bfdcd557c7e1ab34f88e0b5734ec89fb6bba3784b7748267cb7919b2ad2dd1-source-b8ec21ad5a111b7b152197dcc5c34a836d137a61962e458575cdf900fcba8cae/requests/c4abef06da807cb4c7149974257bfac0c287032050271a9a76aa73540f7e7b5b/complete.json) 的 `capabilities` 包含 `"R1"`，而审计阶段的离线原型仅传入了 `("R0","R3","R4")` 且尚未把 `R1` 纳入门控与批缓存。
2. **SO-02 产品级修复与验证**：
   - SO-02 在 `ic01_tools.js`、`demand.js`、`relations.py` 中完整支持并严格执行 `R1`：
     - 静止对（`not active`）在数学可证不影响 `arms["R1"]`、`arms["R3"]`、`arms["R4"]`、`reference` 与 `E` 的前提下同步跳过 `describe_groups(..., "spatial")` 与 `"coherent"`；
     - 活跃对（`active`）严格执行并缓存 `spatial_groups` 与 `R1`，计入 `stage_counts`（`spatial_groups_computed/reused`、`R1_computed/reused`）；
     - 即使 `active=True` 但未发现成对运动，也绝不跳过 `R4` `reference_model` 或下游 `E` 检查；即使 `active=False`，仍照常执行 `R0` 像素点对支撑检验。

---

## 2. 完整历史请求重放与全量荷载一致性（`CP02` vs `SO-02`）

在真实语料上对比 `CP02`（`visureach-so01` + `cr08-venv`）与 `SO-02`（`visureach-so02` + `so02-venv`），核验 `catalog.json`、`routes.json`（`per_pts`、`domains_by_pts`、`evolution`）及 `measurements.json.gz`（全部 `comparisons` 的 `arms[R0/R1/R3/R4]`、`R0`、`reference` 与 `evolution`）：

| 测试案例与窗口 | 覆盖通道 | `CP02` 结果摘要 | `SO-02 (global_filtered)` 校验 | `SO-02 (roi_local)` 校验 |
|---|---|---|---|---|
| **`T02`** (`M01`, `0..24s`, `600` 帧, `ROI=[630,60,290,150]`) | `D2 + R0,R1,R3,R4` | `D2=4` (`[7960,8000,11960,12000]`), `R0=5`, `R1=0,R3=0,R4=0` | `D2=4`, **`catalog_frames_eq=True`**, **`routes_per_pts_eq=True`**, **`measurements_all_arms_R0_R1_R3_R4_ref_eq=True`** | `D2=4`（同集，因全帧无强干扰），`parity_with_global_filtered=False`, `outside_roi="uncomputed"`, `support_neighborhood_px=32` |
| **`T05`** (`M04`, `4..18s`, `ROI=[160,160,560,340]`) | `D2 + R0,R1,R3,R4,E` | `D2=62`, `R0=411`, **`R1=1691`**, **`R3=1654`**, **`R4=1651`**, `E=317`（共 `5,407` 条唯一路由） | `D2=62`, **`R0=411, R1=1691, R3=1654, R4=1651, E=317`**; **`routes_per_pts_exact_eq=True`**, **`routes_evolution_exact_eq=True`**, **`measurements_exact_eq=True`** | 保持全帧 `R4/E` 与全局参考上下文，不静默裁切 |
| **`T05` 跨 30s 窗口** (`M04`, `26..32s`) | `D2 + R0,R1,R3,R4,E` | `1,783` 对全量计算与聚簇，`0` 唯一路由 | `inactive_pairs_skipped=1,003`, `coherent/R3/R4=780`, **`routes_per_pts_eq=True`**, **`measurements_all_arms_R0_R1_R3_R4_ref_eq=True`** | 同右，`2` 窗口均原子压实一致 |
| **`T06` 运镜** (`M05`, `0..30s`, `ROI=[920,420,200,180]`) | `D2` | `46` 帧命中 | `46` 帧命中，**`candidate_pts` 逐帧严格相同** (`parity_with_global_filtered=True`) | **`99` 帧命中**（解除域外全局 `top-1` 截断掩盖，明确标 `parity_with_global_filtered=False`） |
| **`T07a`** (`M06`, `0..20s`, `ROI=[860,220,180,190]`) | `D2` | `118` 帧命中 | `118` 帧命中，**`candidate_pts` 逐帧严格相同** (`parity_with_global_filtered=True`) | **`219` 帧命中**（`parity_with_global_filtered=False`） |

---

## 3. 边界条件、连通分量跨界与专项约束测试（`9/9` `unittest` + `verify_ic01`）

1. **RGB/BGR 共享栅格像素级一致**（`test_rgb_bgr_parity_and_shared_pool_zero_redecode`）：
   - 对同一视频执行 `dual_formats=True` 单次解码并随后按另一格式读取，`c1 == len(clock)`、`c2 == 0`（零重复 FFmpeg 解码），且 **`max_diff_rgb == 0`、`max_diff_bgr == 0`**。
2. **ROI 严格校验不裁剪**（`test_roi_validation_boundary_closure_competition_and_overlap`）：
   - 越界 ROI（如 `640×360` 下传 `[600, 300, 100, 100]` 或 `1280×720` 下传 `[1200, 700, 200, 200]`）均严格抛出 `ValueError`（含 `coordinates are never clamped`），绝不静默截框。
3. **连通分量跨界闭合**（`test_roi_validation_boundary_closure_competition_and_overlap`）：
   - 合成测试片在帧 `8, 9` 构造从 `ROI [40..160]` 内跨出 `32 px` 分析护城河延伸至 `x=340` 的高对比长条，并保持下方相邻 `D3` 静态参照边：
   - `_extract_roi_components` 自动检测到内边缘触碰并触发 `closure_expansions > 0`（对单帧扩窗闭合并算回全帧坐标），输出 **`applicable_region`、`evidence_root_ids` 与 `priority_within_dimension`（精确到小数第 6 位）与 `index_full_source` 完全一致**，同时 `D3` 在护城河内准确检出相邻边上下文。
4. **全局排名竞争与 `global_filtered` vs `roi_local` 分离**：
   - 在帧 `5, 6` 构造 ROI 外 3 处强高亮大区域竞争干扰、ROI 内 1 处较弱目标变化：
     - `global_filtered` 精确复现全帧 `index_full_source` 的截断过滤结果（`parity_with_global_filtered=True`）；
     - `roi_local` 检出被域外竞争掩盖的真实 `pts=500, 600` 候选，同时强制标记 `parity_with_global_filtered=False`，不冒充原全局严格同集等价。
5. **重叠空间查询**（`test_roi_validation_boundary_closure_competition_and_overlap` + DSH `oqOverlap`）：
   - 同窗口先查 `ROI_A` 后查重叠 `ROI_B`：隔离各自 `catalog.json` 快照不互相污染，且 **`raster_emitted_by_decoder == 0`**、`registration_cache_hits > 0`（`M02` 实测 `749/749` 次复用）。
6. **`R4 / E` 强制全局依赖与可选 `R0/R3 guarded_roi` 显式区分**（`test_relations_r1_r4_e_and_optional_guarded_roi_and_crash_recovery`）：
   - 只要包含 `R4` 或 `E`，即使显式传入 `relation_spatial_mode="guarded_roi"` 也强制保持全局参照与时序证人路径（`relation_spatial_scope="full_frame_forced_for_R4_E"`）；
   - 仅含 `R0` 且显式指定 `relation_spatial_mode="guarded_roi"` 时启用独立命名空间 `guarded-{digest}`，明确返回 `relation_spatial_scope="guarded_roi_optional"` 与 `default_replaced=False`；
   - 原有 `test_demand_runtime.py`、`test_ic01_attribute_inventory.py`、`test_unified_runtime.py` 回归全数 `ok`（总计 `9/9` 通过）。
