# ISI-01/02 验收证据一致性审计（checkpoint-04）

- 审计时间：2026-12-08 22:15–22:50 (+08:00)
- 审计方式：只读核对；除本文件外未修改任何输入。临时产物（`<local>/isi0102/tmp/audit`）已删除。
- 输入：
  - 归档包 `<worktree>/EvidenWeft-Archive/bm01/research/isi-integration`（HEAD `e2cba2c`，目录为未跟踪文件）
  - `<local>/isi0102/host-final/summary.json`、`host-final2/summary.json`、`host-write-failure/summary.json` 及各自 `runs/`
  - `<local>/ir2/summary.json`、`<local>/ir3/summary.json` 及各自 `runs/`
  - `<local>/isi0102/results/`（日志与最终 JSON）、`<local>/isi0102/checkpoint04/precheck.log`
- 严重度口径：**高** = 影响结论可信度或需在批准前处理；**中** = 需更正来源标注/重发，但不改变方向性结论；**低** = 引用或文档瑕疵。

## 结论摘要

| # | 审计问题 | 结论 | 严重度 |
|---|---|---|---|
| 1 | 归档宿主验收 JSON 是否对应 8 案 host-final 与第 9 案写入故障 | **成立（modulo `wall_seconds`）**；但两个归档文件分别来自 `host-final`（20:41）与 `host-write-failure`（20:59）两次 pack-final 运行，不是从 `host-final2` 切出；非计时内容与 host-final2 对应案完全一致 | 无（附注） |
| 2 | 性能报告数字来自 ir2 还是 ir3 | **全部来自 ir2**（48/48 个数值精确匹配；ir3 仅 12/48，且仅为缓存列）。ir2 = `pack-final`（sha256 `dafe59…`），最终包是 `pack-final2`（sha256 `e44ec…`，commit `6466eeb`） | **中**（F-1） |
| 2b | `windows_sdk_replay.json` 的血统 | 与 `windows_sdk_replay_pre_fallback_fix.json` **字节完全相同**（`0b62ab73…`），即报告引用的"最终重放记录"与 README 明确声明"不是最终版本性能记录"的那次探索性运行是同一内容 | **高**（F-2） |
| 2c | ir3（最终包）是否保持相同语义结果 | **是**：272 steps / 632 attachment_ids / 606 原图收据 / 52 result_ref / 31 窗特征事件逐项相同；仅 102/192 个计时与资源字段不同 | 无 |
| 3 | 报告声称的 136 调用/臂、316 附件、303 原图收据 | **与 ir2、ir3 两臂完全一致，无差异** | 无 |
| 4 | 11,912 个 T08 候选、26 个持久化引用/臂 | **可直接由文件证实**（非仅声明）；11,912 与规范化摘要两 run 一致；26/26 引用哈希验证通过（24 个唯一文件） | 无 |

---

## 1. 宿主验收归档与 host-final / host-final2 的对应性

### 1.1 方法

1. 逐字段结构 diff（递归比较 dict/list/标量，报告路径、类型、两侧值）。
2. 规范化哈希：仅移除每个 case 的 `result.wall_seconds`（不动 `journal_lines` 与任何检查字段），用 `json.dumps(sort_keys=True, ensure_ascii=False, separators=(",",":"))` 序列化后取 SHA-256。这一步排除唯一允许的计时差异。
3. 文件级 SHA-256 与 mtime 对齐（判断物理来源，而非仅内容等价）。
4. 交叉核对：每个 case 的 `summary.json` 中 `cases.<case>.result` 与 `runs/<case>/probe_result.json` 的非计时内容是否一致。

### 1.2 8 案归档：`results/windows_host_acceptance.json`

- 文件 SHA-256：`b496cfbc53c99fc7ca86f74db9c8c0507f55af60d6195504190027d5eb97ea18`，20,623 B。
- 与 `<local>/isi0102/host-final/summary.json`：**字节完全相同**（同 SHA-256、同字节数，mtime 同为 20:41:29）。
- 与 `host-final2/summary.json` 去掉第 9 案 `C_isi_write_failure` 后：
  - 非 `wall_seconds` 差异：**0 处**。
  - `wall_seconds` 差异：**8 处**（8 个 case 各一处），规范化哈希三者相同 = `bd37643306b7ab3942f4861593f7223c5d33a263bb7c0e196c8e29bbae88f0ab`。

