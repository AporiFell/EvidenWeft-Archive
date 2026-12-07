# VisuReach-BM01 第六项冷启动性能专项剖析与架构可行性报告 (COLD_START_PROFILE_REPORT)

本报告严格按照 §4 要求，在无模型计费（`0 paid calls`）及隔离缓存目录下，通过 [profile_cold_start.py](../tools/profile_cold_start.py) 对 **`M02_micro_transient`**（750 帧，30.0s，1280×720）与 **`M08_long_monitor`**（2400 帧，240.0s，960×540）的 `video_open` 后端全流程（`index_full_source` + `compute_relations`）进行细粒度计时、CPU、Peak RSS 内存、磁盘 I/O 与产物分桶剖分，并原型验证**快速源绑定**与**按需范围计算**相对全量预计算的性能收益与测量等价性。

- **实测原始数据**：[cold_start_profile_report.json](<LOCAL_VBM01_RUNTIME>/cold_start_profile_report.json)
- **注（对比说明）**：DSH 会话层首轮 `video_open` 在 Round 1 中 `M08` 耗时 `327–338s`，本剖析在独立 Python 运行时（`evidenweft_runtime` `0.7.0rc1`）测得等价核心流水线耗时 `318.095s`，吻合度 `>94%`。

---

## 一、全阶段冷启动资源剖析表（`M02` vs `M08`）

| 阶段 / 细分热点 | `M02` (750 帧) Wall (s) | `M02` CPU (s) | `M08` (2400 帧) Wall (s) | `M08` CPU (s) | 占 `M08` 总 Wall 比例 | 关键发现与重复计算诊断 |
|---|---:|---:|---:|---:|---:|---|
| **0. 总计 (`index` + `relations`)** | **87.196** | **124.984** | **318.095** | **301.500** | **100.0%** | `Peak RSS`: `M02=1153.59 MB`, `M08=3063.66 MB` (`~3.0 GiB`) |
| **1a. 源文件与真实时钟探测 (`idx.probe_source`)** | 0.680 | 0.000 | 1.047 | 0.000 | 0.3% | FFprobe `-show_frames` + SHA-256 校验本身极快（~`1s`） |
| **1b. 重复探测 (`resumable_describe` + `rel.duplicate_probe/digest`)** | **1.410** (`0.709+0.701`) | 0.047 | **2.126** (`1.101+1.024`) | 0.047 | 0.7% | `full_describe` 与 `compute_relations` 对同一视频额外重复执行了 **2 次** FFprobe + SHA-256 |
| **2a. 索引光栅解码与全量分析 PNG 落盘 (`scan - nominate - describe`)** | 6.476 | ~2.83 | 19.902 | ~7.70 | 6.3% | 解码全片 320px 并按单帧写入 `750` / `2400` 个分析 PNG（`M08` 索引写盘 `129.71 MB`） |
| **2b. 重复全片光栅解码 (`rel.raster_stream_decode`)** | 0.701 | 0.047 | 1.099 | 0.156 | 0.3% | `compute_relations` 未复用 `scan` 内存帧，重起 FFmpeg 第二次解码整片并将 `2400` 帧全部留在 `grays`/`rasters` 列表 |
| **3. D1–D6 独立候选提名 (`idx.d1_d6_nominate` + `wave`)** | **19.854** | 64.047 | **65.109** | 65.078 | **20.5%** | 占索引 phase (`89.40s`) 的 **72.8%** |
| **4a. 光流/特征点对跟踪 (`rel.source_tracks_klt_sift`)** | 9.660 | 9.750 | **33.292** | 34.297 | **10.5%** | `M08` 共 `7,144` 对比较 |
| **4b. 群组描述、R1/R3/R4 关系拟合 (`describe_groups` + `reference` + `rows`)** | 17.454 | 17.328 | **60.824** | 59.266 | **19.1%** | 其中 `describe_groups` `28.78s`、`reference_model_r4` `17.18s`、`relation_rows` `14.87s` |
| **4c. R0 局部点支持 (`rel.r0_fit_point_support`)** | 1.478 | 1.625 | 5.543 | 5.469 | 1.7% | `M08` `2,384` 对 (`19,072` 条 R0) |
| **5. E 关系演化 (`witness_pair` + `build_evolution`)** | 0.000 *(0 active)* | 0.000 | 3.858 | 4.328 | 1.2% | `1,760` 对追踪、`60` 条演化链；`6,128` 次中间帧复用 |
| **6. Figure 1 空间侧车 (`paired_endpoints_spatial_total`)** | **26.055** | 26.047 | **107.458** | 107.406 | **33.8%** | **最大单点热点**：其中 `SpatialStudy.__call__` 占 `34.977s` (`9,520` 次调用、产出 `241,554` 条多边形行程掩码记录)，其余 `~72.48s` 为窗口内相位对齐配准与 YCrCb 转换 |
| **7. 索引与关系序列化写盘 (`dump_json` + `dump_gzip`)** | 1.461 | 1.438 | **10.580** | 10.344 | **3.3%** | `routes.json` 单文件重写 241,554 条 `domains_by_pts` + 双端索引 `per_pts` |

