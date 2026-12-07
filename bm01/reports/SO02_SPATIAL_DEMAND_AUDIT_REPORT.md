# SO-02 空间需求驱动执行：空间依赖审计、离线确定性实测与最小工程方案

- **研究前置状态**: Checkpoint 01（`checkpoint-01-autonomous-observation`）与 Checkpoint 02 候选（`checkpoint-02-observation-economy-candidate` @ `1925c3ae783ec4454f7282151e43709d72021147`）均保持完全冻结未改；本次研究**0 次付费模型调用**、未启动新 Agent 实验、未新增通用视觉算法或进行模块消融。
- **首要诊断案例**: SO-01 回归中 `T02_corner_indicator__C` 的真实 `observation_query` 请求（`start=0, end=24, roi=[630,60,290,150], intent="change_screen", relations=["R0","R1","R3","R4"], page_size=24`），单次工具执行耗时 **`129.494 s`**。
- **离线实测证据产物**: [so02_offline_spatial_benchmark.json](../evaluations/so02_offline_spatial_benchmark.json)

---

## 1. 首要诊断案例：`T02` `129.494 s` 耗时成因与源码定位

在 [ic01_tools.js](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/ic01_tools.js#L531-L594) 与 [ic01_bridge.py](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/python/ic01_bridge.py#L389-L417) 中：
1. **ROI 参数未透传至计算层**：`observation_query` 仅在全帧计算完成后对 `catalogFrames` 做事后边界框重叠过滤；`prepare()` / `resolveDemand()`（[demand.js](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/demand.js#L39-L74)）与 `EvidenWeft`（[indexing.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/indexing.py#L293-L401)、[relations.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/relations.py#L589-L885)）只接收时间边界 `bounds_pts`，在 `1280×720`（分析尺度 `320×180`）全帧运行。虽然 `T02` ROI `[630,60,290,150]` 仅占全帧面积 **`4.82%`**，仍触发了全帧全量计算。
2. **关系通道按 `"scale"` 计划触发 `2,026` 对重计算（且含 I/O 与空跑热点）**：离线精确重放 `T02` 请求（`600` 帧 `D2 + R0,R3,R4`，插桩剖析壁钟 `242.7832 s` / 实机未插桩 `129.494 s`）：
   - `index_demand_source(D2)` 仅耗时 **`9.4132 s`**（其中 `600` 帧 `rgb24` 解码 `6.2581 s`）；
   - `compute_relations(R0,R3,R4)` 耗时 **`232.2338 s`**（实机约 `120 s`），内部分解为：
     - **逐对原子持久化 I/O（`8,104` 次 `NamedTemporaryFile + os.fsync` gzip 写入）**：**`98.9278 s`**（生成 `9,305` 个缓存文件 / `205.12 MiB`）；
     - **静态帧无条件聚簇**：`relations.py` 第 720 行在检查 `if active` 前无条件执行 `describe_groups(..., "coherent")`（`2,026` 次），耗去 **`37.3545 s`**，实际 `active_pairs = 0`（最终 **`R3 = 0`, `R4 = 0`**，仅有 **`5` 条 `R0` 命中**）；
     - **`source_tracks`（`2,026` 对全帧 `GFTT(300)+PyrLK+SIFT(420)`）**：**`19.9949 s`**；
     - **重复视频解码**：`compute_relations` 以 `bgr24` 重解全部 `600` 帧（**`4.3232 s`**），与 `index_demand_source` 的 `rgb24` 各自缓存；
     - **`fit_point_support` (`R0`, `596` 对 `near`)**：仅 **`2.0195 s`**；
     - **热缓存二次重用仍耗时 `72.6684 s`**：即使 `tracks/groups/R3/R4` 全部命中缓存（`2,026` 次 reused），仍须逐对读取解压 `8,104` 个 `.json.gz` 小文件并重跑无缓存的 `596` 次 `R0`。

---

## 2. 现有计算能力的空间依赖逐项审计

下表基于对 [nominate.py](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/vendor/P2_24/if16_research/nominate.py#L14-L208)、[indexing.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/indexing.py#L293-L401)、[relations.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/relations.py#L39-L885)、[spatial.py](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/spatial.py#L18-L282) 与 [local_observation.py](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/python/local_observation.py#L13-L110) 的逐行审查，区分**输出 ROI**、**局部计算范围**、**必要邻域/护城河支持 (Guard Band)** 与**不可省略全局上下文**：

| 能力 / 通道 | 输出 ROI | 局部计算范围 | 必要邻域支持 (分析尺度 `320×H` px) | 不可省略的全局上下文与非等价原因 |
|---|---|---|---|---|
| `D6` (时间锚点) | 无空间过滤 | 元数据时钟 | `0` px | 仅依赖真实源时钟 `clock.json`，零解码，已无空间冗余 |
| `D4` (视点平移) & `register` | 全帧标量 `(dx, dy)` | **必须全帧** | 全帧 Hanning 窗 | 局部强变化 ROI 或无纹理 ROI 无法估计相机整体平移；`D4` 本身定义为全帧相位平移 |
| `D2` (邻帧配对差异) | `roi_analysis` 重叠区 | `ROI + Guard` 差分与连通域 | `max_registration_px (12) + border_px (3)` + 连通分量闭合扩展 | 1) **必须先用全局 `register` 对齐**；2) `max_region_fraction=0.025` 分母必须用全帧面积 `aw×ah`（否则小窗裁剪暴发假阳性）；3) 原全局 `top-3`（`maximum_regions_per_frame=3`）在 `T06` 运镜干扰下会掩盖 ROI 内真实候选，改为 ROI 局部排序则检出更全（需标明 `ranking_scope="roi_local"`，非原全局排名逐条同集） |
| `D1` (邻域中值残差) | `roi_analysis` | `ROI + Guard` 残差 | 同 `D2`（跨 `±neighbor_offset=4` 帧全局配准） | 全局配准不可省略；同样存在全局 `top-3` 截断与连通域跨边界依赖 |
| `D3` (稳定边附近变化) | `roi_analysis` | `ROI + 边搜邻域` | `D1/D2 Guard` 叠加 **`context_edge_distance_px = 28 px`** Canny 边搜与 `3 px` 外扩排除 | 若在无 `28 px` 护城河的紧贴裁剪框内跑，会丢失 ROI 外紧邻的静态参考边（如面板边框），导致 `D3` 漏检 |
| `D5` (不可配准/缺口) | 帧级 / `candidates[0]` | **不可单纯局部裁剪** | 同 `D1 + 全帧` | `wide_change_unregistered` 依赖全帧 `raw_mad>=0.065` 与全局配准失败；`sampled_detection_gap` 依赖相邻帧全局第 1 名候选 `candidates[0]` |
| `spatial` (`SpatialStudy`) | `roi_analysis` | `ROI + 28px` 边搜与 `7×7` 膨胀 | `max_registration_px + 28px` | 全局 `register` 与全重叠区亮度中值偏置 `np.median(signed[overlap])` 为全局上下文；若仅取局部中值会在目标占满 ROI 时自抵消真实变化 |
| `R0` (近邻静态参照点对距) | `before` 任一点落入 `ROI` | `ROI + Guard` 特征与静态背景筛选 | **`52 px` 参照搜索半径 + `15 px` LK 窗 (`~67-82 px`)** | `GFTT(240)` 为全帧配额上限，`translation = np.median(...)` 需 `>=50%` 且 `>=6` 个静态点；紧贴纯运动 ROI 裁剪会直接因静态支持不足而弃权或误把运动点当成中值基准 |
| `R3` / `R1` (一致结构组关系) | 组位置落入 `ROI` | `ROI + Guard` 网格对齐 (`xy // 24`) | **`112 px` 组对距离 + `52 px` 静止邻域 + `24 px` 网格 + `15 px` LK (`~152 px`)** | 1) 必须保持全局 `(0,0) mod 24` 网格对齐；2) `GFTT(300)`/`SIFT(420)` 与全帧 `top-18` 对上限属于全帧配额竞争；3) 对 `T02` 等小 ROI（`73×38`），加 `152 px` 护城河后区域已扩至 `315×180`（全帧 `98%`），因此小帧 ROI 无法靠简单空间裁剪省掉 `R3` 的跨邻域配对 |
| `R4` (全局参照稳健结构组) | 组位置 + 全局模型 | **强依赖全帧上下文，不可局部裁剪等价** | 全帧 `45×45` 网格覆盖 | `reference_model` 硬性要求 **`area_fraction >= 0.20`（全帧面积 `>=20%`）且有效 `45×45` 瓦片 `>= 8`、`inlier >= 0.60`**。任何小 ROI（如 `T02` 的 `4.82%`）单独裁剪必定退化为 `unresolved_mixed_or_weak_reference` 或被迫降级为 `local_affine`，**绝对不可伪造“局部裁剪与全局 R4 等价”** |
| `E` (离散演化链) | 链端点/路径跨多帧 | 跟踪支持点局部邻域 | 继承 `R3/R4` + `track_bank (winSize=13)` 帧间移动范围 | 依赖上游 `R3`/`R4` 证人臂与跨相邻 30s 窗口先成先得序，不可跨窗割裂重排 |
| `visual_compare` / `compare_object_views` | 用户指定 `native_xywh` | 全局/排除背景配准 + 局部残差 | `~frame` 排除背景 SIFT 仿射拟合 | `compare_object_views`（`local_observation.py`）显式分离 **ROI 内 SIFT (`local`)** 与 **ROI 外排除背景 SIFT (`excluded_context`)**，天然依赖 ROI 外部背景像素作为参照平面 |