| case | 归档值 | host-final | host-final2 | 归档−final2 |
|---|---:|---:|---:|---:|
| C_so02_full_accept | 47.415 | 47.415 | 47.478 | −0.063 |
| C_vfr_and_static_accept | 32.970 | 32.970 | 32.967 | +0.003 |
| B_dynamic | 37.473 | 37.473 | 37.350 | +0.123 |
| C_static | 37.418 | 37.418 | 37.629 | −0.211 |
| C_dynamic_fallback | 37.197 | 37.197 | 37.871 | −0.674 |
| P2_pure_visual_isolation | 31.462 | 31.462 | 31.590 | −0.128 |
| C_isi_contract | 38.554 | 38.554 | 38.471 | +0.083 |
| C_isi_fallback | 36.366 | 36.366 | 36.510 | −0.144 |

### 1.3 第 9 案归档：`results/windows_feature_write_failure.json`

- 文件 SHA-256：`a224ae28361e9e5dc6a4ebac3bf47106098a6658eeb1fef5727e19283af47da7`，1,537 B。
- 与 `<local>/isi0102/host-write-failure/summary.json`：**字节完全相同**（同 SHA-256、同字节数，mtime 同为 20:59:12）。这是 20:59 单独跑的第 9 案（profile 入口 `install-final`）。
- 与 `host-final2` 的 `cases.C_isi_write_failure`：仅 `wall_seconds`（34.051 vs 33.420）与顶层元数据键（归档多 `paid_model_calls`/`mode`）不同；case 内所有检查字段（`write_failure_observed`、`incomplete_request_not_published`、`retry_computed`、初始/最终工具面、`journal_lines=11`、`paid_model_requests=0`、`provider_start_intercepted=1`、`finish=passed`）**逐项相同**。case 级规范化哈希均为 `b6d5be41ac6000e36fb03077ff00b0bc98ac0e2143b486c8d394d3cc2d8f3127`。

### 1.4 交叉核对与限定

- `host-final` 8/8、`host-final2` 9/9 的 `summary.result` 与其 `runs/<case>/probe_result.json` 除 `wall_seconds`/`journal_lines` 外完全一致（两组各自 True，0 处差异）。
- 两个 run 的 `results/host_final.log`（8 行 passed）与 `host_final2.log`（9 行 passed）与 summary 一致；9 案全部 `paid_model_requests=0`、`provider_start_intercepted=1`。
- 限定（重要）：归档 8 案文件物理上等于 **host-final**（`install-final` → `pack-final`，sha256 `dafe59ea…`），第 9 案文件物理上等于 **host-write-failure**（同样 `install-final`/`pack-final`）。`host-final2` 是 21:12 用 `install-final2` → `pack-final2`（sha256 `e44ecd…`）重跑的 9 案。因此"归档↔host-final2 完全一致"只在**非计时内容**意义上成立；`wall_seconds` 是重测值，不能互相对齐。这一点与用户所述"modulo wall_seconds"一致，独立确认成立。
- 结论：`windows_host_acceptance.json` 对应 8 案 host-final 运行、`windows_feature_write_failure.json` 对应第 9 案；内容（非计时）与最终包 host-final2 的对应案相同。宿主报告宣称的 **9/9** 只有 `host-final2` 能支撑（`host-final` 仅 8 案）。

---

## 2. 性能报告数字来自哪一次重放

### 2.1 方法

- 对 `ISI_PRODUCT_PERFORMANCE_REPORT.md` 表格 6 条轨迹 × 2 臂 × 4 指标（工具墙钟、Job CPU、Job 峰值内存、缓存 MiB）= **48 个单元格**，用 half-up 保留 2 位小数分别与 `ir2/summary.json`、`ir3/summary.json` 的同一字段（`summary.total_tool_wall_s`、`host_metrics.job_total_cpu_s`、`host_metrics.peak_job_memory_mb`、`cache_stats.bytes/2^20`）精确比较。
- 对报告正文的单点与聚合数值（T12 D1/D3、T08 `change_triggers`、AMR、首张原图、六轨迹合计与百分比）同样比较。

### 2.2 结果：48/48 匹配 ir2，仅 12/48 匹配 ir3

