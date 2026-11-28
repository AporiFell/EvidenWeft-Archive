# 当前实际架构

**基线为 VisuReach 0.6.0 和其冻结的 EvidenWeft D1–D6。** 正式运行是离线导入、首次提名、导航、回源、独立测量与修订。DACF 双锚点和 AMR 有独立研究入口。阶段一至五的对象作用域、关系累计坐标、独立角色、局部证据区域和本轮场景出现段都按研究层解释。0.5.0 文件模拟实时入口、协议及测试保留，实时研发仍暂停。 [正式清单](../plugin_offline/run_manifest.json) · [正式入口](../video_observer_offline060/index.js) · [研究入口](../dacf_round6/persistent.mjs)

## M0–M9 实际执行

| 模块 | 正式运行路径和开关 | 独立研究与未验证范围 |
|---|---|---|
| M0 源、粗池、PTS | `video_open → indexVideo → index_video.py → resumable.scan`。FFprobe 枚举源 PTS，FFmpeg 选择 RGB，5 FPS 为默认。 `sampleFps`、`frameLimit`、`disabledDimensions`、分析栅格决定缓存后缀。输入拒绝变化源或撤回源。 | 精确读、VFR 时标契约和旧源变更工程实证；跨主机恢复、长期逐源淘汰及非 Windows 同等验收欠缺。 |
| M1 基础视觉 | 粗索调用注册、残差、亮度、质量。按需 `visual_compare` 和局部 Python worker 分开取色差、边缘、相位、SIFT、残余。完整计算可查 `evidence_detail`。 | 局部点与位置误差分离已有实测。低纹理、大平移和模糊存在明确不可评。纯物理解释仍需核验。 |
| M2 候选身份 | `object_candidate` 存真实 ROI、六类可查询别名、多原型和假设。 `compare_object_views` 按候选或显式原图范围比较，`appearance_search` 从原图向目录逐项直接比较。 | 阶段一/二有局部有效 ID 与可选跨段比较，阶段三/四保留 SIFT/LK 对照。正式链路没有全片自动物理身份或自动作用域消费。背景相同、位置相同或未匹配均不足以裁定实例。 |
| M3 空间参照 | `local_observation.pair/fit` 分别测目标 ROI、排除目标后的上下文并留出。图2为图像投影关系。 | 阶段四验证局部稳定点/边缘可供参照，仍出现横移失配。无真 3D、无物理位姿或跨界时刻结论。 |
| M4 差异 | `visual_compare`、A/B/XB/XD、`change_triggers/recheck` 分别消费明确的 PTS 或 P2-17 已保存触发。可按需独立关断。 | P2-17 的可运行重查已接；DACF 的相对锚点和累计路径是另外的研究路径。测量前提及不同域不合成通用过渡分数。 |
| M5 状态、关系 | `relation_figure2` 用冻库、分析栅格或原图收据；`state_chain` 保存带候选、关系、PTS、依赖的状态记录并显式留未知。 | 阶段二的离散关系轴和阶段三/四保留独立原始量，不跨已未知身份自动连续。未有可靠实拍全片自动关系链。 |
| M6 独立证据 | `proof.js` 保存结果，`evidence_reference/claim_verify/observation_review` 区分来源、裁切父链、复解码及依赖；同一源根避免被重复算成独立支持。 | 阶段二命题试验账本可撤有作用域的身份假设并传播到依赖解释。稳定原始测量保持；未知、同现与物理排斥不能互换。 |
| M7 关键帧与图 | `resumable.scan → if16/nominate → if16/select.merge → if17/catalog`。每 PTS 同条目保留所有理由。图1 I 与图2辅助 R 经需要时计算，波形的 I/S 来自目录和粗导航。 | DACF 读冻库后作二次调查。阶段五场景只是可选下游元数据；跨帧互补、语义包含和全片图2 R 曲线没有默认自动策略。 |
| M8 查询与导航 | 明确区分 `catalog_search/wave_query`、`evidence_graph`、`evidence_routes`、`delivery_request/source_resample`。后两者可直接请求合法源时间。OCR、字幕、ASR、CLIP 为独立支路并带来源/时间。 | AMR 按节点查询与主动时空细化来自研究安装入口。R6 用 SQLite 保留会话树，恢复依据会话、源 SHA、计划 SHA；不能据此推定跨主机、数据库损坏和同 ID 多进程同时写入已验证。 |
| M9 观察与修订 | `observation_goal/record/dispute/review`、台账追加旧版本，`claim_verify` 可复验原图。记录观看目的属于实际取图条件，和任意合法源时间、导航和停点分开。 | 工程调用、实际收图、模型后继答复及真实性分别验收。从未证明独立研究工具一般性理解收益。 |

