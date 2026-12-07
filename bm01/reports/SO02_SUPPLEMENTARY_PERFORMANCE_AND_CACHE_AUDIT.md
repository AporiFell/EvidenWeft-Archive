# SO-02 · 补充性能分解与 `CP02` 缓存合理性复核报告 (`SO02_SUPPLEMENTARY_PERFORMANCE_AND_CACHE_AUDIT`)

> **性质说明**：本报告为《SO-02 工程验收与产品性能复核》第 1 项补充口径实测与审计记录，**0 次付费模型调用**，未修改任何已冻结的 `Checkpoint 01`、`Checkpoint 02 (SO-01)` 或 `SO-02` 候选实现。所有测量均来自确定性脚本 [run_so02_sem_decomp.py](../tools/run_so02_sem_decomp.py) 与原生收据 [so02_semantic_decomposition_and_cache_audit.json](../evaluations/so02_semantic_decomposition_and_cache_audit.json)。

---

## 1. `T02` 同语义 (`global_filtered`) 对照与三因子收益分解

以 `T02_corner_indicator__C` 在 `SO-01` 中的真实瓶颈请求（`M01`, `0..24s`, `600` 帧, `D2 + R0,R1,R3,R4`, `roi=[630,60,290,150]`）及无关系的 `D2` 单维对照为基础，对完全相同的输入分别运行 `CP02`、`SO-02 (global_filtered)` 与 `SO-02 (roi_local)`（每次独立冷缓存，Win32 Job Object 含 Node + Python + FFmpeg 整进程树）：

| 运行配置 | 语义域 (`ranking_scope`) | `global_filtered` 严格一致 | 工具墙钟 (`step_wall_s`) | CPU 总耗时 (`job_total_cpu_s`) | 峰值 Job 内存 (`MB`) | 缓存文件数 / 字节 (`B`) | 说明 |
|---|---|---|---:|---:|---:|---:|---|
| **`CP02_full_reqs`** (`D2+R0,R1,R3,R4`) | 无 (`global`) | 基线 | `133.5340` | `68.4062` | `1,314.50` | `9,324` / `221,248,325` | 逐对 `.json.gz` 碎文件、`if active` 前置缺失、重复解码 |
| **`SO02_global_filtered_full_reqs`** | **`global_filtered`** | **`true`** (`[7960,8000,11960,12000]`) | **`19.7051`** | **`23.4531`** | **`959.039`** | **`25`** / `210,053,139` | 同计算全集下消除碎文件 I/O、消除静止对空跑、`split` 共享解码 |
| **`SO02_roi_local_full_reqs`** | `roi_local` | — *(局部排序作用域)* | **`19.3523`** | **`22.1406`** | **`956.516`** | **`26`** / — | ROI 局部 `D2` (`32px` 护城河) + 完整全局 `R0/R1/R3/R4` |
| **`CP02_d2_only`** (`D2`) | 无 (`global`) | 基线 (`[7960,8000,11960,12000]`) | `9.6841` | `5.3125` | `816.621` | `617` / — | 仅全帧 `D2`（无关系计算、无 `bgr24` 解码） |
| **`SO02_global_filtered_d2_only`** | **`global_filtered`** | **`true`** (`[7960,8000,11960,12000]`) | **`3.5305`** | **`5.5156`** | **`820.434`** | **`19`** / `104,000,320` | 同语义全帧 `D2`：墙钟因 I/O 与栅格批写显著下降 |
| **`SO02_roi_local_d2_only`** | `roi_local` | `false` (`[7960,8000,11960,12000]`) | **`2.8395`** | **`4.7031`** | **`820.621`** | **`20`** / `104,278,505` | 护城河 ROI `D2`（原生 `548×340` 域）+ 全局配准共享 (`599` 对) |

### 三类收益来源明确拆分

从上述 6 组正交矩阵可直接拆分 `CP02_full_reqs (133.5340 s)` → `SO02_roi_local_d2_only (2.8395 s)` 的三层独立贡献（不将不同来源混为一谈）：

1. **因子 A — 严格同语义工程加速（不改变计算全集与排序语义：`CP02` vs `SO-02 global_filtered`）**：
   - 在 **保留完整 `D2 + R0/R1/R3/R4` 与 `global_filtered` 完全相同结果（`parity_with_global_filtered = true`，候选 `[7960, 8000, 11960, 12000]`，`comparison_root_count = 2,026`）** 下：
     - 工具墙钟从 `133.5340 s` 降至 **`19.7051 s`**（节省 **`113.8289 s`**, **`6.78×`** 加速，`-85.2%`）；
     - CPU 总耗时从 `68.4062 s` 降至 **`23.4531 s`**（`-65.7%`）；
     - 峰值 Job 内存从 `1,314.50 MB` 降至 **`959.039 MB`**（`-355.46 MB`）；
     - 缓存文件数从 `9,324` 降至 **`25`**（**`-99.7%`**）。
   - 在 **纯 `D2`（无关系）** 同语义对照下：工具墙钟从 `9.6841 s` 降至 **`3.5305 s`**（**`2.74×`** 加速，文件数 `617 → 19`），CPU 持平（`5.3125 s` vs `5.5156 s`），说明此层收益主要来自消除碎文件写入、合并 `bundle` 缓存与优化编解码流程。
