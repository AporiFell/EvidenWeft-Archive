# 归档索引

## RTA-01 · ECR-03 B 历史推理流审计

[研究报告](bm02/research/engineering/RTA-01/REASONING_ANALYSIS.md) · [固定归档及校验清单](https://github.com/AporiFell/EvidenWeft-Archive/releases/tag/archive-rta-01-ecr03-b-v1)

恢复 25 步宿主流。专属推理 Token 未知。未追加正式观察。五个分类 ZIP 在草稿及发布后均经下载、外层 SHA-256 与内部清单核验。私有会话、正文、工具载荷及媒体不公开。

## BM02-02 · 微小瞬态观察与重复实验（M02_micro_transient 第二批）

[实验协议](bm02/02/EXPERIMENT_PROTOCOL.md) · [版本锁](bm02/02/EXPERIMENT_LOCK.json) · [插件隔离](bm02/02/PLUGIN_ISOLATION_REPORT.md) · [结果](bm02/02/EXPERIMENT_RESULTS.md) · [三轮重复分析](bm02/02/REPEATED_TRIAL_ANALYSIS.md) · [研究状态](bm02/02/RESEARCH_STATE.json)

1 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = **9 场真实 Agent 观察**。观察路由与 BM02-01 完全相同。预检在**动态激活后**复查工具面：C 由 11 增至 18 个工具（均为自身视觉能力），P1/P2 持平，零泄漏。9/9 自然完成，累计代理费用 CNY 4.0705。

三个产品在陈述层面全部正确识别 S-03 瞬态（14.20–14.64 s 红色三角形 + `E09`）并否定 S-04 变化。P2 三场的**图像覆盖仲裁已完成**：直接查看实际交付的图像附件，确认收到烧录时码 014.52 / 014.64 / 014.56 s 的帧，均在真值窗口内；该仲裁为**单评**，不是双评。

恢复冻结四项事实（F03.1–F03.4，分母 4）后：`P1/R3` 的 F03.2 未获支持（把 14.64 s 断言为已恢复，真值窗口延续到 14.64 s、14.68 s 才恢复）；P2 三场的 F03.3 未获支持（采样间隔 2–3 s，无法排除 0.44 s 的 S-04 瞬态，其否定陈述本身正确）。初评分母 3 的结果完整保留，帕累托前沿仍以初评为基准。

[批次目录](bm02/02/README.md) · [BM02 总览与累计进度](bm02/README.md) · [BM02 索引](bm02/BM02_INDEX.md) · [9 场去标识收据](bm02/02/observations/bm02_02_9_receipts_sanitized.json) · [评分](bm02/02/evaluations/SCORES.json) · [帕累托前沿](bm02/02/evaluations/PARETO_FRONTIERS.json)

## BM02-07 · 长视频观察与重复实验（M08_long_monitor 第三批）

[实验协议](bm02/07/EXPERIMENT_PROTOCOL.md) · [版本锁](bm02/07/EXPERIMENT_LOCK.json) · [插件隔离](bm02/07/PLUGIN_ISOLATION_REPORT.md) · [结果](bm02/07/EXPERIMENT_RESULTS.md) · [三轮重复分析](bm02/07/REPEATED_TRIAL_ANALYSIS.md) · [研究状态](bm02/07/RESEARCH_STATE.json)

1 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = **9 场真实 Agent 观察**，素材 240 秒。观察路由与前两批完全相同。预检在动态激活后复查工具面：C 由 11 增至 18 个工具（均为自身视觉能力），P1/P2 持平，零泄漏。9/9 自然完成，累计代理费用 CNY 2.754633，本批次无无效尝试。

九场在**陈述层面全部满分**：都定位到 162.4–167.0 s 的唯一告警，读出 `ALERT-47` / `CODE: K9M2`，描述 CP-2 的蓝色货块，否定第二次告警并声明未知边界。差异只在 F08.3 全片否定：C 靠 2400 帧全片 D2 扫描、P1 靠全片场景切换检测加 3–6.3 s 采样支持；P2 的最大采样间隔 25–50 s 无法排除同为 4.6 s 的第二次事件。P2 的否定陈述正确且已如实声明采样限制，属**证据不足**而非越界断言，越界计数为 0。

[批次目录](bm02/07/README.md) · [9 场去标识收据](bm02/07/observations/bm02_07_9_receipts_sanitized.json) · [三项事实逐项复核](bm02/07/evaluations/THREE_FACT_REVIEW.json) · [已复核未计分候选标记](bm02/07/evaluations/ADJUDICATION.json) · [评分](bm02/07/evaluations/SCORES.json) · [帕累托前沿](bm02/07/PARETO_FRONTIERS.json)

## 阶段性 Benchmark 汇总

[总览](bm02/benchmark/BENCHMARK_OVERVIEW.md) · [覆盖矩阵](bm02/benchmark/BENCHMARK_COVERAGE_MATRIX.json) · [聚合结果](bm02/benchmark/BENCHMARK_AGGREGATE_RESULTS.json) · [限制与待仲裁](bm02/benchmark/BENCHMARK_LIMITATIONS.md) · [BM02 索引](bm02/BM02_INDEX.md)

**累计 45 场正式运行**（BM02-01 = 27，BM02-02 = 9，BM02-07 = 9），2 次无效尝试，已覆盖 3 段素材（24 / 30 / 240 秒）与 5 个任务。代理费用合计 CNY 14.149890；实际支付费用 **unknown**。时长覆盖与视频类型覆盖分列报告；不使用跨任务合并的单场前沿宣布产品排名；不把三轮中最快时间与最低费用拼接为虚构运行。

## BM02-01 统计修正（只读审计，零新增付费调用）

[统计审计](bm02/01-audit/BM02_01_STATISTICAL_AUDIT.md) · [修正后统计](bm02/01-audit/CORRECTED_STATS.json) · [修正后重复分析](bm02/01-audit/REPEATED_TRIAL_ANALYSIS_CORRECTED.md) · [修正后逐任务前沿](bm02/01-audit/PARETO_FRONTIERS_CORRECTED.json)

核查 BM02-01 首版发布的六项统计说法，五项有误：耗时极差、图片口径、CPU 排序、工具调用次数、以及工具时间被并行调用重复累加（P1 分项之和 156.8 s 超过实际墙钟 131.5 s）。27 场原始运行与首版报告均未改动，首版保留为修订前基线。规则类修改（Z 需反驳与越界双零、逐任务前沿为主、越界检测器 v1→v2）显式标注 `post-hoc`。

## BM02-01 · 完整视觉观察产品重复实验（M01_static_board 第一批）

[实验协议](bm02/01/EXPERIMENT_PROTOCOL.md) · [版本锁](bm02/01/EXPERIMENT_LOCK.json) · [插件隔离](bm02/01/PLUGIN_ISOLATION_REPORT.md) · [结果](bm02/01/EXPERIMENT_RESULTS.md) · [三轮重复分析](bm02/01/REPEATED_TRIAL_ANALYSIS.md) · [研究状态](bm02/01/RESEARCH_STATE.json)

3 个冻结任务 × 3 个完整产品 × 3 轮独立重复 = **27 场真实 Agent 观察**。每场一个独立进程与冷缓存；24 个通用能力禁用；P2 watch-skill 由 39 个原生 MCP 工具裁剪至 16 个纯视觉工具。9/9 零付费预检通过。27/27 自然完成，26/27 干净零错误，累计代理费用 CNY 7.3247。

[批次目录](bm02/01/README.md) · [BM02 总览](bm02/README.md) · [27 场去标识收据](bm02/01/observations/bm02_01_27_receipts_sanitized.json) · [评分](bm02/01/evaluations/SCORES.json) · [帕累托前沿](bm02/01/evaluations/PARETO_FRONTIERS.json)

## ISI-02 · 完整系统计算与证据依赖

[研究状态](bm01/research/isi-02/RESEARCH_STATE.json) · [依赖审计](bm01/research/isi-02/SYSTEM_DEPENDENCY_AUDIT.md) · [实验结果](bm01/research/isi-02/EXPERIMENT_RESULTS.md) · [GitHub 复现](bm01/research/isi-02/REPRODUCTION_GUIDE.md)

## ISI-01 · 完整 VisuReach 独立研究

[研究状态](bm01/research/isi-01/RESEARCH_STATE.json) · [架构审查](bm01/research/isi-01/INDEPENDENT_SYSTEM_AUDIT.md) · [结果](bm01/research/isi-01/EXPERIMENT_RESULTS.md) · [GitHub 复现](bm01/research/isi-01/REPRODUCTION_GUIDE.md)

独立研究分支汇集冻结候选、清洗收据的零模型调用复跑、确定性试验与触发器原型。原有 BM01 归档基线由固定提交引用。

## Checkpoint 04 Candidate · ISI-01/02 Integrated Evidence

[Checkpoint 04 归档目录](checkpoints/checkpoint-04-integrated-evidence-candidate/README.md) 封存 ISI-01/02 完整产品集成候选：工程集成、Windows DSH SDK `0.2.0-rc.2` 宿主验收 **9/9**、六条历史轨迹离线重放与零付费预检均已完成，状态 **`ready_for_approval`**。仅提交至独立归档分支 `integration/isi-01-02-candidate`，未合并 `main`，未发布 Release；冻结 Checkpoint 01/02/03 保持未动。真实 Agent 实验尚未执行，付费模型调用为 **0**。

- **候选版本锁**：[ISI_RELEASE_CANDIDATE_LOCK.json](checkpoints/checkpoint-04-integrated-evidence-candidate/locks/ISI_RELEASE_CANDIDATE_LOCK.json)
  - `AporiFell/dsh-visureach` (`integration/isi-01-02-rc`): `6466eebe6b618598b6e1a8c33a34f2d33ed62dbe`
  - `AporiFell/EvidenWeft` (`integration/isi-01-02-candidate`): `323df669bb806984e18c25b3a75756504d646491`
  - `AporiFell/PrediLoom` (`integration/isi-01-02-candidate`): `9e212088c930bce2e02d24ef74dbc337ab0a0726`

| 目录 | 内容说明 |
|---|---|
| [reports/](checkpoints/checkpoint-04-integrated-evidence-candidate/reports) | 六份交付文档：集成、宿主验收、语义回归、完整产品性能、真实 Agent 实验计划、版本锁 |
| [locks/](checkpoints/checkpoint-04-integrated-evidence-candidate/locks) | 候选版本锁（提交、安装包 SHA-256、依赖、SDK 身份、运行配置、预检证据与风险） |
| [measurements/](checkpoints/checkpoint-04-integrated-evidence-candidate/measurements) | 公开审查通过的原始测量：SDK 宿主验收、MCP 合同、投影控制、六轨迹重放、缓存/PAK 完整性、零付费预检 |
| [tools/](checkpoints/checkpoint-04-integrated-evidence-candidate/tools) | Windows 验收、重放、发布与预检工具 |
| [artifacts/](checkpoints/checkpoint-04-integrated-evidence-candidate/artifacts) | 可公开的 PrediLoom 安装包（MIT）；VisuReach/EvidenWeft 验收包含本机绝对路径，扣留本地 |

## Checkpoint 03 Candidate · Spatial Demand Execution（`bm01/`）

[BM01 完整研究归档目录](bm01/README.md) 为后续独立研究准备的完整自包含工作区（仅提交至独立归档分支 `checkpoints/checkpoint-03-spatial-demand-candidate`，未合并 `main`，未发布 Release；冻结 Checkpoint 01/02 保持未动）。包含 **56 场真实 Agent 轨迹去标识收据与评阅台账、CR-08 / SO-01 / SO-02 全量性能与 `T02/T12/T07a/T09/T11/T08` 六轨迹离线重放数据、全部 8 段合成可控视频（M01–M08）、七维指标与帕累托前沿、完整复现脚本与缺失/排除说明**。

- **统一候选 Git Tag**：`checkpoint-03-spatial-demand-candidate`
  - `AporiFell/dsh-visureach` (`optimization/so02-spatial-demand`): `cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a`（研究交接文档入口位于独立分支 `handoff/so02-codex-research` 的 `docs/research-handoff/`）
  - `AporiFell/EvidenWeft` (`optimization/so02-spatial-demand`): `dc61f595626f8285dc757536d4e5f46039d4b161`
  - `AporiFell/PrediLoom` (`fix/pl04-constraint-propagation`): `9e212088c930bce2e02d24ef74dbc337ab0a0726`

| 目录 / 文件 | 内容说明 |
|---|---|
| [bm01/PROVENANCE.json](bm01/PROVENANCE.json) & [MANIFEST.json](bm01/MANIFEST.json) | 跨仓锁定提交、171 份公开文件的 SHA-256 与零凭据/零本地路径卫生检验证明 |
| [bm01/RAW_TO_PUBLIC_MAP.json](bm01/RAW_TO_PUBLIC_MAP.json) & [MISSING_AND_EXCLUDED_MATERIALS.md](bm01/MISSING_AND_EXCLUDED_MATERIALS.md) | 原始实验文件到脱敏公开数据的哈希对应关系，及缺失/排除材料与复现替代方案清单 |
| [bm01/observations/](bm01/observations) | 56 场真实 Agent 实验（Round 1 20 场、Round 2 B1 10 场、System B2 21 场、SO-01 5 场）去标识逐调用收据与 4 份评阅台账 |
| [bm01/evaluations/](bm01/evaluations) | 四批七维指标/AUBC/AUBT/帕累托数据集、CR-08 校验、SO-01 验收、`so02_semantic_decomposition_and_cache_audit.json` 与 `so02_trace_replay_comparison.json` |
| [bm01/reports/](bm01/reports) · [protocols/](bm01/protocols) · [plans/](bm01/plans) · [locks/](bm01/locks) | 含 `SO02_OFFLINE_REPLAY_REPORT.md`、`SO02_SUPPLEMENTARY_PERFORMANCE_AND_CACHE_AUDIT.md`、`SO02_PRODUCT_PERFORMANCE_SUMMARY.md`、`SO02_EXPERIMENT_PLAN.md` 及协议/版本锁 |
| [bm01/corpus/](bm01/corpus) · [evaluation_sealed/](bm01/evaluation_sealed) | 8 段可控合成视频 (`M01–M08`, `TASK_MANIFEST.public.json`, `MEDIA_PROVENANCE.md`) 及运行隔离评测真值 (`EVALUATION_LOCK.json`) |
| [bm01/tools/](bm01/tools) & [plots/](bm01/plots) | 可移植复现/分析/绘图/离线重放工具脚本与 SVG 收益/帕累托图 |

## Checkpoint 02 Candidate · Observation Economy（`checkpoint-02-observation-economy-candidate`）

[Checkpoint 02 Candidate 归档目录](checkpoints/checkpoint-02-observation-economy/README.md) 封存 SO-01 Observation Economy 回归候选版本及全部可公开验收/七维评价数据（仅提交至独立归档分支 `checkpoints/checkpoint-02-observation-economy`，未合并 `main`，未发布 Release；冻结 Checkpoint 01 保持未动）。

- **候选 Git Tag**：`checkpoint-02-observation-economy-candidate`
  - `AporiFell/dsh-visureach` (`optimization/so01-observation-economy`): `1925c3ae783ec4454f7282151e43709d72021147`（Tag 对象 `eda3c9bd2b66c25777a24ee91e1b9bb4a97b2493`，Apache-2.0）
  - `AporiFell/EvidenWeft` (`bm01/cr08-win-fix`): `3661b42377c85ae2eda134d25758ced35620fd3c`（沿用 `checkpoint-01-autonomous-observation`，Apache-2.0）
  - `AporiFell/PrediLoom` (`fix/pl04-constraint-propagation`): `9e212088c930bce2e02d24ef74dbc337ab0a0726`（沿用 `checkpoint-01-autonomous-observation`，MIT）

| 目录 / 文件 | 内容说明 |
|---|---|
| [PROVENANCE.json](checkpoints/checkpoint-02-observation-economy/PROVENANCE.json) | 锁定仓库提交、候选 Tag、基线 Checkpoint 01 引用与排除声明 |
| [MANIFEST.json](checkpoints/checkpoint-02-observation-economy/MANIFEST.json) | Checkpoint 02 全部 65 个已脱敏公开文件的逐文件字节数、SHA-256 与卫生零命中证明 |
| [reports/](checkpoints/checkpoint-02-observation-economy/reports) | 20 份 SO-01 设计/实现/验收/实验报告、Round 2/System B2 诊断报告、版本锁与 `RUN_INDEX.md` |
| [evaluations/](checkpoints/checkpoint-02-observation-economy/evaluations) | Stage 1 DSH 验收、Preflight、`SO01_RUN_SUMMARY.json`、七维指标报告、同任务对照及 SVG 图表 |
| [observations/](checkpoints/checkpoint-02-observation-economy/observations) | SO-01 五场真实回归去标识结构化收据 (`so01_receipts_sanitized.json`) 与 CP01 对照诊断 |
| [provenance/](checkpoints/checkpoint-02-observation-economy/provenance) | 公开合成语料元数据与不含真值答案的任务清单 |
| [tools/](checkpoints/checkpoint-02-observation-economy/tools) | 10 份已脱敏与语法验证通过的 BM01/SO-01 指标分析、绘图、DSH 探针与复现脚本 |

## Checkpoint 01 · Autonomous Observation（`checkpoint-01-autonomous-observation`）

[Checkpoint 01 归档目录](checkpoints/checkpoint-01-autonomous-observation/README.md) 封存 CR-08 按能力、真实支持域及共享根计算架构在 Windows/DSH 宿主上的集成与 Benchmark 验收检查点（仅提交至独立归档分支 `checkpoints/checkpoint-01-autonomous-observation`，未合并 `main`，未发布 Release）。

- **统一 Git Tag**：`checkpoint-01-autonomous-observation`
  - `AporiFell/dsh-visureach` (`bm01/cr08-integrated`): `2fe76fa319725e721e1aaba15c351603e00504ff`（Tag 对象 `bf8461defe0d948a2e01eb77e353d2fb0a941f1e`，Apache-2.0）
  - `AporiFell/EvidenWeft` (`bm01/cr08-win-fix`): `3661b42377c85ae2eda134d25758ced35620fd3c`（Tag 对象 `cfad76db1c530b9d1a02000d8be2f74624eadb32`，Apache-2.0）
  - `AporiFell/PrediLoom` (`fix/pl04-constraint-propagation`): `9e212088c930bce2e02d24ef74dbc337ab0a0726`（Tag 对象 `5a79dad6fad9cde6875e32bd8d7f9b98712b4607`，MIT）

| 目录 / 文件 | 内容说明 |
|---|---|
| [PROVENANCE.json](checkpoints/checkpoint-01-autonomous-observation/PROVENANCE.json) | 三个锁定仓库提交、Tag 引用、CR-08 上游输入、Round 1 与竞争插件（`dsh-video-storyboard@0.8.3`, `watch-skill@1.4.3`）基线锁与排除声明 |
| [MANIFEST.json](checkpoints/checkpoint-01-autonomous-observation/MANIFEST.json) | Checkpoint 01 全部 58 个已脱敏公开文件的逐文件字节数、SHA-256 与许可清单 |
| [reports/](checkpoints/checkpoint-01-autonomous-observation/reports) | 18 份 CR-08 验收、Round 1 对比、契约修复回归、冷启动剖析、统计修订与 Round 2 计划报告及版本锁 (`bm01-lock-v2.json`, `RELEASE_CANDIDATE_LOCK.json`) |
| [evaluations/](checkpoints/checkpoint-01-autonomous-observation/evaluations) | 12 份公开确定性实测数据（冷启动剖析、CR-08 性能与同源奇偶校验、Round 1 请求重放、Windows DSH 5 模式验证、Layer-1 基线、统计审计、引用审计） |
| [observations/](checkpoints/checkpoint-01-autonomous-observation/observations) | Round 1 全部 20 场实验去标识结构化执行与 SDK 收据汇总 (`round1_receipts_sanitized.json`) |
| [provenance/](checkpoints/checkpoint-01-autonomous-observation/provenance) | 合成语料元数据 (`generated_media_meta.json`) 与不含真值答案的公开任务清单 (`TASK_MANIFEST.public.json`) |
| [tools/](checkpoints/checkpoint-01-autonomous-observation/tools) | 20 份已脱敏的可复现 Benchmark、重放、奇偶校验、统计与 DSH 探针脚本（已通过 Python 编译与 Node 语法检查） |

> **明确排除项**：账户凭据、API 密钥、钱包/会话/账户标识、本地配置文件（`profile.yml` / `dispatch.json`）、私有素材与原片视频/图片帧、未公开封存评测答案与语料生成真值脚本（`EVALUATION_LOCK.json`、`generate_corpus.py`、`verify_corpus_integrity.py` 及 `MODEL_ISOLATION`）、未经脱敏的模型提示词/推理过程/全文回答，以及大型可重建路由/特征缓存、虚拟环境、`node_modules`、`whl`/`tgz` 安装包与原始 JSONL 转录日志。

## 历史研究源码 · 2026-12-01

[研究源码快照](https://github.com/AporiFell/EvidenWeft-Archive/releases/tag/research-source-2026-12-01) 保留原始导入结构、实验配置、阶段十一至十四复跑入口和 Apache 2.0 许可。两个 ZIP 对应迁移前的 EvidenWeft 默认分支与研究分支。下载后用同一 Release 的 archive-index.json 核验 SHA-256。素材和研究数据见下列分类归档。


## 阶段十四研究数据 · 2026-12-01

[阶段十四分类归档](https://github.com/AporiFell/EvidenWeft-Archive/releases/tag/records-2026-12-01-stage14) 收录六维分配审计、等量与同库存对照、全真实源帧完整算法、基础扫描与 AMR 实测。

| 压缩包 | 对应资料 |
|---|---|
| [reports.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage14/reports.zip) | 选择、互补、覆盖、全源和依赖报告 |
| [evaluations.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage14/evaluations.zip) | 覆盖 CSV 和五臂密度测量汇总 |
| [failures.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage14/failures.zip) | 运行恢复及各臂遗漏 |
| [observations.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage14/observations.zip) | 宿主六维查询、签名 C 测量复用及 AMR 附件统计 |
| [provenance.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage14/provenance.zip) | 源签名、阶段十三留出曝光、冻结基线 |

[附件签名清单](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage14/archive-index.json)

## 阶段十三研究数据 · 2026-12-01

[阶段十三分类归档](https://github.com/AporiFell/EvidenWeft-Archive/releases/tag/records-2026-12-01-stage13) 收录等量与自然目录对照、证据互补、时间细化反例及两段新实拍来源。

| 压缩包 | 对应资料 |
|---|---|
| [reports.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage13/reports.zip) | 六份独立阶段报告 |
| [evaluations.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage13/evaluations.zip) | 等图量、自然目录与固定回归汇总 |
| [failures.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage13/failures.zip) | 短事件和观察失败诊断 |
| [observations.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage13/observations.zip) | DSH Max 完成、失败、附件和用量汇总 |
| [provenance.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage13/provenance.zip) | 拍摄作品署名、源签名及封存评价哈希 |

[附件签名清单](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-12-01-stage13/archive-index.json)

## 历史分类归档

[2026-11-30 分类归档](https://github.com/AporiFell/EvidenWeft-Archive/releases/tag/records-2026-11-30)

| 压缩包 | 内容 |
|---|---|
| [reports.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-11-30/reports.zip) | 历史阶段、插件工程、DACF/AMR 及阶段十一和十二报告 |
| [evaluations.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-11-30/evaluations.zip) | B0、对照、定位和原图覆盖等可公开指标 |
| [failures.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-11-30/failures.zip) | 可公开的失败归因、反例及消融 |
| [observations.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-11-30/observations.zip) | 去标识观察收据和模型实验统计 |
| [provenance.zip](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-11-30/provenance.zip) | 素材元数据、来源签名、允许公开的历史协议 |

[附件校验清单](https://github.com/AporiFell/EvidenWeft-Archive/releases/download/records-2026-11-30/archive-index.json) 给出每个 ZIP 的 SHA-256。各包内的 MANIFEST.json 给出每个文件的许可和发布字节签名。路径前缀标记资料来自 Archive 旧树、算法或插件。