- **ir2：48/48 全部匹配**（0 处不符）。
- **ir3：12/48 匹配**，且这 12 个全部是"缓存 MiB"列（缓存字节几乎不随时间变化：7 处仅差 +1…+6 B，四舍五入到 0.01 MiB 后同值）。
- 聚合值：
  - 报告：六条工具调用合计 **348.97 → 227.30 s（−34.9%）**；T12 **−49.9%**；T08 **−36.7%**。
  - ir2：348.966 → 227.3029（−34.87%）；T12 59.9085→30.0242（−49.88%）；T08 249.9731→158.1201（−36.72%）——即报告值。
  - ir3：361.7036 → 235.7659（−34.82%）；T12 63.4571→31.3341（−50.62%）；T08 256.5660→161.0182（−37.20%）。
- 正文单点同样指向 ir2：

| 报告数值 | ir2 | ir3 | 判定 |
|---|---|---|---|
| T12 D1 `14.23 → 0.85` | 14.2315 → 0.8513 | 15.2132 → 1.0091 | ir2 |
| T12 D3 `15.12 → 0.85` | 15.1221 → 0.8536 | 15.4957 → 0.9626 | ir2 |
| T08 `change_triggers` `135.00 → 44.46` | 135.0017 → 44.4593 | 138.4710 → 44.7915 | ir2 |
| T08 无效 AMR `4.50 → 0.0014` | 4.4962 → 0.0014 | 4.9824 → 0.0013 | ir2 |
| T08 有效 AMR `1.70 → 4.74` | 1.6969 → 4.7446 | 1.9022 → 4.5389 | ir2 |
| 首张原图 `78.59 → 78.74` | 78.5946 → 78.7440 | 78.8456 → 78.8357 | ir2 |

### 2.3 包血统（为什么这是发现）

- `ir2/runs/*/profile.yml` 的候选臂入口 = `install-final` → `install-final/package.json` 引用 `../pack-final/local-dsh-video-observer-0.7.0-rc.3.tgz`，SHA-256 `dafe59ea4071c28c7db1331a3305d28e515fa8ab2adf6aea043e806892b4a5a3`。
- `ir3/runs/*/profile.yml` 的候选臂入口 = `install-final2` → `pack-final2/…tgz`，SHA-256 `e44ecdcdcd8b1dcf57a4f68c44ae2dcfaf94d3579eb26ba5ae32b6478c4c3d66`（= 版本锁 `ISI_RELEASE_CANDIDATE_LOCK.json` 的候选包）。
- 两个 tarball 各 207 个成员，**仅 `package/index.js` 一个文件不同**，差异为一行：`pack-final2` 删除了 `'<local>/p1-transition/.venv/Scripts/python.exe'` 这一硬编码 Python 回退候选（对应提交 `c1bb9fb`；`6466eeb` 与其树对象同为 `4360846c…`）。`install-final/index.js` 与 `pack-final` 逐字节相同，`install-final2/index.js` 与 `pack-final2` 逐字节相同，`pack-final2` 的 `index.js` 与 clean worktree（HEAD `6466eeb`）源码相同。
- `host-final2`、`host-write-failure` 之外的最终验收（9 案）与 checkpoint-04 预检均使用 `install-final2`（e44ec）。

> **发现 F-1（严重度：中）**：`ISI_PRODUCT_PERFORMANCE_REPORT.md` 的全部性能数字来自 **ir2**，而 ir2 的操作对象是 `pack-final`（`dafe59…`），**不是最终候选包 `pack-final2`（`e44ec…`，commit `6466eeb`）**。方向性结论（T12、T08 大幅下降，T02/T07a/T11 为小幅噪声，合计约 −35%）在最终包的 ir3 上仍成立（−34.8%；T12 −50.6%；T08 −37.2%），但**发布的具体数值与"最终候选"标注不符**，应按 ir3 重发或明确标注"性能对照基于 pack-final，最终包以 checkpoint-04 重放复核（语义一致、计时略异）"。

> **发现 F-2（严重度：高，来源/标注）**：`results/windows_sdk_replay.json` 与 `results/windows_sdk_replay_pre_fallback_fix.json` **字节完全相同**（SHA-256 均为 `0b62ab730de157bce2819ab69f31c6268b9a4ae645f4f94296223a35fbac2d55`，444,950 B）。`results/README.md` 明确称后者"**不是最终版本的性能记录**"，而性能报告所引用的正是前者——即被当作"最终重放记录"的文件，实际就是移除历史私人 Python 回退之前那次探索性运行的内容。验证：用归档自带 `tools/publish_replay_metrics.py --input <local>/ir2/summary.json` 重跑，输出与 `windows_sdk_replay.json` 逐字节相同（`0b62ab73…`）；对 `ir3` 重跑，输出 `87b08290d31060f60ea87254d31b5bba47b977e1261f493bbdb20c329ffea6d3`，与 `results/windows_sdk_replay_checkpoint04.json` 逐字节相同。也就是说，真正对应最终包的重放记录是 `windows_sdk_replay_checkpoint04.json`（checkpoint-04 目录 README 已正确说明两者"语义结果一致、计时略有差异"），但性能报告与 `results/README.md` 未把这一关系写清楚，且"主"文件与"非最终"文件同哈希，容易被读成两次独立运行。

