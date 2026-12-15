# 阶段 15 · CR-01 研究归档

这里把**研究测试工具和它们的生成数据**归到同一目录。EvidenWeft 的发行源码、正式运行入口和研究依赖的固定历史版本保持在原仓。旧 Release、原文件和 Git 历史不变。

| 内容 | 入口 |
|---|---|
| 留出组复验指标 | [results/holdout-aggregate.json](results/holdout-aggregate.json) |
| 冻结测试工具 | 本目录的生成器、研究运行脚本、评分器、导出工具、测试及协议锁 |
| 来源与许可 | [PROVENANCE.json](PROVENANCE.json) · [Apache 2.0](LICENSE) |
| 原研究文档 | [阶段报告](https://github.com/AporiFell/EvidenWeft/blob/fb94fb0047e40420102c82f4ed447027de5c3df6/research/cloud-cr01/STAGE15_REPORT.md) · [原复跑说明](https://github.com/AporiFell/EvidenWeft/blob/fb94fb0047e40420102c82f4ed447027de5c3df6/research/cloud-cr01/README.md) |

**数据边界。** 此处的 JSON 是 38 段独立合成留出测试的汇总子集，不是原始 `summary.json` 的副本，不含逐案例账本、图像、原片或私有标注。协议锁只描述合成模板、版本和评估标准。没有导入正式运行时、原始模型记录或其他研究阶段的数据。

**复现边界。** 工具按固定提交原样保存；`prepare.sh` 仍假定当前 Git 目录是 EvidenWeft，`reproduce.sh` 不是 EWA 独立复跑入口。单独核对协议和合成夹具可从这里运行；完整实验仍按原复跑说明，在固定的 EW 与 VisuReach 检出中运行。后续在独立检出中验证 CR‑02 与 CR‑03 的依赖之前，不从 EW 删除任何工具。

迁移校验：逐个比对 18 个冻结文件的 Git blob；协议锁验证通过，4 个合成夹具测试通过（Python 3.12、FFmpeg 7.1.5）。未重跑完整阶段实验。