---

## 3. 离线确定性验证实测数据（零付费）

使用锁版本环境 `<LOCAL_VBM01_RUNTIME>/cr08-venv\Scripts\python.exe` 对 `T02`, `T07a`, `T06 (运镜)`, `T05 (多目标演化)` 进行离线重放、内存与缓存实测（详见 [so02_offline_spatial_benchmark.json](../evaluations/so02_offline_spatial_benchmark.json)）：

### 3.1 `T02` 全链路性能与资源实测（`corpus/media/bm01_static_board.mp4`, `600` 帧, `D2 + R0,R3,R4`, `ROI=[630,60,290,150]`）

| 方案 | 墙钟耗时 (`s`) | CPU 总耗时 (`s`) | Python Peak / RSS Peak (`MB`) | 缓存文件数 / 字节 | `D2` ROI 命中 PTS | `R0` / `R3` / `R4` ROI 命中 | 语义等价性判定 |
|---|---:|---:|---:|---:|---|---|---|
| **实机 SO-01 原基线** (`T02_corner_indicator__C`) | `129.494` | `72.844` (整场总) | — / `868.02` | `~212.7 MiB` (整场总) | `[7960,8000,11960,12000]` | `R0=5, R3=0, R4=0` | 基准基线 |
| **离线插桩冷基线** (`t02_cold_baseline`) | `242.7832` | `178.8281` | `548.27` / — | `9,305` / `205.12 MiB` | `[7960,8000,11960,12000]` | `R0=5, R3=0, R4=0` | 精确复现（含插桩开销） |
| **离线热缓存重用** (`t02_warm_reuse`) | `73.3601` | `72.8125` | `483.93` / — | 重用 `2,026×4` `.json.gz` | `[7960,8000,11960,12000]` | `R0=5, R3=0, R4=0` | 暴露热缓存读碎文件 + `R0` 未缓存瓶颈 |
| **SO-02 最小保留等价原型** (`t02_so02_prototype`) | **`13.5901`** (管线 `13.0316`) | `75.1562` | **`208.37` / `284.08`** | 单一合并缓存（零 `8,104` 次 `fsync`） | **`[7960,8000,11960,12000]`** | **`R0=5, R3=0, R4=0`** | **100% 保留 `R0/R3/R4` 与完整 `D2` 测量，快 `9.5×`（较实机）/ `17.9×`（较冷重放）** |