### 2.4 ir3 是否保持相同语义结果（是）

对 ir2 与 ir3 作逐项比较（两侧都是相同 6 任务 × CP03/候选两臂）：

- 结构计数完全相同：272 steps、632 attachment_ids、606 `original_frame_receipts`、52 个带 `result_ref` 的步骤、31 个 `window_feature_events`。
- 每个 step 的语义三元组 `(idx, name, isError, original_isError, images_delivered, attachment_ids 列表, evidence_pts 列表)` 逐项相同（12/12 组 True）。
- 每条 `original_frame_receipts` 的 `(pts, source_frame, png_sha256, attachment_sha256)` 四元组逐项相同（12/12 组 True）。
- T08 `change_triggers` 的 `persisted_candidates.count = 11912`，`normalized_sha256 = 8b01f2f19c9c63c0dcee8378ee15c96d93a32adc7af61eaa364ff0ff64ef31f9`，两 run、两臂均相同；T08 候选臂窗特征事件均为 8×foreground-miss、8×motion-miss、8×foreground-hit；`analysis_png_count = 2400/2400`。
- 两臂 `evidence_references` 的 PTS 序列两 run 相同（13/18/64/65/66/77）。
- 差异仅出现在计时/资源字段：108 个计时与资源值中 **102 处不同**（`total_tool_wall_s` 12、`job_*_cpu_s` 12、`peak_*_memory_mb` 12、`dsh_total_wall_s` 12、`first_original_frame_wall_s` 12 等），以及 7 处 `cache_stats.bytes` 相差 ±1…+6 B（属编码/容器字节级抖动，不是语义差异）。单任务单臂最大墙钟漂移 +17.6%（T07a CP03 10.47→12.31 s），T02 候选 +17.2%，其余 ≤ +6%。这些漂移与"单次配对测量、未清空 OS 文件缓存"的报告免责声明一致，但仍说明**不能把 ir2 的具体秒数当成最终包的可复现值**。

---

## 3. 六条轨迹重放的计数聚合

### 3.1 方法

按 `cases.<task>.<arm>.result` 聚合：`summary.tool_calls`（调用数）、全部 step 的 `attachment_ids` 数量（传输附件）、`original_frame_receipts` 条数（原图收据）、带 `result_ref` 的 step 数（持久化引用）。ir2、ir3 各两臂分别统计。

### 3.2 结果（ir2 与 ir3 两臂完全相同）

| 轨迹 | 调用 | 传输附件 | 原图收据 | 持久化引用 |
|---|---:|---:|---:|---:|
| T02_corner_indicator | 9 | 13 | 13 | 0 |
| T12_m01_open_observation | 23 | 22 | 18 | 7 |
| T07a_endpoints_active | 25 | 71 | 64 | 0 |
| T09_real_bottle_flip | 16 | 65 | 65 | 0 |
| T11_m09_competing_trajectory | 16 | 66 | 66 | 0 |
| T08_long_localization | 47 | 79 | 77 | 19 |
| **合计（每臂）** | **136** | **316** | **303** | **26** |

