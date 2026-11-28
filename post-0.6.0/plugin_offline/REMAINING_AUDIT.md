# VisuReach 离线剩余功能审计

规格来自原架构第 3–11、16–22 章。基线为 0.5.0 的冻结包、离线收据和逐轮报告。历史实现追到 IF16–17 及 P2‑15、16、17、23、24 的实际入口；后续插件比较以 0.4.0 和 0.5.0 安装版为准。下表的「运行」表示走到使用方并产出数据，「部分」表示能运行但只实现规格的一部分。「研究」表示已有实测或原型，当前插件仍没有相应的可靠能力。

[架构规格](</<local-user>/Desktop/视觉插件/文档/视频观察插件-架构与功能说明.md>) · [0.5.0 工程与整机](../plugin_v050/V050_REPORT.md) · [0.5.0 观察复核](../plugin_v050/OBSERVATION_REVIEW.md) · [0.5.0 冻结](../plugin_v060/baseline_lock.json)

## M0–M9 与数据契约

| 项目 | 0.5.0 实际执行路径与依赖 | 0.6.0 验收及剩余问题 |
|---|---|---|
| M0 导入、采样、PTS、坐标 | **运行。** `index.js:indexVideo → python/index_video.py → resumable.scan`，FFprobe 读源帧序号/PTS，FFmpeg 解码，默认 5 FPS。目录保存分析与原图的坐标契约。 | 12.mp4 的 92 个采样 PTS 在六次维度关闭试验中一致。DSH 原图与源 PTS/time_base 独立核验。VFR 输入仍需扩大实片验收。 |
| M0 任意合法时间回源、重复取图与未知 | **运行。** `sourceTimeline → delivery_request/source_resample → nativeBatch/verifiedSeek → attachPng`。图区分冻库、池内未提名及粗池外，收据区分重读。间隔覆盖仅为导航。 | 修复 `delivery_request` 台账舍入秒数造成的窄时窗漏查。72 秒片晚段四张与独立 RGB 解码一致。长期缓存淘汰和跨主机共享待验。 |
| M0 暂停、续扫、断点恢复和源变更 | **运行。** `resumable.py` 窗口检查点，按源 SHA、粗采参数、禁用维度和是否保留分析栅格分缓存。源变更时旧目录显示旧 SHA，拒绝错版图像。 | 实际杀掉进程后复用一个窗口并完成三个，掉电和分布式恢复尚未经验证。全长 FFprobe 时标和部分恢复前扫仍有成本。 |
| M1 局部对应与完整内点 | **运行。** `visual_compare → evidence.inspect_pair → vendor/p14...sift_pair`，可用 `evidence_detail` 查所有内点；工作目录清除后计算持久化。 | 回归测量实际内点总数与详情计数。完整描述子和全部被拒匹配并非每次都附在收据。 |
| M1 灰差、色差、边缘、质量、配准、光度 | **运行。** `evidence.py` 的 SIFT、相位、HSV、亮度与边缘各自产出；`local_observation.py` 用 ROI、排除上下文和留出拟合测局部差。 | 返回明确的灰阶和分析像素统计单位。低纹理、模糊、重叠不足仍需各通道分别解释。多参考的 HSV 模板和各通道诊断未形成统一全片身份分数。 |
| M2 局部对象候选、重现、多个原型与替换冲突 | **部分。** `object_candidate` 保存原图锚定的 ROI 及角色。六类字段由同一源帧、ROI、候选键派生，分别充当可查询别名。比较和状态可使用别名。 | 候选→局部比较→状态→联合检索真实贯通。别名和候选组是记录关系。没有自动全片物理身份轨迹、也没有跨别名认定实例相同。 |
| M2 全片匹配、核心资格、三态与出现段 | **部分＋研究。** `appearance_search → research_bridge` 做锚点到冻库直接 SIFT；身份历史在 `v06/v07/v08`、IF‑13/14。 | 可用于重现调查，固定背景可支配全帧匹配。逐帧归属、核心代表资格、独立负证据、遮挡内连续性和可靠出现段仍无通用插件实现。无匹配保留 unknown。 |
| M3 背景/对象假设、跨视角对应 | **部分。** `compare_object_views → local_observation.fit/pair` 分目标与排除区独立做拟合与留出误差；`visual_compare` 可提供另一测量。 | 具名参照和真的原图样本已跑。局部平面匹配受视角、光度、深度和漂移影响。无可用的物理位姿、跨界时刻 Y 或 3D 地图。 |
| M4 差异与 A/B/XB/XD | **部分。** `compare_object_views → abMarkers` 提供可比较 ROI 与样本时序。XB 为连续样本独占 B 支持的括号；XD 是 A 有支持且局部有待解释差异的线索。 | 加了重复 A/B 的结构化恢复，直连目标 ROI 和排除背景数据。五类残差的全画布分类、校准根完全独立的复验和物理 Y 待研究。当前留出为像素对应点留出，不能代替跨源帧独立验证。 |
| M4 变化触发与重查 | **运行。** 冻库 D2–D5 的证据进入 `p217_runtime.make_candidates`，`change_recheck → feedback` 对真正回读窗口计算。 | 引用计算能按实际源采样 PTS 找回。P2‑17 的目标驱动自动路线未整体迁入。命中与弃权都是导航信息，不断定事件。 |
| M5 状态、关系链与未知 | **部分。** `state_chain` 需要同 PTS 原图收据，记录候选、关系、采样状态、依赖及间隙。图2的节点与边独立于语义。 | 本轮证实关系计算可参与状态，状态能按候选/根查，也能从旧修订反查。真实状态仍需 Agent/人检查，不做自动连续插值或接触结论。 |
| M6 证据 SCOPE、同源、反证、修订 | **运行/部分。** `proof.js` 保存带 SHA 的原始计算。同源原图/裁切由父链辨别。M9 可追加反证和修订。历史 M0–M9 注册表的统一命题级仲裁未成插件主路径。 | 原图、裁切、已解码计算帧统一使用源帧根。字幕与 ASR 使用文字时间区间。旧修订和依赖状态可查，自动纠错只限来源、时序、类型等机械条件。通用语义裁决仍待研究。 |
| M7 六维、关键帧库与共享根 | **运行。** `resumable.scan → vendor/if16_research/nominate → merge → if17_research.catalog.build_catalog`。同一 PTS 合并条目，保留各维提名和根。 | 6 次真实单维关闭均逐条比对其余提名。能设每次分页与操作者选择的粗采配置，目录不靠固定总图量。是否提高任务相关观察另行评估。 |
| M7 跨帧互补、包含与过度去重 | **部分＋研究。** P2‑23 `delivery.route` 与 P2‑24 `offline.stage` 有同池研究，0.5.0 未把策略接成自动发送。 | 手动指定两 PTS 可比较独立提名、根和保存过的图1/图2，保留所有时间和原图访问。语义包含分级、跨时互补对于目标的贡献、是否该自动推荐仍无结论。 |
| M7 图1和图2 | **运行/部分。** `relation_figure2 → research_bridge → p223_runtime.node_bundle/figure2/figure1`。冻库用提名和分析栅格。增量用确认过的原图、短窗口 D1–D6 和可选用户 ROI。图2只在图1的 R 端补充投影结构。 | 冻库真实 4 节点 2 边，目录外原 PTS 12800 真实 2 节点 1 边。均可按计算结果检索。未算过的 PTS 无该计算，图2的边界是图像投影。 |
| M8 库查询、图导航与波形 | **部分。** `catalog_search/evidence_search` 消费目录；`evidence_graph/evidence_routes` 使用直接比较、同根邻居及时间邻居。波形 `navigation.py` 的 I/S 来自目录区域和 D3 结构，S 不是 P2‑23 的图2边数 R。 | 库外图、原/派生收据、候选、状态、修订和文字线索已建立查询路径。研究中的全片图2 R 曲线和 P2‑16 目标排序/计划仍未迁入，保留各自收据作对照。 |
| M8 范围/候选/实际交付分离 | **运行。** 目录/波形无图，`delivery_request/source_resample` 回源才送图，`observation_coverage` 区分名义采样与实际接收，分页只控制每次返回。 | 实际 DSH 自定 11 次回源。未引入观看频率、累计图量上限或固定流程。离线原生会话只运行一次，公平均匀对照待新协议。 |
| M8 OCR、ASR、字幕、CLIP、外部计算 | **运行/依赖可选。** `evidence.py` 的真实 OCR、FFmpeg/Whisper、字幕提取、CLIP ONNX，`external_source` 仅声明来源。 | 安装版指南和回归验收了通道。字幕文字时间可以追到观察，保持和视觉 PTS 分开。CLIP 只查已分析目录，尚无任意增量 ROI 的全局语义索引。 |
| M9 观察记忆、反证、最终引用 | **运行/部分。** `observation_record/dispute/review → journal.js`，提供逐源、逐会话恢复、并发校验及追加旧版本；通过 `claim_verify` 重解码。 | 新增裁切父图核验、按各类型时间筛选、状态反查及历史冲突索引。原生 DSH 自主调用了图2、回查和指南，没有自主调用观察修订链。正确引用仍可能伴随错误描述。 |
| M9 独立视觉与文字传承模式 | **研究。** 历史单图/分轮模式入口仍可回放；正式离线使用同会话原生图、声明可选。 | 未提供默认独立视觉会话调度或自动文字继承。下一阶段可分离实验；观察者自选记录和组合。 |
| 产品、安装、故障 | **运行/部分。** npm 安装，独立 MCP，`viewer.js` 本机时间轴，选中裁切可查父链，活跃台账可恢复。 | 0.6.0 Windows 原生 DSH SDK、stdio 和隔离 Electron 44.7 均验证。当前桌面默认配置未切换。界面内嵌时间轴、非 Windows 离线验收尚未完成。 |