正式运行还包括本机 `viewer.js` 时间轴、独立 `mcp_stdio.js`、安装包和 `observer_guide`。首次取图依赖同源任务目的和可接收图像的路线。 `integration:false` 会关扩展；`researchNavigation`、`visualCompare`、`evidenceSearch`、`graphNavigation`、`claimVerification`、`observationRecords` 等再独立控制。字幕和 ASR 用文字时间区间，精确视频帧用整数 PTS；ROI 必须声明原生或分析坐标以及实际框。 [工具与配置](../video_observer_offline060/docs/INTEGRATION.md) · [运行示例](../video_observer_offline060/docs/V060.md) · [0.6.0 真实核验](../plugin_offline/REMAINING_AUDIT.md)

## D1–D6 的真实实现

| 理由 | 实际计算 | 和其他理由的关系 |
|---|---|---|
| D1 局部信息 | 注册邻域的中值背景残差及组件 | 与 D3/D5 可共享根，组件形状及图质量有适用门 |
| D2 局部状态差 | 双向相邻注册灰度差、亮度诊断、局部残余 | 注册不适用时自身不能确认，其他维提名独立保留 |
| D3 局部关系 | 组件与附近可复验边的图像关系 | 正式提名的 D3 不是图2边数或物理接触 |
| D4 视角线索 | 相位/注册视图偏移和原引擎差异 | 局部或相机解释竞争 |
| D5 歧义 | 可见不连续/无注册的广域变化 | 待复查，不等于已证明遮挡或切换 |
| D6 时间覆盖 | 实际分析窗端点和覆盖锚 | 导航保底，和看图精度、权重及累计配额无耦合 |

源码在发布提名末尾按 `disabledDimensions` 置空指定层，因此独立指提名发布与结果保留。实际可共享中间计算和源证据。 `select.display` 的历史等量图分配仍存在于研究供应代码，正式 `index_video.py` 调用 `merge` 后建目录，并未调用 `display`。本轮保留阶段四完整框和角色专项指标，局部测量、独立观察理由、事件端点分别报告。 [提名与末尾开关](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) · [同源合并](../video_observer_offline060/vendor/P2_24/if16_research/select.py) · [六维历史实测](../plugin_offline/dimension-isolation.json)

## 实测成熟度和版本

- **正式。** Windows 安装、独立 MCP、续扫、换源、检测依赖及实际 DSH 回源有收据。SDK 上 `visual_compare` 在阶段四真实 DSH 某次仍发生非无损 JSON；研究 r5.1 的封套修复和正式版本分开。不能用宿主脚本通过覆盖该原生失败。 [正式验收](../plugin_offline/run_manifest.json) · [原生失败](../partial_modules_stage4/native/result.json) · [研究修复](../dacf_round5/ROUND5_REPORT.md)
- **独立且定向通过。** DACF 区间计划、AMR 查询、动态细化和 R6 持久化均有实际结果。R5.1 后的研究入口在授权单源上工作，不能据此声称正式版新增 AMR。R7 定向操作有真实 DSH；R4 A2 曾主动查树，后续 R5–R7 小样本自主场未见调用，历史阶段与传输状态不同。 [过渡实测与层级边界](TRANSITION_STATUS.md) · [Round 7 报告](../dacf_round7/ROUND7_REPORT.md)
- **本轮隔离。** 只读回归与人工复核场景上下文均在独立目录。实际重跑不以场景结果改写粗池、首次提名、源图权限、S0/S1、角色模式或正式缓存。没有新发版、永久跟踪、自动判定物理场景，也未开启新的自动 AMR 补采。 [依赖图](DEPENDENCY_MAP.md) · [场景研究](SCENE_SCOPE_REPORT.md)