2. **因子 B — 局部排序作用域切换（`global_filtered` → `roi_local`）**：
   - 当请求包含关系臂（`full_reqs`）时，关系 `R0/R1/R3/R4` 按规则保留 `full_frame_global` 全帧语义（`tracks_computed = 2,026`），此时 `global_filtered (19.7051 s)` → `roi_local (19.3523 s)` 差值仅 **`0.3528 s`**，证明在重关系负载下，**主要时间花费在全局关系/配准层，而非 `D2` 栅格裁剪**。
   - 当请求仅为纯 `D2` 维（`d2_only`）且带有明确 `ROI` 时，`global_filtered (3.5305 s)` → `roi_local (2.8395 s)` 进一步缩短 **`0.6910 s`**（`-19.6%`）、CPU 从 `5.5156 s` 降至 **`4.7031 s`**（`-14.7%`），计算栅格从全帧收缩至原生 `[500, 0, 548, 340]`（`support_neighborhood_px = 32`）。但**语义上 `roi_local` 明确标记 `parity_with_global_filtered = false`**（在含外部强干扰的片源如 `T06`/`T07a` 中可召回 ROI 内部被全帧竞争压制的候选，不等价于全局过滤子集）。
3. **因子 C — 减少冗余关系请求负载（`D2 + R0,R1,R3,R4` → 按需仅查 `D2`）**：
   - 若 Agent 针对“角落指示灯变化”仅按需请求变更维度 `D2` 而不附带 `R0/R1/R3/R4` 光流与分组关系计算，在同为 `SO-02 global_filtered` 语义下墙钟可从 `19.7051 s` 再降至 **`3.5305 s`**（减少 **`16.1746 s`**, **`5.58×`**；若用 `roi_local` 则再降至 **`2.8395 s`**）。
   - 该部分收益**取决于真实 Agent 是否选择仅查所需维度，而非工具层静默删减显式请求的关系**；按设计原则，若 Agent 显式传入 `relations=["R0","R1","R3","R4"]`，SO-02 仍严格执行完整全局关系计算，绝不静默省略。

---

## 2. `CP02` 无 ROI 查询命中全局缓存的合理性复核

在连续三步序列 `step1_roi1 (ROI=[630,60,290,150]) → step2_no_roi_global (ROI=null) → step3_roi2_diff (ROI=[100,400,200,150])` 中，`CP02` 与 `SO-02` 两套语义策略的实测结果如下（[so02_cp02_cache_audit](../evaluations/so02_semantic_decomposition_and_cache_audit.json#L530-L658)）：

| 序列步骤 | `CP02` (`folder=1`) | `SO-02 global_filtered` (`folder=1`) | `SO02 roi_local → global → roi2` (`folder=3`) |
|---|---|---|---|
| **1. `step1_roi1`** `[630,60,290,150]` | `9.4164 s` (`hit=false`, `cands=4`, `filtered=0`) | `3.5307 s` (`hit=false`, `cands=4`, `filtered=0`) | `2.9460 s` (`hit=false`, `roi_local`, `cands=4`) |
| **2. `step2_no_roi_global`** `ROI=null` | `0.0033 s` (`hit=true`, `cands=4`, `filtered=0`) | `0.0033 s` (`hit=true`, `cands=4`, `filtered=0`) | `2.8873 s` (`hit=false`, `global_filtered`, `cands=4`) |
| **3. `step3_roi2_diff`** `[100,400,200,150]` | `0.0036 s` (`hit=true`, `cands=0`, `filtered=4`) | `0.0032 s` (`hit=true`, `cands=0`, `filtered=4`) | `1.3403 s` (`hit=false`, `roi_local`, `cands=0`) |

### 审计结论

1. **`CP02` 命中全帧缓存是“欠约束缓存键下的偶发语义自洽”，不可直接延续到局部计算模式**：
   - `CP02` 在 `step1_roi1` 虽然收到 `roi=[630,60,290,150]`，但实际上在底层执行了**无裁剪全帧计算**，并且没有将 `roi` 与 `ranking_scope` 纳入请求级缓存目录摘要键（`request_folder_count = 1`）。
   - 因此 `step2_no_roi_global` 和 `step3_roi2_diff` 均命中同一份未按 ROI 裁剪的全局中间库，并在读取阶段通过全帧候选过滤器返回 `cands=4 (filtered=0)` 与 `cands=0 (filtered=4)`。在**“所有 ROI 请求实际都算了全帧”**这一前提下，该缓存命中恰好不产生结果错误，但其缓存键实际上**欠描述了空间作用域**。
   - 若将 `CP02` 的“不写 ROI 进缓存键”原样套用到空间按需剪枝（`roi_local`），则会立即导致严重缺陷：后继全帧查询（`step2`）或跨区域查询（`step3`）会错误命中 `step1` 的局部产物，造成静默漏检（缓存投毒）。
2. **`SO-02` 的作用域隔离缓存设计合理且兼顾复用效率**：
   - **`global_filtered` 通道保留了合理的全帧共享命中**：在 `SO02_global_filtered` 下，因计算域明确为全帧并仅在输出过滤 `ROI`，系统合法共用全帧请求摘要（`request_folder_count = 1`），`step2 = 0.0033 s`、`step3 = 0.0032 s`，与 `CP02` 的正确复用场景持平，且冷启动从 `9.4164 s` 加速至 `3.5307 s`。
   - **`roi_local` 通道严格独立建键，严防跨区串扰，同时复用底层共享根**：当切换至 `roi_local` 或从 `roi_local` 转回全局（`step1 → step2 → step3`），请求缓存目录按 `(ranking_scope, roi_native_xywh)` 精确隔离为 `3` 个独立请求槽（`request_folder_count = 3`），零串扰；与此同时，底层已生成的全局配准根与已解码栅格仍跨请求共享（`step3_roi2_diff` 零解码仅耗时 `1.3403 s`）。