[安装版实测](links-5vaPwz/result.json) · [六维独立验收](dimension-isolation.json) · [续扫、换源与回源](offline-acceptance-35ifvh_m/result.json) · [DSH 清单](native-i3ykv0ou/result.json)

## D1–D6 逐项验收

12.mp4 的原始扫描为 92 图、83 个不同候选、276 条提名。下表的「其余一致」对比完整提名记录和源帧根，包含角色、原始比较引用与适用区域。

| 维度与真实计算 | 基线提名 | 关闭本维后其余一致 | 限制 |
|---|---:|---:|---|
| D1 注册邻域中值残差的局部组件，`object_observations` | 72 | 204 | 会受曝光、透视和配准影响，区域未附实体语义。 |
| D2 相邻可比较视图的注册灰度差，双向提名，`pair_observations` | 76 | 200 | 比较条件失败会少报，未报告不表示未变化。 |
| D3 组件与邻近可重复边的图像位置关系，`object_observations` | 64 | 212 | 与 D1 可共用根，不能当作独立物理证据。该维不是图2的边数。 |
| D4 支持的二维视图偏移，`pair_observations` | 53 | 223 | 镜头、视差、对象运动或编辑仍可能竞争。 |
| D5 可见间断/无法注册的广域差，`object_observations/pair_observations` | 3 | 273 | 区域未检出或证据不足的提示。当前并未穷举其他语义冲突。 |
| D6 当前分析窗端点及时间覆盖锚，`nominate` | 8 | 268 | 默认按窗设置若干导航锚。观看、回源和全库容量保持独立。 |