> 注：SO-02 原型拆解为：共享一次解码 **`0.6865 s`** + 全局轻量 `register` + 护城河 `ROI D2` **`1.0518 s`** + 早门控+无碎文件 `fsync` 完整 `R0/R3/R4` **`11.2932 s`**。

### 3.2 `D2` 空间裁剪对照：`Full-Frame (A)` vs `Naive Crop (B)` vs `Global Register + Guarded ROI (C)`

| 案例与 ROI（分析占比） | `(A)` 全帧过滤耗时 / 命中帧数 | `(B)` 紧贴裁剪耗时 / 命中帧数 / 偏差 | `(C)` 全局配准 + 护城河 ROI 耗时 / 命中 | 一致性与原因诊断 |
|---|---|---|---|---|
| `T02_corner_led` (`4.82%`) | `1.3561 s` / `4` 帧 (`7960,8000,11960,12000`) | `0.2295 s` / **`600` 帧 (`596` 假阳性!)** | **`0.6583 s` / `4` 帧（坐标/分值完全一致）** | `(B)` 因面积分母与 `border_px` 缩至小窗导致全片爆错；`(C)` `2.06×` 加速且逐帧完全一致 |
| `T07a_test_lamp_neg` (`4.31%`) | `1.1545 s` / `0` 帧 | `0.1001 s` / `0` 帧 | **`0.5770 s` / `0` 帧** | 全片槽罐剧烈变化但 ROI 内无变化，`(C)` `2.00×` 加速且零误报 |
| `T06_pan_m2` 运镜 (`15.62%`) | `1.8985 s` / `111` 帧 | `0.4050 s` / **`35` 帧（漏/偏 `120` 帧!）** | **`1.1928 s` / `243` 帧（含全帧 `111/111` + 额外 `132` 真实 ROI 帧）** | `(B)` 无法可靠配准运镜并大量漏检；`(C)` 保留了全局平移对齐，且因不受 ROI 外全局 `top-3` 排名挤占，多检出 `132` 帧被全帧版截断的合法 ROI 内变化（**非同集等价，而是解除域外截断后的更高 ROI 召回**） |

