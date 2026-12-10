# EvidenWeft Archive

**[Read the full benchmark / 阅读完整基准报告](BENCHMARK.md)** · [Historical archive index / 历史归档索引](INDEX.md)

EvidenWeft 的实验记录按用途打包为 GitHub Release 附件。通过 [分类索引](INDEX.md) 查找报告、评测、失败、去标识观察记录和来源清单。每包附数据版权说明和 SHA-256 清单。

算法代码和运行配置见 [EvidenWeft](https://github.com/AporiFell/EvidenWeft)。插件代码见 [VisuReach](https://github.com/AporiFell/dsh-visureach)。维护过程见 [AGENTS.md](AGENTS.md) 和 [归档说明](WORKFLOW.md)。

## Research entry point / 研究入口

This archive preserves experimental results, protocol locks, failure cases and reproducibility tooling for agent-driven video observation. The algorithm and installable plugin are maintained in their respective repositories. Historical release bundles remain available through the index above.

### BM02: Autonomous Video Observation Benchmark (Preview 02)

- [Full report at repository root](BENCHMARK.md) · [Frozen BM02 Preview 02](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK.md): frozen report, protocol, results, limitations and reproduction command.
- [Pareto diagnostics](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/PARETO_DIAGNOSTICS.json): machine-readable run-level coordinates and diagnostic fronts.
- [Frozen source tree](https://github.com/AporiFell/EvidenWeft-Archive/tree/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02): benchmark source and archived results.

The preview includes 63 formal observations (7 frozen tasks, 4 video sources, 3 complete products). VisuReach CP04 reached full recorded fact coverage and semantic CZ in 21/21 runs, with 19/21 also free of observed tool errors. This is a complete-system benchmark, not a standalone VLM leaderboard or an isolated algorithm comparison. The preview covers 63/117 planned runs; real-footage coverage is one short clip. The report preserves negative results, scoring caveats and cost/time trade-offs.

To reproduce the report from the frozen source tree, run `node bm02/benchmark/tools/bm02_publish.mjs` from the repository root at the linked commit. This rebuilds the publication from archived data without model calls; it does not reproduce the original model observations. Private source footage is not implied to be publicly redistributable.