- 报告与语义回归声称的 **136 次调用/臂、316 个传输附件、303 条原图收据**：与 ir2、ir3 **两臂完全一致，无任何差异**。
- 口径说明：316 = `total_tool_images` = 实际传输的 `attachment_ids` 总数；303 = `original_frame_receipts`（原图交付收据）。差额 13 全部是 T12（22−18=4）、T07a（71−64=7）、T08（79−77=2）中的分析/派生图，不是原图，报告未混用两者。
- 26 个持久化引用 = T12 7 + T08 19，其中**唯一 `result_ref` 文件 24 个**（T08 第 33/36 号步骤共用同一 ref，第 5/6 号 T12 semantic_search 共用同一 ref，共 2 处复用）。我独立重算：ir2、ir3 两臂各 26 个 ref 全部能在对应 `runs/<task>__<arm>/cache/vo-*.json` 中找到，且 `"vo-"+sha256(文件字节) == ref` 全部成立（26/26 verified，0 missing，0 bad），`persisted_result_status` 均为 `digest_verified`。
- 一个口径备注（不构成矛盾）：T08 的**历史收据**中有 7 处 `original_isError`（第 9、17、24、25、26 号无效参数，以及第 41、42 号 `video_text_search`），重放后第 41/42 号在当前工具上返回成功（`isError=false`，`original_isError=true` 保留）。报告"每臂 5 次无效参数错误、其余 131 次无工具错误"是按重放的 `isError` 计，与数据一致；但引用"原历史轨迹中的 5 次"时，严格说历史收据记录了 7 处错误（其中 2 处在重放中已不再报错），建议措辞区分 `original_isError` 与 `isError`。

---

## 4. 语义回归声明（11,912 候选 / 26 持久化引用）

- **11,912 个 T08 候选：可直接由文件证实，不是仅声明。**
  - ir2、ir3 的 `T08_long_localization` 两臂第 7 号 `change_triggers` 步骤均带 `persisted_candidates = {count: 11912, normalized_sha256: 8b01f2f1…, first_pts: …}`，状态 `digest_verified`。
  - 我直接读取对应 `vo-*.json` 持久化结果（ir2 `vo-2613…`、ir3 `vo-b0eb…`，各 35,702,441 B），`data.candidates` 长度均为 **11,912**；按 `tools/windows_host_runner.py::record_candidate_digests` 的 canonical 规则（剔除 `path`/`source_path`/`runtime_key`/`data_version`/`session_scope`/`computation`/`stage_counts`/`computation_cache_hit`/`demand_cache_hit`）重算 SHA-256，均得到 `8b01f2f19c9c63c0dcee8378ee15c96d93a32adc7af61eaa364ff0ff64ef31f9`，与报告一致。两 run 一致，两臂一致。
  - 报告同时声称"两臂均物化 2,400 张分析 PNG"：`analysis_png_count=2400`，且在缓存目录中实际统计 `*analysis*.png` 也是 2400/臂，成立。
- **26 个持久化结果引用/臂：可直接证实。** 见 §3.2：26 条引用、24 个唯一文件，逐文件内容哈希与 ref 名完全一致。
- **限制（必须保留）**：这些验证只覆盖重放产物本身（步骤状态、附件/原图哈希、候选 JSON 与摘要），不能独立证明"真实 Agent 语义等价"或跨会话证据 ID 映射；归档不含原始视频、模型文本和原始 SDK 事件，因此"历史轨迹"这一侧只有本地 `trace_steps.json` 与收据，无法在本机之外复核。另外，归档目录在 `EvidenWeft-Archive` 工作树中为未跟踪文件（`git status` 显示 `?? bm01/research/isi-integration/`），虽有 `ISI_PUBLIC_MANIFEST.json` 自查（我核对了 7 个关键文件的 bytes/sha256，全部匹配），但**未纳入 git 提交/封印**，归档的时间与完整性只能靠文件系统 mtime 与 MANIFEST 弱证明。

---

## 5. 其他发现（附带，严重度：低）

1. **precheck 证据链文件名不闭合**：本地 `checkpoint04/precheck.log`（903 B，SHA-256 `673a6792…`）与 `results/agent_preflight_final2.log` **字节完全相同**（mtime 分别为 22:13 与 21:07），说明它是 21:07 对 `install-final2` 的预检输出副本，而不是 22:13 新跑；`checkpoint04/precheck-runs/` 为空。版本锁 `precheck.evidence` 写的是 `results/agent_preflight_checkpoint04.log`，本地不存在；归档中的对应文件是 `results/agent_preflight_checkpoint04.json`（888 B，路径已脱敏为 `<local-path>`，含 207/25/11 包文件数、M01/M08 源哈希、三任务、`paid_model_calls=0`），内容与 precheck.log 一致但文件类型/文件名不同。建议统一为实际存在、可追溯的 `results/agent_preflight_checkpoint04.json`。
2. **归档 worktree 存在未提交改动**：`bm01/research/isi-integration/`、`checkpoints/checkpoint-04-integrated-evidence-candidate/` 均为未跟踪（`??`），`bm01/README.md`/`INDEX.md` 被修改。审计期间 checkpoint-04 目录仍在被并发构建（22:24–22:25），因此本审计不把该目录的临时状态当作证据问题。
3. **报告表头"附件数"列**（13/22/71/65/66/79）实际等于 `total_tool_images`（传输图片总数），不等于原图收据数；语义回归报告已单独列出 303 条原图收据，两者不冲突，但建议在性能报告表头注明"传输图片（含派生图）"。