### 3.3 `R0 / R3 / R4` 空间非等价性实测（`40` 个 `near` 帧对）

| 测试场景 | `Full-Frame` (ROI内/有效) | `Guard-Banded (+152px)` (ROI内/有效) | `Naive Crop` (仅ROI盒内) | 实测结论 |
|---|---|---|---|---|
| `T02_static_board` (`[7600,12400]`, ROI `4.8%`) | `R0=5`, `R3=0`, `R4=40/40 heldout` | `R0=5`, `R3=0`, `R4=40/40` (`guard_box=[5,0,315,180]` ≈ 全帧) | `R0=5`, `R3=0`, **`R4=0/40 (全部失败)`** | 小 ROI 护城河覆盖全帧 `98%`；紧贴裁剪下 `R4` `40/40` 全数失效 |
| `T05_multi_relation_Z1` (`[4000,16000]`, Z1区 `41.5%`) | `R0=43`, `R3=14`, `R4=40/40 heldout` | `R0=43`, `R3=14`, **`R4=37/40 (3 对降级失败!)`** | **`R0=0` (全漏!), `R3=0` (全漏!), `R4=0/40`** | 紧贴裁剪在多对象交互区丢失全部 `43` 条 `R0` 与 `14` 条 `R3`；即使 `152px` 护城河下，`R4` 仍有 `3/40` 对因丢失远景背景角点导致 `heldout_reference` 失效——实证 **`R4` 不可局部裁切替代** |

---

## 4. SO-02 最小工程方案（研究提案，暂不修改代码与开跑实验）

