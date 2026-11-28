# 模块依赖与失效范围

M0–M9 是职责坐标。正式进程按 JS 工具、Python worker、文件检查点和台账分工。以下两张图对应不同问题。 [实际架构索引](ARCHITECTURE_CURRENT.md)

## 实际执行图

```mermaid
flowchart LR
  Source["源视频 SHA 与时标"] --> Probe["M0 探测与分析窗"]
  Probe --> Cues["M1 / M3 / M4 共用测量"]
  Probe --> D6["D6 时间理由"]
  Cues --> D15["D1–D5 各自写理由"]
  D15 --> Merge["M7 按同 PTS 保留全部理由"]
  D6 --> Merge
  Merge --> Search["M8 冻库 / 波形 / P2-17"]
  Source --> Exact["M0 独立精确回源"]
  Search -. 可选导航 .-> Exact
  Exact --> R["原图收据与派生父链"]
  R --> Pair["M1–M4 新比较 / 候选原型"]
  R --> Graph["M5 图1/图2增量及原始测量"]
  Merge --> Graph
  Pair -. 可选解释 .-> Graph
  R --> Ledger["M6/M9 来源、观察与修订账本"]
  Graph --> Ledger
  Pair --> Ledger
  Ledger --> Routes["M8 联合查询"]
  Merge --> DACF["研究 DACF · 锁定首次提名"]
  Source --> DACF
  DACF --> AMR["研究 AMR · 已保存节点"]
  AMR -. 请求时复用 .-> Exact
  AMR --> Journal["研究持久化 / 联结查询"]
  DACF -. 待查导航 .-> Reviewed["阶段五人工复核与可选上下文"]
  R -. 直接视觉证据 .-> Reviewed
```

AMR 回调精确读会追加会话收据和研究节点。它没有反馈到首次提名。场景列有来源和版本；正式工具与本轮实际 M2 未消费这列。 [实际调用对照](host-verified/result.json) · [场景回放](local_replay/summary.json)

## 设计职责图

```mermaid
flowchart LR
  A["独立观察理由"] --> B["保留原候选和支持根"]
  B --> C["选择计算与排期"]
  D["场景出现段或指定问题"] -. 可选上下文 .-> C
  C --> E["局部身份等特定计算"]
  B --> F["独立区域与关系测量"]
  E -. 显式依赖 .-> G["条件关系与解释"]
  F --> G
  F --> H["原始测量可独立查询"]
  I["有作用域反证"] --> G
  J["原片访问"] --> F
```

## 边审计

“资格”指候选在某条路径中的可见性或可测资格。“排期”指是否触发身份工作。“适用”与“解释”用于区分算不出和语义主张。在下表没有列为失效的其他证据保持。

