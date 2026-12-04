# 研究数据与测试工具

EWA 收录实验执行的结构化产出（脱敏汇总、回归校验），以及生成、运行或评估该实验的专用测试工具。每阶段把工具、配置、来源清单和 `results/` 留在同一目录，能从一处查到数据的来源及复跑条件。完整跨仓库清单见 [RESEARCH_INVENTORY.md](../RESEARCH_INVENTORY.md)；正式运行和通用算法依赖保留在 `EvidenWeft`、`dsh-visureach` 与 `PrediLoom` 各自仓库。

| 阶段 | 工具与数据 | 范围 |
|---|---|---|
| 阶段 15 · CR-01 | [归档目录](cloud-cr01/) · [留出指标](cloud-cr01/results/holdout-aggregate.json) | 冻结的实验工具与 38 段合成留出组汇总。 |
| 阶段 16 · CR-02 | [归档目录](cloud-cr02/) · [队列汇总](cloud-cr02/results/holdout-aggregate.json) | 冻结的运动分组/参照测试工具与脱敏队列指标。 |
| 阶段 17 · CR-03 | [归档目录](cloud-cr03/) · [演化汇总](cloud-cr03/results/holdout-aggregate.json) | 冻结的离散演化实验工具与队列汇总。 |
| 阶段 18 | [归档目录](stage18/) · [来源清单](stage18/PROVENANCE.json) | Stage 18 统一离线候选评估、审查与生成脚本归档。 |
| 阶段 19 | [归档目录](stage19/) · [来源清单](stage19/PROVENANCE.json) | Stage 19 原生观察账本与附件审计工具归档。 |
| 阶段 20 · CR-04 | [归档目录](cloud-cr04/) · [反事实汇总](cloud-cr04/results/holdout-aggregate.json) | DACF/AMR 与能力发现归档工具及脱敏汇总。 |
| 阶段 21 · CR-05 | [归档目录](cloud-cr05/) · [历史汇总](cloud-cr05/results/holdout-aggregate.json) | 只读证据视图与等成本对照归档工具及汇总。 |
| 阶段 22 · CR-06 | [归档目录](cloud-cr06/) · [示例输出](cloud-cr06/results/holdout-aggregate.json) | 跨维再采样、强 Kleene 权重与需求表测试工具归档。 |
| 阶段 23 · CR-07 | [归档目录](cloud-cr07/) · [汇总](cloud-cr07/results/holdout-aggregate.json) · [回归](cloud-cr07/results/regression.json) | 同源对照、渐进披露测试工具与冷复跑回归台账。 |

先在 EWA 验证归档副本，再核对下游依赖。只有在历史引用及复跑路径都有可用替代后，才从 EW 的活跃分支移出对应文件。旧标签和已发布附件不覆盖。原片、私有输入、见证 PNG 帧图、逐案例 `.json.gz`/`.csv`、原始模型记录及未审核明细不因迁移而公开。