在不改动 Checkpoint 01/02 冻结实现、不静默省略任何显式请求关系维度、不强制减少看图的前提下，建议下一工程阶段实施 **四项低侵入精准改动**（预期将 `T02` 类请求由 `129.49 s` 压降至 **`~1–13 s`** 区间，且热复用由 `72.7 s` 降至 `<1 s`）：

1. **消除 `relations.py` 无效计算与碎文件 I/O（零语义变化，立即生效 `~10×`）**：
   - 将 [relations.py#L710-L724](https://github.com/AporiFell/EvidenWeft/blob/checkpoint-03-spatial-demand-candidate/evidenweft_runtime/relations.py#L710-L724) 的 `if not active` 前置到 `describe_groups(..., "coherent")` 之前，静态帧对直接跳过凸包与矩阵聚簇（消去 `37.35 s` 零产出开销）。
   - 将 `root_cache` 中每帧对 `4` 个独立 `write_json(..., os.fsync)` 小 `.json.gz`（`8,104` 次系统调用，`98.93 s` 写 / `72.67 s` 读）合并为**按 `30s` 支持窗或请求级单次原子归档文件**（可附带 `R0` 缓存），保留完全相同的共享证据根 `root` 与跨查询复用语义。
   - **共享像素解码池**：在 `demand_compute` 同一次请求中让 `index_demand_source` 与 `compute_relations` 复用同一 `bgr24/rgb24` 内存或磁盘栅格（`bgr = rgb[..., ::-1]`），消除重复 `600` 帧 FFmpeg 解码（省去 `4.32 s` 与一半栅格缓存）。
2. **两阶段“全局轻量共享上下文 + 护城河局部计算”支持 `D1 / D2 / D3` ROI 透传**：
   - 保持全局轻量 `register()`（全帧 `phaseCorrelate` 仅 `~0.5 s / 600 帧`）和 `D4` 全帧测量不变，并缓存每对的 `(dx, dy, sharpness)` 共享位姿根；
   - 在显式传入 `roi` 时，仅在 `ROI + guard_band`（`D1/D2` 取 `max_registration_px + border_px + 连通闭包`，`D3` 额外叠加 `context_edge_distance_px=28`）上运行差分与连通域，保持 `max_region_fraction` 分母为全帧面积 `aw×ah`；
   - 明确在 `computed_scope` 记录 `roi_native_xywh`、`guard_native_xywh` 与 `ranking_scope="roi_local"`（说明避免了域外干扰导致的 `top-3` 截断，而非冒充全局截断同构），在缓存键 `requests/<digest>` 中纳入空间域避免误将全帧标为已算，且随时允许无 ROI 全帧查询兜底。
3. **诚实保护 `R4 / R3 / R0` 空间与全局依赖语义**：
   - 当 Agent 显式请求 `R4` 时，**严禁裁剪 `R4` 所需的全局参照上下文**——继续利用共享解码 + 门控后的完整 `source_tracks` + `reference_model`（如实测仅需 `~11 s`），仅对最终返回的 `routes` 标注/过滤 `roi` 交集，绝不降级成未验证的 `local_affine` 后冒充 `R4`。
   - 若仅请求 `R0`/`R3`（不含 `R4`/`E`）且 `ROI + 152 px` 护城河面积明显小于全帧（例如 `<60%`），可在显式标注 `computation_scope="guarded_roi"` 与保留全帧特征配额差异声明的前提下按护城河运行。
4. **`observation_query` 需求映射护栏**：
   - 清理 [ic01_tools.js](https://github.com/AporiFell/dsh-visureach/blob/checkpoint-03-spatial-demand-candidate/video_observer_offline060/ic01_tools.js#L540-L556) 对 `relations` 的默认与提示口径，使单纯区域状态变更查询（如 `T02` `change_screen` 仅关注色块/文字切换）不诱导不必要的 `R0/R3/R4` 请求（仅跑 `D2` 护城河约 **`1.7 s`**）；同时一旦显式指定 `relations`，仍严格按第 1–3 项诚实完整执行。
