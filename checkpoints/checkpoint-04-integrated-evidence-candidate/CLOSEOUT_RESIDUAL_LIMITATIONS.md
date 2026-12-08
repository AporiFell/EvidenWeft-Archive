# ISI-01/02 · 剩余限制（Checkpoint 04 收口）

本文件汇总不影响本轮验收结论、但限制对外生产声明的残余风险。数字均取自下列归档文件与本机记录，未新增实验、未调用付费模型。范围：`ISI_INTEGRATION_REPORT.md`、`ISI_PRODUCT_PERFORMANCE_REPORT.md`、`ISI_SEMANTIC_REGRESSION_REPORT.md`、`ISI_HOST_ACCEPTANCE_REPORT.md`、`ISI_AGENT_EXPERIMENT_PLAN.md`、`artifacts/README.md`、`results/README.md`、`results/pak_integrity.json`、`ISI_RELEASE_CANDIDATE_LOCK.json`。

## 1. PAK 等长内容损坏

- **不可检测**：PAK 批量帧文件没有逐帧校验，索引只记录 `pak`、`frame_bytes` 与逐序数偏移。`results/pak_integrity.json` 的合成字节故障注入显示，等长单字节损坏（`equal_length`）结果为 `returned_frame: true`、`still_requested: false`、`index_survived: true`、`matches_original: false`——损坏帧被当作有效帧返回并被请求消费，且没有任何报错。
- **可检测**：截断（`truncated`）结果为 `returned_frame: false`、`still_requested: true`、`index_survived: false`、`matches_original: false`——读取时因长度不符报 `OSError: Truncated pak slice` 并丢弃索引，地址保留待重建。特征记录带内容摘要，损坏会重算；写入失败会明确报错且不发布完成收据。
- **注入条件**：`tools/probe_pak_integrity.py` 用 12 字节合成帧（2×2×3、`np.arange(12, dtype=np.uint8)`）；等长损坏为 `data[0] ^= 1`，截断为删除末字节。`results/pak_integrity.json` 共 297 字节，SHA-256 `b810a716…`。
- **影响面**：等长损坏可能改变后续测量与候选；原图重解码校验只保护实际交付的原图证据（原生 PNG 与传输 PNG 哈希分别核验），不能证明全部候选未受影响（`ISI_INTEGRATION_REPORT.md`）。若使用场景要求容忍任意缓存位损坏，该限制阻碍把本候选视为可靠生产版本。
- **范围**：本轮不重构存储格式，`ISI_RELEASE_CANDIDATE_LOCK.json` 的 `open_risks` 明确 "storage refactor explicitly out of scope"。缓解措施为每场全新缓存、避免外部修改、保留真实原图核查；只降低暴露，不消除静默损坏。

## 2. Windows 路径长度：缓解与残余

- **已发生故障**：首轮 T07a 原图批处理 `mkdtemp` 返回 `ENAMETOOLONG`，批处理暂存前缀为 **243** 字符；该轮候选原图收据 **0**（基线 64）、候选图片 **0**（基线 71），按无效对照停止并排除（`results/windows_path_failure_attempt.json`，涉及包 SHA-256 `93d95361…`、提交 `1234e130…`）。
- **已做缓解**：把完整源 SHA、完整运行时 SHA 与模式组合后再做 SHA-256，生成短缓存目录名 `v2-<source|ic01>-<64 位十六进制>`；读取 manifest 时仍校验完整源与运行时身份；新目录不复用旧布局（`ISI_INTEGRATION_REPORT.md`）。按 `video_observer_offline060/index.js`（改动提交 `bc76bb3`，候选提交 `c1bb9fbb` 与验收包 rc 提交 `6466eebe` 树对象相同）推算：旧名为 64 位源 SHA + 模式 + 64 位运行时 SHA，`source` 模式 136 字符、`ic01` 模式 134 字符；新名为 `v2-` + 模式 + 64 位 compactKey，分别为 74 / 72 字符。该 136→74 为本文件推算值，非归档文档原有数字。
- **已验证**：长路径 E2E `passed: true`（`results/node_e2e_long_path.json`）；本机将该检查放在 `final2-long-windows-cache-path-check/this-folder-simulates-the-longer-candidate-run-name`（实测路径长 105 字符）下执行，`dyn-cache`/`mcp-cache` 均正常生成。真实原图重采样和“不同禁用维度不复用原索引”的隔离回归通过。
- **残余**：报告原文明确“任意深度的调用者目录并不因此获得无限长度保证”。短名只缩短固定部分，调用方可控的目录深度仍与嵌套暂存目录共同占用 Windows 传统路径长度上限，深层调用方仍可能触发同类失败。

## 3. 测量限制

