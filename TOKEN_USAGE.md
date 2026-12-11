# BM02 — Recorded token usage / 实测 Token 用量

Post-publication supplementary analysis of the same 63 formal runs, pinned source `e78cdabf09af45101ff4cc1f4b5b4337db8edf12`. No new model calls or scoring changes. All 63 receipt IDs match the diagnostic grid; all four disjoint token classes sum to recorded totalTokens; all recomputed proxy costs match the published per-run values within rounding (0.00000051 CNY). The two invalid attempts are excluded, consistently with the formal grid.

基于原有 63 场正式实验的补充统计，未新增模型调用、评分或实验。四类互斥 Token 用量来自脱敏收据，逐场校验总量及冻结费用公式。Token 用量为 SDK 记录的全会话累计值，包含缓存读取及重复上下文，不是独立文本长度、实际账单或硬件算力。仅适合同一路由、相同统计定义下的描述性对比；不同模型的 tokenizer 和缓存计量不一定可比。

**Metric policy / 指标口径：** Monetary proxy cost remains the primary economic metric; token usage and token-based frontiers are supplementary. [DeepSeek's peak/off-peak pricing](https://api-docs.deepseek.com/quick_start/pricing/) may affect actual charges; the original cost metric uses a common frozen rate and is relative reference only, not actual billing. 金额代理成本仍为主要经济指标，Token 为辅助指标。峰谷定价可能影响实际费用，冻结统一单价下的金额仅供相对比较参考。

## Aggregate usage / 总用量（21 runs per product）

| Product | Input | Cache read | Cache write | Output | Total tokens | Non-cache-read tokens | Mean total / run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| VisuReach CP04 | 1,208,840 | 10,603,392 | 0 | 596,212 | **12,408,444** | 1,805,052 | 590,878 |
| Storyboard | 732,932 | 6,852,480 | 0 | 723,506 | **8,308,918** | 1,456,438 | 395,663 |
| Watch-skill | 536,008 | 9,803,392 | 0 | 467,680 | **10,807,080** | 1,003,688 | 514,623 |

Non-cache-read tokens = input + cache write + output. This is a separate unweighted usage diagnostic, not a cost equivalent. Cache reads are not free by definition. Frozen proxy prices in USD per million: input 0.30, cache read 0.006, cache write 0.30, output 1.20; CNY/USD 7.5. Actual billing unknown. See [reproducibility boundaries](REPRODUCIBILITY.md).

## Task-local median token use / 逐任务中位数

| Task | Product | Total tokens | Non-cache-read tokens | Output tokens |
|---|---|---:|---:|---:|
| T01 | VisuReach CP04 | 450,425 | 68,135 | 14,990 |
| T01 | Storyboard | 197,291 | 49,067 | 23,871 |
| T01 | Watch-skill | 78,566 | 22,118 | 10,408 |
| T02 | VisuReach CP04 | 336,029 | 63,901 | 14,282 |
| T02 | Storyboard | 406,211 | 72,790 | 26,760 |
| T02 | Watch-skill | 954,108 | 60,540 | 28,173 |
| T12 | VisuReach CP04 | 329,017 | 60,857 | 17,629 |
| T12 | Storyboard | 199,012 | 48,868 | 25,442 |
| T12 | Watch-skill | 219,721 | 38,601 | 18,162 |
| T03 | VisuReach CP04 | 860,086 | 110,006 | 26,580 |
| T03 | Storyboard | 652,422 | 89,094 | 47,012 |
| T03 | Watch-skill | 334,856 | 51,208 | 24,927 |
| T08 | VisuReach CP04 | 527,115 | 83,040 | 16,538 |
| T08 | Storyboard | 247,435 | 45,835 | 21,107 |
| T08 | Watch-skill | 1,581,236 | 58,676 | 24,266 |
| T09 | VisuReach CP04 | 791,850 | 103,850 | 41,206 |
| T09 | Storyboard | 263,590 | 71,206 | 34,390 |
| T09 | Watch-skill | 227,710 | 46,283 | 24,170 |
| T11 | VisuReach CP04 | 713,139 | 121,127 | 62,890 |
| T11 | Storyboard | 428,044 | 96,140 | 56,111 |
| T11 | Watch-skill | 296,730 | 42,609 | 25,559 |

Medians are descriptive, not stitched Pareto points.

## Token-based Pareto fronts / Token 帕累托前沿

Maximize supported understanding, minimize listed axes, within each task. Eligibility and reviewed/archived scores match the frozen publication. The following is the reviewed CZ view; all S/Z/CZ/CZ-tool0 views are in [TOKEN_DIAGNOSTICS.json](TOKEN_DIAGNOSTICS.json). Original CNY-based frontiers remain unchanged. End-to-end timing is reference-only; tool time remains hardware- and workload-dependent.

| Task | Total tokens + end-to-end time (CZ) | Total tokens + tool time (CZ) | Non-cache-read + cache-read tokens (CZ) |
|---|---|---|---|
| T01 | P2 R1 | P1 R3, P2 R1 | P2 R1 |
| T02 | C R1, P1 R2 | P1 R2 | C R1, P1 R2 |
| T12 | C R2, C R3, P2 R3, P1 R3 | C R3, P1 R2, P1 R3 | P2 R3, P1 R3, P1 R2 |
| T03 | C R1, P1 R1 | C R3, C R1, P1 R1 | P1 R1, C R1 |
| T08 | P1 R2 | P1 R2 | P1 R2 |
| T09 | P2 R3, P2 R2 | P1 R3, P2 R3, P2 R2 | P2 R3, P2 R2 |
| T11 | P1 R3, P1 R1 | C R1, P1 R3, P1 R1 | P1 R1 |

C = VisuReach CP04; P1 = Storyboard; P2 = Watch-skill. A membership count is not an overall score. No pooled cross-task dominance.

| Product | Product-token CZ tasks | Tool-time-token CZ tasks |
|---|---:|---:|
| VisuReach CP04 | 3/7 | 3/7 |
| Storyboard | 5/7 | 7/7 |
| Watch-skill | 3/7 | 2/7 |

## Rebuild / 复现

Check out the frozen source `e78cdabf09af45101ff4cc1f4b5b4337db8edf12` and run the separately published [generator](tools/bm02_token_report.mjs) against that checkout. The script accepts the frozen source directory and an output directory. It reads only archived JSON, never invokes a model. See [original benchmark](BENCHMARK.md).