---

## 6. 总体结论与建议动作

1. **问题 1 成立**：归档 `windows_host_acceptance.json` = host-final 8 案（字节相同），`windows_feature_write_failure.json` = 第 9 案（字节相同）；两者与 host-final2 对应案仅 `wall_seconds` 不同（8 处和 1 处），非计时内容 0 差异。
2. **问题 2 明确**：性能报告 48/48 个数值来自 **ir2**（`pack-final`，`dafe59…`），不是最终包 `pack-final2`（`e44ec…`）；ir3 语义结果逐项等价，仅计时/资源略异（合计 −34.8% vs 报告 −34.9%）。建议：要么按 ir3 数值重发性能报告，要么在报告与 `results/README.md` 中显式标注"性能表源自 pack-final 的 ir2 重放，最终包 pack-final2 的复核见 `windows_sdk_replay_checkpoint04.json`（语义一致、计时略异）"。
3. **F-2 需在批准前澄清**：`windows_sdk_replay.json` 与 `windows_sdk_replay_pre_fallback_fix.json` 同哈希，二者都不是最终包的记录；最终包记录是 `windows_sdk_replay_checkpoint04.json`（`87b08290…`，等价于 `publish_replay_metrics.py` 从 ir3 生成的输出）。建议明确文件命名/README 关系，避免把探索性对照当作最终性能证据。
4. **问题 3/4 无差异**：136/316/303 与 11,912/26 均可由 ir2、ir3 的 JSON 与持久化 `vo-*.json` 直接复算证实；唯一措辞建议是区分 T08 的 5 个重放工具错误与 7 个历史 `original_isError`。
5. **阻塞判断**：除 F-2 的来源标注需澄清外，本次审计未发现宿主验收、重放计数或语义回归结论被推翻的证据；`paid_model_calls=0`、9/9 宿主验收、两臂语义一致均成立。

---

## 附录：可复现核对要点

- 规范化哈希（仅去 `wall_seconds`）：
  - 归档 8 案 / host-final / host-final2 前 8 案：`bd37643306b7ab3942f4861593f7223c5d33a263bb7c0e196c8e29bbae88f0ab`
  - 第 9 案（case 级规范化）：`b6d5be41ac6000e36fb03077ff00b0bc98ac0e2143b486c8d394d3cc2d8f3127`
- 文件 SHA-256：
  - `windows_host_acceptance.json` = `b496cfbc53c99fc7ca86f74db9c8c0507f55af60d6195504190027d5eb97ea18`（= host-final/summary.json）
  - `windows_feature_write_failure.json` = `a224ae28361e9e5dc6a4ebac3bf47106098a6658eeb1fef5727e19283af47da7`（= host-write-failure/summary.json）
  - `windows_sdk_replay.json` = `windows_sdk_replay_pre_fallback_fix.json` = `0b62ab730de157bce2819ab69f31c6268b9a4ae645f4f94296223a35fbac2d55`
  - `windows_sdk_replay_checkpoint04.json` = `87b08290d31060f60ea87254d31b5bba47b977e1261f493bbdb20c329ffea6d3`（= `publish_replay_metrics.py` 处理 ir3 的输出）
  - `pack-final` tgz = `dafe59ea4071c28c7db1331a3305d28e515fa8ab2adf6aea043e806892b4a5a3`（207 成员）
  - `pack-final2` tgz = `e44ecdcdcd8b1dcf57a4f68c44ae2dcfaf94d3579eb26ba5ae32b6478c4c3d66`（207 成员，仅 `package/index.js` 与 pack-final 不同）
- 计数聚合：`tool_calls` 求和 = 136；`attachment_ids` 求和 = 316；`original_frame_receipts` 求和 = 303；`result_ref` 计数 = 26（唯一 24）；T08 `persisted_candidates.count` = 11912，canonical sha = `8b01f2f1…`。
- 计时比较一律使用报告同款 half-up 2 位小数；`ir2` 48/48、`ir3` 12/48 匹配性能报告表格。