禁用维度是提名发布侧的独立开关，D1/D3/D5 可以复用中间测量，同源结果仍算依赖。研究中的旧卷积、双极权重、跨维否决、历史硬门、固定观察速率和累计图量限制没有进入离线运行链。

## 工具覆盖与可执行示例

安装版验收实际调用 32 个离线工具。导入与角色由 `video_open/observation_goal` 验证；候选和导航由 `catalog_search/wave_query/observation_coverage/evidence_search/evidence_graph/evidence_routes/change_search/change_triggers/change_recheck/appearance_search` 验证；原图与取证由 `delivery_request/source_resample/evidence_list/evidence_crop/relation_figure2/visual_compare/object_candidate/compare_object_views` 验证；文字由 `frame_ocr/video_text_search/semantic_search` 验证；引用和记忆由 `evidence_detail/evidence_reference/external_source/state_chain/observation_record/observation_dispute/observation_review/claim_verify` 验证；`observer_guide` 提供入口、示例、恢复方法和按需组合指南。 

故意触发过错误参照、错误裁切父 ID、跨源查询、过期修订、同根组和源版本变化。32 个示例的通过表示工具可执行，Agent 是否自主找到组合要看原生会话。

[32 个实调例子](../plugin_v050/guide-acceptance-JOWcIw/result.json) · [安装版回归](../plugin_next/acceptance-UAGlTv/result.json) · [新示例和恢复](../video_observer_offline060/docs/V060.md)
