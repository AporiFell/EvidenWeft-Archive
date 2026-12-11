# EvidenWeft Archive

<img align="right" src="assets/brand/logo.svg" width="104" alt="EvidenWeft Archive logo" />

**Research evidence for autonomous, evidence-grounded video observation.**

[中文](README_zh.md) · [**Read the full benchmark**](BENCHMARK.md) · [Frozen source report](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK.md) · [Archive index](INDEX.md) · [Releases](https://github.com/AporiFell/EvidenWeft-Archive/releases)

This repository preserves experimental reports, frozen protocols, reproducibility tools, negative results and provenance records for the VisuReach research ecosystem. Software source is maintained in [VisuReach](https://github.com/AporiFell/dsh-visureach), [EvidenWeft](https://github.com/AporiFell/EvidenWeft), and [PrediLoom](https://github.com/AporiFell/PrediLoom).

## BM02 — Autonomous Video Observation Benchmark

**Preview 02 · 63 formal observations · 7 frozen tasks · 4 video sources · 3 complete products**

**Comparison baselines.** [dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) (P1, v0.8.3) is a native DSH plugin for scene-aware storyboard compression and targeted zoom; [watch-skill](https://github.com/oxbshw/watch-skill) (P2, v1.4.3) provides persistent video indexing, evidence retrieval and reinspection via MCP. Both support autonomous tool selection and follow-up observation, offer complementary approaches, and continue the frozen BM01 comparisons. P1 uses its default configuration; P2 uses the native MCP engine with 16 of 39 tools exposed under the recorded-video-only isolation policy, not the complete DeepWatch workspace. [Comparison products, selection rationale and fairness boundaries](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/BASELINES.md).

| System | Mean supported fact coverage | Semantic CZ | CZ + zero observed tool errors | Proxy cost (CNY) |
| --- | ---: | ---: | ---: | ---: |
| VisuReach CP04 | 100.0% | 21/21 | 19/21 | ¥8.5630 |
| [Storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) | 98.8% | 20/21 | 13/21 | ¥8.4690 |
| [Watch-skill](https://github.com/oxbshw/watch-skill) | 82.1% | 11/21 | 11/21 | ¥5.8563 |

![Product Pareto frontiers](https://raw.githubusercontent.com/AporiFell/EvidenWeft-Archive/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_product.svg)

BM02 studies how agents acquire, revisit and ground visual evidence, with cost, time, tool reliability and resource trade-offs. It is a complete-system benchmark, not a VLM leaderboard. Each product has 21 runs; the preview covers 63/117 planned runs and only one short real clip. These results describe the frozen tasks and do not establish general video-understanding superiority.

**Cost interpretation:** The primary economic metric is estimated proxy cost (CNY), calculated from recorded token classes using the same frozen unit prices and exchange rate for all runs. [DeepSeek uses peak/off-peak API pricing](https://api-docs.deepseek.com/quick_start/pricing/); actual charges may vary by billing period, pricing policy and account route. These amounts are relative reference values only, not verified bills or current price quotes. [Supplementary token breakdown and token-based fronts](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/TOKEN_USAGE.md).

**Timing and reproducibility:** Non-tool elapsed times (including model wait and total wall time) are reference-only due to network fluctuations and other provider/host effects. Tool time is measured separately but depends on workload and hardware. Performance and Pareto fronts describe relative results under the recorded conditions; neither absolute values nor relative ordering are guaranteed to transfer. Model-side and hardware-side reproducibility are not guaranteed; algorithm/tool replay is supported only within documented controlled cases. [Full reproducibility policy](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/REPRODUCIBILITY.md).

| Explore | What it contains |
| --- | --- |
| [BENCHMARK.md](BENCHMARK.md) | Complete reading copy: protocol, results, Pareto figures, limitations and reproduction |
| [Diagnostics JSON](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/PARETO_DIAGNOSTICS.json) | Run-level coordinates and engineering fronts |
| [Frozen BM02 source](https://github.com/AporiFell/EvidenWeft-Archive/tree/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02) | Authoritative publication tree and supporting records |
| [Historical index](INDEX.md) | Previous stages, release bundles and checksums |

## Reproduce the publication

Use the frozen source tree, not the documentation-only reading copy:

```sh
git clone https://github.com/AporiFell/EvidenWeft-Archive.git
cd EvidenWeft-Archive
git checkout --detach e78cdabf09af45101ff4cc1f4b5b4337db8edf12
node bm02/benchmark/tools/bm02_publish.mjs
```

This rebuilds the report from archived data without model calls. It does **not** rerun the original model observations.

## Archive policy / 归档说明

Historical releases contain classified research records, checksums and provenance. See [INDEX.md](INDEX.md), [WORKFLOW.md](WORKFLOW.md) and [AGENTS.md](AGENTS.md). Private footage, credentials and restricted materials are not implied to be redistributable; follow each dataset and artifact's stated license and provenance.

[VisuReach](https://github.com/AporiFell/dsh-visureach) · [EvidenWeft](https://github.com/AporiFell/EvidenWeft) · [PrediLoom](https://github.com/AporiFell/PrediLoom) · [Research archive](https://github.com/AporiFell/EvidenWeft-Archive)

[Branch and revision registry](BRANCH_REGISTRY.md) · [Brand assets](assets/brand/)
