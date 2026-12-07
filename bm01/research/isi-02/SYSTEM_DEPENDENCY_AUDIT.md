# ISI-02 · 完整系统计算与证据依赖

研究对象为完整 VisuReach C。冻结基线是 Checkpoint 03，复核入口是 [ISI-01 状态](../isi-01/RESEARCH_STATE.json)。本阶段运行真实静态 MCP 工具和离线解码。源时钟、原图交付、领域测量、作用域查询、证据台账及回查在同一会话中连通。

## T08 全片的现有工作与必要工作

| 调用 | 消费的直接依赖 | 首次重放观察 |
|---|---|---|
| `video_open` | SHA、容器信息及真实 PTS，建立可直接回源的帧地址。 | 观察计算为 uncomputed。 |
| `change_search` | 实际请求 D2/D3/D4/D5、全片时钟八个支撑窗；共用 RGB24、前景邻域、相邻运动及单维提名。 | 冻结与改动臂均首次解码 2,400 帧并计算 32 个维度窗。改动臂同时记录 8 个前景和 8 个运动中间结果。 |
| `change_triggers` | 复用 D2–D5，另需 D1/D6、完整目录地址、全局缺端点诊断、真实比较端点。冻结实现准备全部目录 PNG，再做 P2-17 配对和序列化。 | 仍计算 16 个维度窗。D1 消费已存在的前景，D6 用时钟。在改动臂读取 8 个前景记录。全片结果实际引用全部 2,400 张 PNG，延迟物化最终同样写出 2,400 张。 |
| `amr_scope` | 可选 DACF 需要其实际载体与全局支持。节点先要合法 PTS、有效坐标与正序边界。 | 冻结轨迹中无效首个 AMR 先编排六维目录；试验分支把参数过滤提前。 |
| 原图及回查 | `delivery_request`、重采样与 `claim_verify` 从真实源地址读取原图。触发回查使用已保存触发器中的确切端点和新请求帧。 | 原图路径可独立执行。触发器分析 PNG 与原图有各自的记录，前者不替代原图。 |

请求缓存以整个需求计划区分取回的目录及返回形状。实际共享栅格按源、运行时与格式复用，提名按完整支撑窗和单维保存。准备另一个请求常读新目录、重新投影与输出。全局支持仍由异同帧证据决定，可以推迟到实际输出所需的配对测量。狭窄区间无原帧时，全局目录中仍可能有重叠的两侧端点。[宿主需求](https://github.com/AporiFell/dsh-visureach/blob/cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a/video_observer_offline060/integration.js#L94) · [请求键](https://github.com/AporiFell/dsh-visureach/blob/cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a/video_observer_offline060/demand.js#L39) · [窗与物化](https://github.com/AporiFell/EvidenWeft/blob/dc61f595626f8285dc757536d4e5f46039d4b161/evidenweft_runtime/indexing.py#L749)

## T12 增量依赖

历史序列先执行 D2 查询，然后分别调用 D4、D5、D1 和 D3。栅格解码只发生在首个需要像素的请求。D2/D4/D5 的相邻帧测量共用 motion，D1/D3/D5 的前景描述来自 `foreground`；各维度保留自己的提名阈值和输出。一次 Python 工作进程只覆盖一次桥接请求，同一进程内的共享无法跨越 T12 的这些独立工具调用。重用点设在已算过的前景描述和相邻运动指标，原始图像、注册模型、D1 阈值、D5 gap 决策、D3 edge、关系计算和独立分页继续走相同路径。

本轮实验记录的是已结构化的前景描述及其配准/局部残差生成结果；若保存稠密残差图，内存、读写和恢复成本会上升，候选合同也不需要这些中间数组。全局与局部守护 ROI 的前景合同不同，复用开关仅覆盖全局代码路径。包内容、源摘要、栅格格式、精确时钟、支撑窗和配置共同限定重用。[冻结提名依赖](https://github.com/AporiFell/dsh-visureach/blob/cf8d10e6d72f691f7bfb0802ac5de8922e2ddf3a/video_observer_offline060/vendor/P2_24/if16_research/nominate.py#L187) · [冻结目录构建](https://github.com/AporiFell/EvidenWeft/blob/dc61f595626f8285dc757536d4e5f46039d4b161/evidenweft_runtime/indexing.py#L778)

## 证据与故障范围

- 候选具有源 SHA、PTS、time base、根和框。合法原图地址不等于该图曾交付，只有实际附件事件赋予原图证据 ID。原生 PNG 和传输 PNG 的哈希可因剥离非图像块而不同，候选反查展示这两种收据。原图重新解码以原生 PNG 哈希验证，MCP 附件块以附件 SHA 验证。
- 触发器只在真的需要其配对或回查时解码相应分析 PNG。若这些地址之外的缓存损坏，可返回当前完整结果；全域查询和需读取受损地址的局部查询应暴露错误或按相同源和绑定重新物化。损坏与缺席分别记录，保留出处。现有 PAK 检查读取长度和索引结构，未提供逐帧内容校验。
- 冻结 fallback 触发器在静态片有已盖章的原始端点 ID，未保留常规候选的 `a_id/c_id`。非空回查因查找别名报错。合同试验分支使用已有端点戳，保留现有测量与未知判定。
- 导航由调用者选择。反向候选次序、AMR 端点、已交付标记和现有关系与 A/B 工具可形成可执行闭环。关系候选仍是二维测量，物理同一性与因果仍需独立证据。

[覆盖与证据状态验证](results/contract_controls.json) · [投影对照](results/projection_controls.json)