| 输入 → 下游 | 类型及实际消费 | 影响面 | 失败与更新范围 | 源码 |
|---|---|---|---|---|
| 源字节/时间基 → M0 粗池 | 必要，FFprobe 验证 PTS 单调，按窗 FFmpeg | 目录资格、全部同源量 | 错版源拒绝。源、FPS、cap、禁维、栅格差异另立目录 | [索引](../video_observer_offline060/index.js) · [检查点](../video_observer_offline060/python/resumable.py) |
| 源 + 合法 PTS + 目的 + 图像路线 → M0 原图 | 必要，窗口/精确帧读与附图；研究授权源另限文件 | 原图交付资格 | 拒绝实际越界、变源、无目的或图像能力；目录/波形停点对合法源读独立 | [交付主链](../video_observer_offline060/index.js) |
| M0 分析窗 → M1 局部测量 | 必要，邻域相位、灰度、质量及视差线索共用 | 测量适用 | 窗口读失败可从检查点恢复。粗池漏掉的短事件无法从旧栅格补算 | [扫描](../video_observer_offline060/python/resumable.py) |
| M1 注册、质量、残差 → D1 | 必要，对应邻域组件 | D1 资格 | 形状及质量门只影响局部路径；换栅格重算相应窗 | [提名](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) |
| M1 相邻对和光度 → D2 | 必要，注册有效的双向局部差 | D2 资格、适用 | 不可配准时 D2 不确认，D4/D5 仍可产出理由；比较源变时重算 | [提名](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) |
| M1 同一组件与边 → D3 | 必要，局部图像关系；与 D1 可同根 | D3 资格、投影解释 | 缺组件或边无该提名；关闭 D1 发布仍保留 D3 测量根 | [提名](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) |
| M1 注册偏移与原差异 → D4 | 必要或条件性支持 | D4 资格、导航 | 位移不等于物理相机；失败保留别的通道 | [提名](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) |
| M1 可见断续、无注册大差 → D5 | 可选歧义路径 | D5 资格、导航 | 不确定理由独立保存。此支路不可单独解释为编辑或物体消失 | [提名](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) |
| M0 窗时标 → D6 | 必要，窗端点/覆盖锚 | D6 资格 | 可单独关发布；无覆盖锚仍可直接回源 | [提名](../video_observer_offline060/vendor/P2_24/if16_research/nominate.py) |
| D1–D6 → M7 | 并列支持，按 PTS 合并，根分组 | 目录资格，保留各理由 | 禁维置空该理由，最后理由消失的 PTS 可退出目录；原片及其他提名保持 | [语义并集](../video_observer_offline060/vendor/P2_24/if16_research/select.py) |
| M7 → M8 波形/未观看/图导航 | 导航，候选内容与实际收据分开 | 建议与检索 | 无波形、无观看或旧缓存均不把真 PTS 变非法；只刷新对应索引 | [波形](../video_observer_offline060/python/navigation.py) · [联合查询](../video_observer_offline060/navigation_links.js) |
| 精确 ROI/原图、可选 M2 原型 → M3/M4 | 源框必要，候选 ID 可用显式框替代；背景受排除区、特征与留出限制 | 测量适用及条件解释 | 缺局部描述子或重叠分别留空；可运行其它通道；旧结果保留并版本化复查 | [局部拟合](../video_observer_offline060/python/local_observation.py) · [工具](../video_observer_offline060/observation_tools.js) |
| 显式固定参照与实测样本 → A/B/XB/XD | 必要输入，条件括号 | 比较适用、导航 | A/B 重复给恢复建议。参照变仅影响这组推导 | [参照比较](../video_observer_offline060/observation_tools.js) |
| D2–D5/分析栅格，P2-17 触发 → M4 重查 | 已存候选、回源密度和 PTS 是必要输入 | 计算范围、待查位置 | 触发没有确认事件。原片可另读；该路径和 DACF 不共享区间判决 | [P2-17 工具](../video_observer_offline060/integration.js) |
| M7 + 分析图或 M0 原图收据 → 图1/图2 | 冻库与增量两路。增量要同源原图及有效坐标；可选邻帧或 ROI | 测量适用 | 不支持投影边时保持原图与来源；增量不重写冻库 | [图工具](../video_observer_offline060/integration.js) · [投影计算](../video_observer_offline060/python/p223_runtime.py) |
| 原图收据 + M2 候选 → M5 状态 | 时间和引用必要；候选可作为查询/解释条件 | 依赖关系与解释 | 状态时间仍分离，不据空档插值；修订仅影响显式依赖 | [状态链](../video_observer_offline060/observation_tools.js) |
| M2 关联 → 原始关系/身份解释 | 阶段二/三条件消费。原始几何可不附身份根，局部连续解释必要时附 | 解释；身份轴可能缩短 | 关联弃权转条件性解释，不应改有效量；身份依赖的累计路线可断开 | [原始与派生](../partial_modules_stage3/run.py) · [阶段二作用域](../partial_modules_stage2/scoped.py) |
| 原图 → 裁切/计算引用 → M6/M9 | 父链必要，同源可追踪；OCR 等有独立类型和时间 | 证据归因 | 源/参数/父图变化要求另证，裁切不能提升独立根数 | [引用及核验](../video_observer_offline060/integration.js) · [存储](../video_observer_offline060/proof.js) |
| 反证或修订 → M6/M9 | 实际来源与依赖必要，未知不充当反证 | 已声明的派生解释和审阅 | 正式曾用 stale/dependency 查询，研究账本验撤销传播；原始量附旧引用保留 | [正式修订](../video_observer_offline060/observation_tools.js) · [研究账本](../partial_modules_stage2/ledger.py) |
| OCR/字幕/ASR/CLIP → M8 | 可选支持，依赖实际语言资产、文字轨/栅格 | 检索、解释边界 | 无依赖只缺该通道。文字时间区间不升格为同 PTS 图像证据 | [可选支路](../video_observer_offline060/integration.js) |
| M7 冻库 + 粗帧 → DACF R2 | 必要，种子、邻域原型、D2 根及各通道路径 | 二次调查区间资格 | 缺双侧或区分留 unknown。更新需要新计划，同轮不回写首次提名 | [R2 规则](../dacf_round2/regions.py) · [区间信号](../dacf_round2/investigate.py) |
| DACF + M0 → AMR | 计划范围是研究节点计算必要输入；实际细化按源 PTS 请求 | 节点和新计算适用 | 旧节点不被新节点覆盖。源或计划变影响该研究图的恢复，原片独立可读 | [研究入口](../dacf_round6/persistent.mjs) · [SQLite](../dacf_round6/journal.mjs) |
| S0/S1 → AMR 自动扫描 | S0 全片分母，S1 配对叶局部；实际工具返回停提示 | 自动工作排期 | 自动停止后用户/Agent 仍可查询和细化。根/会话子节点未评不得推断已停 | [S0/S1](../dacf_round4/ROUND4_REPORT.md) · [本轮实调](host-verified/result.json) |
| 环境配准与补偿 → 阶段三角色 | 旧 A3 隐含替换。原位框未获支持可能转 unknown 或省略 | 区域资格、身份排期 | 旧耦合实际丢 14 个标注目标；阶段四 P1 独立账本保留 | [代码](../partial_modules_stage3/observation.py) · [退步审计](CROSS_MODULE_REGRESSION.md) |
| 角色切换/候选共享 → 阶段四身份 | P1 全量送入时更易竞争。重叠同根与合格跨时竞争独立 | 排期及竞争，不改变原始根 | 固定身份输入控制住资格来源；不能用几何重叠推定同对象 | [角色政策](../partial_modules_stage4/regions.py) · [隔离](ISOLATION_TEST_REPORT.md) |
| 已复核过渡 + 下游候选 → 场景作用域 | 研究可选导航/调度注释，只接受同源双侧 | 上下文优先级 | 无足够证据退回原流程；不写 M7/P2-17/身份资格；无运行时场景拒绝 | [阶段五拼接规则](scopes.py) |

目前能看到的共享及反馈是正式图/重查对已交付原图的消费、台账追加、查询可见性变化和 AMR 子节点追加。不存在场景内提名反馈至首轮提名的实现。复核数据中的身份结论、原始量和角色资格不能共用一个布尔值。
