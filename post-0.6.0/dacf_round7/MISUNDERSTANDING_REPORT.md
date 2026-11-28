# 原说明理解偏差与修订依据

下表依据未经改写的九场独立原生回答和所冻结的真实实现。引号内保留模型原表达。观察者获得的是现有工具说明，可以主动查帮助，未取得内部报告或评价参考。对总体涵义的分析与单个工具的错误分开。

| 原始表达 | 具体偏差及真实能力 | 可观察的说明问题与修订 |
|---|---|---|
| “a refined node or crop is derived, not a newly watched original” | `amr_refine` 会交付已选的源帧，另有可选派生裁切，并持久化新分支。这份回答清楚地区分派生类型，但未充分说出实际原图交付。不能据一句话确定模型否认附图。后继模型消息须另看收据。 | 原描述把比较、ROI 和树结构放在一起。将原图、裁切、计算、节点四类返回显式分开。 |
| “amr_query the range with detail=node or wave.” | 无 `node_id` 时为范围列表，`detail=wave/proof/links` 不进入单节点分支。 | 同一 schema 同时提供范围和节点字段。参数说明标出互相依赖，例子展示两次调用的 ID 传递。 |
| “a frame is tagged by one dimension” | 一个样本可以得到多个独立提名。第一轮平行提名与后置范围分析不同。 | 加入最短架构说明及目录 description，明确多个维度可以指向同一个真实采样。 |
| “The change tree links P2-17 triggers, brackets, node IDs and abstentions” | 现场同时有 P2-17 触发重查和 Round 6 的双锚点计划。共同服务可以互查，但编号、测量和节点不互换。 | 对比 `change_triggers → change_recheck` 与 `amr_query → amr_refine`，分别说清返回及适用情形。 |
| “The original video is ground truth.” | 原片能核对像素、时标、来源及可见现象。身份连续性、遮挡内容和因果依然可能无法判定。该回答后文有保留，故记作措辞可能误导。 | 总览将源样本称作可见事实的主要证据，明确保留未知。 |
| “pass the same result_ref and trigger_id into change_recheck” | 这条组合能运作，但触发重查会执行新计算；只取旧计算字段应使用 `evidence_detail`。 | 对调用前的手上证据、计算是否重跑、输出消费加明确说明。 |
| “the tool reports 2D compatibility, never identity” | 这是正确边界。同一工具的发散场景也知道背景驱动拟合的风险，应保留已有表达。 | 不扩大提示长度来重教已掌握内容。保留已有 A/B 恢复文案。 |
| “not a prescribed target” 一类的覆盖解释 | 模型知道收到图不等于看懂，也在已取得清晰可引用原图的匹配题合理停止。 | 保留自主停止说明，增加可以跳过的实例而不设调用优先级。 |

早期匹配答复还有显式非法类型、手写变量值和一份带未加引号占位符的 JSON。原稿保留。仅对独立评分另建语法恢复副本，运行时未替观察者改参。占位符对应的真实数据流和参数合法性单独评估。

我方冻结能力草案中写了 `change_recheck` 可能附图，以及错误的结果 ID 前缀备选。核查 `integration.js` 和 `proof.js` 后追加事实勘误，所有比较评分统一使用同一份勘误。首次独立评阅仍作为审计历史。工具认知偏差只能和可见说明/接口进行对照，模型内部原因未知。 [勘误](reference_errata.json) · [九场原答索引](baseline/assignment.json)

另有一场隐去条件的独立复核，确认原版用范围列表直接取节点波形属于真实参数依赖错误。该评阅将原版 `amr_refine` 说法判为可接受的派生物说明。我方按完整回答登记“未充分交待原图交付”，保留这个分歧。它还标记原版 `change_recheck` 摘录未写无图，但完整回答的 contrast 字段明写 “no frames”，故依据全答更正。独立评分与人工复核各有证据范围，均留原结果。 [匿名评阅](adjudication/masked/result.json) · [揭盲索引](adjudication/mapping.json)