---

## 二、磁盘 I/O 与实际缓存体积分桶

| 缓存文件 / 目录 | `M02` (750 帧) 体积 | `M08` (2400 帧) 体积 | 占 `M08` 缓存比例 | 说明 |
|---|---:|---:|---:|---|
| **`routes.json`** | `45.30 MiB` (`47.50 MB`) | **`453.22 MiB`** (`475.23 MB`) | **74.6%** | 全片 `241,554` 条 Figure 1 行程编码掩码 + `per_pts` 造成 JSON 膨胀至近 `0.5 GB` |
| `catalog.json` | `16.97 MiB` | `66.54 MiB` | 11.0% | `D1–D6` 帧级目录 |
| `checkpoints/` (含单帧分析 PNG) | `17.82 MiB` (`753` 文件) | `49.80 MiB` (`2410` 文件) | 8.2% | 全帧分析缩略图落盘 |
| `measurements.json.gz` | `3.59 MiB` | `24.60 MiB` | 4.0% | `gzip` 压缩后的全对计算载荷（压缩比显著） |
| 其余 (`index/wave/receipt/manifest`) | `4.15 MiB` | `13.24 MiB` | 2.2% | 轻量化元数据与索引头 |
| **总磁盘缓存体积** | **`87.83 MiB`** (`761` 文件) | **`607.40 MiB`** (`2418` 文件) | **100.0%** | 另含 `M08` 阶段累计盘读 `855.36 MB`、盘写 `607.53 MB` |

---

## 三、三模式架构对比与测量等价性实证

在不改动原有全量计算模式的前提下，[profile_cold_start.py](../tools/profile_cold_start.py) 实测对比三种模式：

| 模式 | `M02` Wall (s) | `M08` Wall (s) | 相对基线加速 | `M08` 磁盘占用 | 与基线测量等价性 | 证据安全边界保证 |
|---|---:|---:|---:|---:|---|---|
| **模式 1：全量预计算 (保留原默认模式)** | `87.196 s` | `318.095 s` | `1.0×` | `607.40 MiB` | 冻结基线 | 全片就绪 |
| **模式 2：快速源绑定 (`fast_source_bind`)** | **`0.680 s`** | **`1.339 s`** | **`237.5×`** | **`0.40 MiB`** (`419 KB`) | **2400/2400 帧 `frame_id` / `pts` 100% 精确一致** | 保留全部 `0..2399` 原片访问权（`delivery_request` / `source_resample` 秒级直达）；显式标记 `indexed_d1_d6_ranges=[]`, `uncomputed_status="uncomputed_not_absent"`，**绝不把未算区标为不存在** |
| **模式 3：按需/分阶段范围计算 (`staged_range`)**<br>*(仅对目标窗口计算全套 `R0/R1/R3/R4` + `Figure 1`)* | `12.451 s`<br>*(帧 `300..450`)* | **`14.098 s`**<br>*(帧 `1590..1709`)* | **`22.6×`** | 仅内存/局部窗口（无需重写 `453 MB` `routes.json`） | **`140/140` (`M02`)、`109/109` (`M08`) Figure 1 `SpatialStudy` 全字段严格相等**，`57/57` (`M02`) 与 `311/311` (`M08`) **`R1/R3/R4` 关系匹配 `100%`** | 显式声明计算覆盖边界 `frame_range=[lo,hi]`，**绝不将局部计算结果冒充全局完整结果** |

### 关键工程发现（顺带发现但未改冻结核）

1. **`evidenweft_runtime/clock.py:120` 已知分块上限风险**：原 `raster_stream(..., ordinals=...)` 采用 `chunk_size = 200` 拼接 `eq(n,i)+...` 滤镜；实测 FFmpeg `9.0.2` 的 `av_expr_parse` 在约 `>100` 个 `+` 项时报错 `Cannot allocate memory`。对连续区间改用 `select=between(n,lo,hi)`（或离散帧分块 `chunk_size <= 50`）即可彻底规避且零开销。
2. **分阶段默认路线建议**：保留 `index_full_source + compute_relations` 为完整全量模式（供需要全片全局视图的离线基准调用）；新增 `open_mode="fast_bind" | "staged"` 可选路径——首开 `~1.3s` 即可解锁 `video_open` 与原片全范围访问，随后在 Agent 需要长片全局筛选时后台/分阶段跑 `D1–D6`（`~65s`）或按需仅对命中窗口跑 `Figure 1 + R0/R3/R4`（`~14s`，节省 `95%+` 等待与 `~450 MB` `routes.json` 膨胀）。