- **单次配对**：六条轨迹、每臂各 **136** 次工具调用；每条轨迹只有一次配对测量，操作系统文件缓存未清空，不能作统计显著性推断（`ISI_PRODUCT_PERFORMANCE_REPORT.md`）。
- **总量与个别轨迹**：工具耗时合计 **348.97 → 227.30 秒（-34.9%）**；T12 为 **-49.9%**，T08 为 **-36.7%**；T02、T07a、T11 单次略慢，T09 略快，不能据此推断稳定细小差异。
- **口径**：CPU 为 Windows Job Object 累计用户态+内核态；内存为 Job 峰值，不等同 Linux RSS；缓存为重放后文件字节总量；未与历史 Linux 计时计算加速倍率。首张原图累计**工具**耗时 T08 为 **78.59 → 78.74 秒**，不含模型等待或自主规划。
- **离线重放 ≠ 真实 Agent**：所有数值只是固定调用序列的离线重放，不是付费 Agent 的端到端时间、理解质量、成本或收益曲线（`ISI_PRODUCT_PERFORMANCE_REPORT.md`）。
- **最终包重放差异**：性能报告数字来自 `results/windows_sdk_replay.json`；最终安装包（rc 提交）重放 `results/windows_sdk_replay_checkpoint04.json` 为 **361.70 → 235.77 秒（-34.8%）**，两者语义结果一致、计时略有差异（归档 `checkpoints/checkpoint-04-integrated-evidence-candidate/README.md` 亦如此说明）。引用性能数字时须指明所用重放文件。
- **真实 Agent 未执行**：`real_agent_experiments_run: 0`，`paid_model_calls: 0`（`PROVENANCE.json`、`ISI_RELEASE_CANDIDATE_LOCK.json`）；`ISI_AGENT_EXPERIMENT_PLAN.md` 只是待批准计划，并非已执行实验。
- **预算守卫不是硬上限**：建议上限 **CNY 2.00**、单场守卫 **CNY 0.90**、批次预留 **CNY 0.15**、最低新场启动余额 **CNY 0.25**；守卫为 post-step 代理，已发出请求可能超预留，历史注释列出单步约 **CNY 0.56** 的理论极端量级，中断 HTTP 请求后的服务方计费可能高于本地收据。`--accept-inflight-overshoot-risk` 只是技术门槛，不能代替用户批准。
- **语义比较边界**：`ISI_SEMANTIC_REGRESSION_REPORT.md` 明确不声称对每个工具的每个可见字段逐字比较，也不预测真实 Agent 在接口变化后的后续行为；故障状态不能只看 MCP `isError`（CP03 缺失分析 PNG 可返回结构化 `dependency_missing` 而 `isError=false`）。

## 4. 安装包扣留

- **被扣留**：VisuReach `local-dsh-video-observer-0.7.0-rc.3.tgz`（SHA-256 `e44ecdcd…`）与 EvidenWeft `evidenweft_runtime-0.7.0rc3-py3-none-any.whl`（SHA-256 `11555c63…`）因继承历史源码中的本机绝对路径，按归档隐私规则仅保留本地；不以修改后的包冒充验收包（`artifacts/README.md`）。
- **可重建但非字节一致**：可从源码提交重建（dsh-visureach `6466eebe…`、EvidenWeft `323df669…`），但“重建的压缩包字节不保证与本机验收包完全一致”。
- **可公开**：仅 PrediLoom `prediloom-0.4.0rc1-py3-none-any.whl`（32,381 字节，SHA-256 `4c94947e…`，MIT）。
- **影响**：第三方无法对验收包本身做哈希校验，只能重建后复验；本轮所有宿主验收与性能数字绑定本机扣留包。

## 5. 其他限制

- **M09 不再分发**：仅公开来源、许可与校验值（LittleT889 / Wikimedia Commons `Water_bottle_flipping.webm`，CC BY-SA 4.0，SHA-256 `9468eefa…`）；T09/T11 复验需 `BM01_EXTERNAL_M09`，公开清单 M09 为占位符（`artifacts/README.md`、`bm01/corpus/MEDIA_PROVENANCE.md`）。
- **动态披露与历史静态 T08 不可同条件比较**：候选默认 `disclosureMode: "dynamic"`，动态初始 **11** 个工具、静态回退 **42** 个；历史 T08 为静态披露，`ISI_AGENT_EXPERIMENT_PLAN.md` 要求明确标注该条件差异。
- **归档一致性缺陷**：`results/windows_sdk_replay_pre_fallback_fix.json` 与 `results/windows_sdk_replay.json` 字节完全相同（同为 SHA-256 `0b62ab73…`），但 `results/README.md` 称前者为“移除历史私人 Python 回退之前”的对照、属包 SHA-256 `dafe59ea…`。该副本无法用于区分修复前后，引用时须以 `windows_sdk_replay.json` 为准。
- **历史基线脚本**：旧宿主脚本有两条断言依赖旧作用域说明与旧越界错误文字，修订为实际语义字段后重跑才通过，不能直接当作同条件历史基线（`ISI_HOST_ACCEPTANCE_REPORT.md`）。
- **加速归因**：T08 第 9 号无效 `amr_scope` 由 4.50 秒降至约 0.0014 秒属错误处理修复，不应把全部差额归因于严格同语义加速；后续有效 AMR 由 1.70 秒增至 4.74 秒。全片分析 PNG 两臂均为 **2,400** 张，未声称全片 PNG 数量减少。
- **部分验收数字无归档日志**：`results/` 中可核对 EvidenWeft 原有回归 **9/9**（`evidenweft_unittest.log`，45.271 秒）与特征缓存可靠性 **2/2**（`window_features_unittest.log`，0.027 秒），但 `ISI_HOST_ACCEPTANCE_REPORT.md` 所称 PrediLoom **39/39** 在本轮归档 `results/` 与本机运行结果目录中均无对应测试日志，只能引用报告与 `PROVENANCE.json` 的转述（`prediloom_tests: "39/39"`）；逐项复算该数字时不可得。
- **复验依赖本机历史资产**：Windows SDK 重放入口依赖用户现有的 BM01 Windows 宿主、历史协调器与本地原始收据；GitHub 克隆无法凭空恢复私人素材或账户，公开清洗收据只保留派生数值、PTS 与摘要（`README.md`、`results/README.md`）。
- **验收计数出处**：`windows_host_acceptance.json` 记录 8 个场景（`C_so02_full_accept` … `C_isi_fallback`），`windows_feature_write_failure.json` 记录 1 个写入故障场景，两者合计与报告所称 **9/9** 一致；全部在 provider 入口拦截，`paid_model_requests=0`。
