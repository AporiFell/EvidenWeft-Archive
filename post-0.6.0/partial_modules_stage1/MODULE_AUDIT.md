# M2–M6 实际模块审计

本审计对照实际 0.6.0 安装源码、通过格式修复的 Round 5 研究包、Round 6 的持久化及 Round 7 工具操作收据。历史架构中的 M0–M9 注册表来自研究实现。正式插件主要通过 JS 注册工具、按源绑定和 Python worker 执行相应计算。发布、可以调用、完成真实操作、自主选择、最终理解分别登记。 [安装验收](../plugin_offline/V060_REPORT.md) · [Round 7 工程](../dacf_round7/EXECUTION_REPORT.md)

| 模块和功能 | 已实际实现与下游 | 仅契约、研究原型或未验证 | 阶段一验收 |
|---|---|---|---|
| M2 对象视图、原型、身份名字 | `object_candidate` 需要同 PTS 的实收原图。`candidate_id`、多个原型和重现/替换/冲突角色可查。`observation_id`、`appearance_id`、`slot_id`、`context_id`、`instance_candidate_id`、`track_id` 由同一视图键派生，局部比较与状态链按这些别名消费。 | 六类名字当前并未各自完成独立身份计算。`track_id` 不能证明跨帧轨迹。`appearance_search` 从锚点做全图/粗池二维匹配，背景可支配。IF-05、IF-13/14 与 v06–v08 有局部支持、图和候选诊断，历史身份组不能迁作物理实例。 | 透明拆开局部支持和背景、真实同现排斥、多个出现段与未验证遮挡。冻结参照，真实留出时间点留作复核，不自动晋升。 |
| M3 局部几何、视点与环境约束 | `compare_object_views` 调 `local_observation.pair/fit`，目标与排除区各做双向匹配和不同集合拟合。实际保存特征内点、留出、重投影及适用性。`visual_compare` 另存全图 2D 比较。 | IF-13 的三角链和局部图有研究记录。正式拟合的留出是对应点留出。它并未独立验证整个新时段，也不产真实相机/物体位姿或三维。 | 复用局部 fit。多个对象、遮挡/背景污染时另外标适用域。比较实测环境坐标与原图坐标，分开记录。 |
| M4 前后对照、残余和回查 | 固定 `reference_a` / `reference_b` 与测试样本分别进入已有比较，`abMarkers` 给出 XB/XD 诊断。ROI 与背景残差、8 位亮度 MAD、像素重投影误差各有单位。P2-17 触发/重查给真实采样的计算，图像可独立回源。 | 竞争残余分类只有适用域内的局部证据。亮度、视点、画质与真实状态均可能参与。已测括号不推出物理状态跨越时刻 Y。 | 保留背景支撑、ROI 对应与差异独立。若没有可比较对象区域，在状态和差异输出中保留未知。 |
| M5 关系及状态 | `relation_figure2 → research_bridge → p223_runtime` 产图1和二维投影图2，可按已交付库外源帧建立增量。`state_chain` 把时点、原图、候选/关系、修订依赖和中间未知显式保存。`evidence_routes` 联合查询已有各层。 | 图2每时点的投影边与手工录入状态不构成稳定跨帧关系轴。历史 P2-23 全片 R 曲线和收据角色时间线仅为研究。通用关系去噪、接触、遮挡内连续性未知。 | 用原图 ROI 与参照类型建立离散关系序列，显示首次确认、采样差、再观察和间隙。适用时复用图2图构造，不把投影直接宣称为真实距离/接触。 |
| M6 证据判定和反证 | `proof.js` 持久化带 SHA 的计算，`evidence_reference` 显示父链，`claim_verify` 重新解码原图或父图。`observation_review` 检查修订依赖、旧版本、同源和声明的适用范围。`evidence_routes` 可回源。 | 算过某值与语义为真分开。部件身份判定的独立反证、候选晋升传播、可靠全自动裁决仍待研究。 | 计算根和源根分开，多个 ROI/通道共用父图视为依赖。各证据通道保留其适用性与竞争解释，无统一得分否决门。 |

源码入口 [对象/状态/复核](../video_observer_offline060/observation_tools.js) · [图2与重查](../video_observer_offline060/integration.js) · [局部测量](../video_observer_offline060/python/local_observation.py) · [投影关系](../video_observer_offline060/python/p223_runtime.py) · [引用](../video_observer_offline060/proof.js) · [联合查询](../video_observer_offline060/navigation_links.js)

## 研究与实测边界

- DACF 第一、二轮验证独立调查区间和原片补证。第三轮构建变化空间与可回溯的细化树，第四轮检验首提名稀疏性和 S0/S1 停点，第五轮独立包接通原图、ROI 和证据索引，第六轮持久化与修复关联渲染。旧 D1–D6 和原片访问保持各自的职责。 [Round 1](../dacf_research/DACF_REPORT.md) · [Round 2](../dacf_round2/ROUND2_REPORT.md) · [Round 3](../dacf_round3/ROUND3_REPORT.md) · [Round 4](../dacf_round4/ROUND4_REPORT.md) · [Round 5](../dacf_round5/ROUND5_REPORT.md) · [Round 6](../dacf_round6/ROUND6_REPORT.md)
- 正式 0.6.0 原生实测自主使用指南、波形、图2、比较和回源。对象、状态、联合索引的定向工程调用已经存在。独立 AMR 包能定向采样并把计算送入联合查询。Round 7 复述和操作的正结果不能替代同题最终理解。 [0.6.0 回归](../plugin_offline/links-5vaPwz/result.json) · [Round 7](../dacf_round7/ROUND7_REPORT.md)
- `evidence_graph` 接受目录帧 ID，返回目录直接比较和共享根邻居。查目录外原图、裁切、状态、已存文字时用 `evidence_routes`，确切父图用 `evidence_reference`。`source_resample` 的区间使用秒，`delivery_request` 的 PTS 使用实际整数源时标。几何结果须查看 ROI、重叠、留出、残差与不可比状态。

## 延续的常规验收

每项以后新增能力先登记真实入参、版本、已有计算与开销、输出支持范围、失败恢复；再用新会话做自主复述、原创场景、误用、合理不使用及真实实调。区分宿主执行、收到图、后继消息及主张。证据不足和已发现的误用各自保留。一次理解正确或一次自主调用均不能代表整机收益。
