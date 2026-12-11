# BM02 | Autonomous Video Observation Benchmark

> Public reading copy of the [frozen BM02 publication](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK.md), source commit `e78cdabf09af45101ff4cc1f4b5b4337db8edf12`. Numerical results and the original limitations are preserved; additional interpretation and reproducibility clarifications are identified below; report links and figures point to the frozen source. The original experimental tree remains authoritative. The reproduction command below must be run from that frozen tree, not this documentation-only copy.

**Preview 02 · 63 formal observations · 7 frozen tasks · 4 video sources · 3 complete products**

BM02 measures how an Agent autonomously acquires, revisits and grounds visual evidence with an external observation product. It is a system benchmark, not a standalone VLM leaderboard. This preview reaches the planned initial coverage milestone (63/117 runs, 53.8% of the frozen suite); it does not establish general video-understanding superiority.

[Research index](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/BM02_INDEX.md) · [Full overview (archived scoring)](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK_OVERVIEW.md) · [Limitations](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK_LIMITATIONS.md) · [Source aggregate](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/BENCHMARK_AGGREGATE_RESULTS.json) · [Recomputed coordinates and fronts](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/PARETO_DIAGNOSTICS.json)

## 1. Results at a glance

> **Interpretation boundary (post-publication clarification):** non-tool elapsed time, including model wait and total wall time, is reference-only because network fluctuations and other provider/host effects can influence it. Tool wall time is measured separately but remains workload- and hardware-dependent. All performance metrics and Pareto fronts describe relative performance under the recorded conditions only; absolute values and relative ordering are not guaranteed to transfer. Model-side and hardware-side reproducibility are not guaranteed. Controlled algorithm/tool replay is supported only within documented cases and conditions, not as a universal bitwise guarantee. See [reproducibility and interpretation / 复现与解读边界](REPRODUCIBILITY.md).

| Product | Mean supported U¹ | Full semantic CZ | CZ-tool0 | Total wall time | Proxy cost (CNY) | Recorded total tokens (supplementary) | Product CZ tasks | Engineering CZ tasks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| VisuReach CP04 | 100.0% | 21/21 | 19/21 | 73.75 min | ¥8.5630 | 12,408,444 | 4/7 | 7/7 |
| Storyboard | 98.8% | 20/21 | 13/21 | 74.37 min | ¥8.4690 | 8,308,918 | 2/7 | 5/7 |
| Watch-skill | 82.1% | 11/21 | 11/21 | 63.61 min | ¥5.8563 | 10,807,080 | 3/7 | 0/7 |

¹ Equal-weight average over 21 runs per product, using the restored T03 four-fact single review. This is a descriptive score on these seven tasks, not a population accuracy estimate or an overall ranking. Total wall and cost are sums of actual runs. CZ counts exclude counted semantic errors; the additional tool0 filter requires zero observed tool errors. Membership in multiple fronts is not a composite score.

**Cost interpretation:** The primary economic metric is estimated proxy cost (CNY), calculated from recorded token classes using the same frozen unit prices and exchange rate for all runs. [DeepSeek uses peak/off-peak API pricing](https://api-docs.deepseek.com/quick_start/pricing/); actual charges may vary by billing period, pricing policy and account route. These amounts are relative reference values only, not verified bills or current price quotes. [Supplementary token breakdown and token-based fronts](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/TOKEN_USAGE.md).

**费用说明：** 以人民币代理费用为主要经济指标，所有场次按记录的各类 Token、统一冻结单价及汇率计算。[DeepSeek API 采用峰谷定价](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)，实际费用可能随计费时段、价格政策及账户路线而变化。因此该金额仅供相对成本比较参考，并非实际账单或现行报价。[补充 Token 分项及独立前沿](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/TOKEN_USAGE.md)。

**Token usage (post-publication supplement):** all 63 formal runs have recorded SDK usage. Total tokens sum mutually exclusive input, cache-read, cache-write and output classes, including repeated context across calls. They are not monetary cost or hardware compute. The frozen CNY proxy remains separately reported; all 63 receipt-derived proxy values match the archived per-run costs within rounding. See [token breakdown, task medians and newly calculated token-based Pareto fronts](TOKEN_USAGE.md) and [machine-readable token coordinates](TOKEN_DIAGNOSTICS.json). The original figures below retain their CNY cost axes and original memberships. The token frontiers are independently recomputed, not relabeled cost charts.

## 2. Protocol and coverage

**Comparison baselines.** [dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) (P1, v0.8.3) is a native DSH plugin for scene-aware storyboard compression and targeted zoom; [watch-skill](https://github.com/oxbshw/watch-skill) (P2, v1.4.3) provides persistent video indexing, evidence retrieval and reinspection via MCP. Both support autonomous tool selection and follow-up observation, offer complementary approaches, and continue the frozen BM01 comparisons. P1 uses its default configuration; P2 uses the native MCP engine with 16 of 39 tools exposed under the recorded-video-only isolation policy, not the complete DeepWatch workspace. [Comparison products, selection rationale and fairness boundaries](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/BASELINES.md).

**对照产品与选择依据。** [dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard)（P1，v0.8.3）是采用镜头感知分镜压缩及局部放大的 DSH 原生插件；[watch-skill](https://github.com/oxbshw/watch-skill)（P2，v1.4.3）通过 MCP 提供持久化视频索引、证据检索与回查。两者均支持 Agent 自主选择工具和继续观察，技术路线互补，且延续 BM01 的冻结对照。P1 使用默认配置；P2 使用原生 MCP 引擎，在录像观察隔离规则下开放 39 个工具中的 16 个，并非完整 DeepWatch 工作区。[对照产品、选择依据与公平性边界](https://github.com/AporiFell/EvidenWeft-Archive/blob/main/BASELINES.md#中文)。

| Product | ID | Frozen version |
|---|---|---|
| VisuReach + EvidenWeft + PrediLoom | C | CP04 (6466eebe / 323df669 / 9e212088) |
| [dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard) | P1 | 0.8.3 (7fa3d7be) |
| [Watch-skill](https://github.com/oxbshw/watch-skill) | P2 | 1.4.3 (f1317c8f) |

| Video | Duration | Origin | Frozen tasks | Observation demand |
|---|---:|---|---|---|
| M01 static board | 24 s | Controlled synthetic | T01, T02, T12 | Static reading, local sequence, open observation |
| M02 micro-transient | 30 s | Controlled synthetic | T03 | Sub-second event, motion distractor |
| M08 long monitor | 240 s | Controlled synthetic | T08 | Long-video localization, second-event exclusion |
| M09 bottle flip | 6.91 s | Public real footage | T09, T11 | Action sequence, occlusion, competing explanations |

Three independent runs per product/task; recorded route `deepseek-account/deepseek-flash`, max reasoning, 32,768 max tokens, isolated processes and sessions, cold application caches, serial observations. Route is not a signed backend identity. See batch locks and [media provenance](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/MEDIA_PROVENANCE.json). M09 is [Water bottle flipping](https://commons.wikimedia.org/wiki/File:Water_bottle_flipping.webm), LittleT889, CC BY-SA 4.0. Four sources are not seven independent videos. The current real-footage coverage is one short clip.

## 3. Complete-product Pareto frontiers

![Product Pareto frontiers: time and cost with CZ marked](https://raw.githubusercontent.com/AporiFell/EvidenWeft-Archive/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_product.svg)

**How to read:** lower-left is faster and cheaper; understanding is a separate maximized objective. Each point is a real run. Filled circles meet the semantic CZ condition; squares do not. Rings mark nondominated CZ points. Dashed segments guide the eye, not interpolated runs. Axes are task-local; scales differ. T03 has both restored and legacy-score panels.

| Task | Product | Mean U (review) | CZ / 3 | CZ-tool0 / 3 | Wall median (s) | Cost median (CNY) | Tool median (s) | Model wait median (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| T01 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 89.6 | 0.2747 | 27.8 | 72.6 |
| T01 | Storyboard | 1.000 | 3/3 | 3/3 | 112.1 | 0.2782 | 12.2 | 98.3 |
| T01 | Watch-skill | 1.000 | 3/3 | 3/3 | 69.8 | 0.1226 | 15.5 | 46.5 |
| T02 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 87.7 | 0.2655 | 28.9 | 64.8 |
| T02 | Storyboard | 1.000 | 3/3 | 2/3 | 149.5 | 0.3742 | 22.4 | 118.0 |
| T02 | Watch-skill | 1.000 | 3/3 | 3/3 | 210.1 | 0.3666 | 58.2 | 146.8 |
| T12 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 91.4 | 0.2504 | 15.4 | 78.7 |
| T12 | Storyboard | 1.000 | 3/3 | 3/3 | 124.5 | 0.2939 | 14.5 | 107.6 |
| T12 | Watch-skill | 0.778 | 2/3 | 2/3 | 118.2 | 0.2070 | 35.4 | 91.8 |
| T03 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 196.9 | 0.4607 | 20.9 | 176.8 |
| T03 | Storyboard | 0.917 | 2/3 | 2/3 | 317.5 | 0.5333 | 31.0 | 285.0 |
| T03 | Watch-skill | 0.750 | 0/3 | 0/3 | 202.1 | 0.2962 | 33.8 | 161.6 |
| T08 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 248.1 | 0.3104 | 103.8 | 118.5 |
| T08 | Storyboard | 1.000 | 3/3 | 0/3 | 167.9 | 0.2547 | 26.3 | 135.8 |
| T08 | Watch-skill | 0.667 | 0/3 | 0/3 | 255.4 | 0.3643 | 1.7 | 244.8 |
| T09 | VisuReach CP04 | 1.000 | 3/3 | 2/3 | 372.2 | 0.5428 | 10.8 | 359.8 |
| T09 | Storyboard | 1.000 | 3/3 | 2/3 | 246.2 | 0.4010 | 9.9 | 238.5 |
| T09 | Watch-skill | 1.000 | 3/3 | 3/3 | 196.5 | 0.2785 | 17.1 | 172.7 |
| T11 | VisuReach CP04 | 1.000 | 3/3 | 2/3 | 342.6 | 0.7343 | 7.3 | 337.3 |
| T11 | Storyboard | 1.000 | 3/3 | 1/3 | 305.9 | 0.6100 | 13.9 | 290.4 |
| T11 | Watch-skill | 0.556 | 0/3 | 0/3 | 171.1 | 0.2726 | 21.6 | 141.7 |

The medians are separate descriptive summaries, not synthetic Pareto points.

### Run-level fronts

Dominance is evaluated **within the same task**: U no lower, every minimized metric no higher, at least one objective strictly better. S includes all valid observations; Z excludes known counted semantic errors and unresolved claims; CZ adds U=1. In the review sensitivity view, explicit factual errors documented in T03/P1/R3 and T11/P2/R3 also exclude Z. CZ-tool0 is an extra reliability filter; it never replaces semantic CZ.

| Task | Archived-score CZ | Review S | Review Z | Review CZ | Review CZ-tool0 |
|---|---|---|---|---|---|
| T01 | P2 R1 | P2 R1 | P2 R1 | P2 R1 | P2 R1 |
| T02 | C R1 | C R1 | C R1 | C R1 | C R1 |
| T12 | C R2, C R3, P2 R3 | C R2, C R3, P2 R1, P2 R3 | C R2, C R3, P2 R3 | C R2, C R3, P2 R3 | C R2, C R3, P2 R3 |
| T03 | P2 R1 | P2 R1, C R1 | P2 R1, C R1 | C R1 | C R1 |
| T08 | P1 R2 | P1 R2, P2 R1 | P1 R2, P2 R1 | P1 R2 | C R2, C R1 |
| T09 | P2 R3 | P2 R3 | P2 R3 | P2 R3 | P2 R3 |
| T11 | P1 R3, C R3, P1 R1 | P2 R2, P2 R1, P1 R3, C R3, P1 R1 | P2 R2, P2 R1, P1 R3, C R3, P1 R1 | P1 R3, C R3, P1 R1 | C R3, P1 R1 |

The archive preserves its original scores. The public review view applies the already-recorded T03 four-fact review (C: 1/1/1, P1: 1/1/0.75, P2: 0.75/0.75/0.75), not a new evaluation. T02 C/R2's pending claim was cleared in the [adjudication revision](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/01-audit/ADJUDICATION_REVISION.json); T12 P2/R1 remains refuted. T03's negative-evidence criterion still needs independent review: the review includes a contradictory 1.00 s versus 0.44 s sampling-density description. The T11/P2/R3 orientation error is documented but not counted in the archive's narrow refutable-claim counter. These are explicit sensitivity choices, not silent changes to frozen scores.

## 4. Diagnostic frontiers

![Diagnostic frontier membership matrix](https://raw.githubusercontent.com/AporiFell/EvidenWeft-Archive/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_diagnostics.svg)

| View | Minimized objectives | Detailed plots |
|---|---|---|
| Tool economy | Tool wall time, session proxy cost | [SVG](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_tool_economy.svg) |
| Model economy | Model wait, session proxy cost | [SVG](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_model_economy.svg) |
| Time split | Tool wall time, model wait | [SVG](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_time_split.svg) |
| Resources | CPU time, peak RSS | [SVG](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_resources.svg) |
| Engineering | Tool wall time, CPU time, peak RSS | [SVG](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/benchmark/pareto_engineering.svg) |

All retain U as a maximized objective. The engineering plots are 2D projections of a three-minimized-objective CZ relation. Whole-session proxy cost is not independently attributed tool-side cost. Tool time is an interval union; cumulative parallel work is not added to wall time. A missing T01/P1/R1 resource record is excluded only from affected fronts.

| View (review CZ) | T01 | T02 | T12 | T03 | T08 | T09 | T11 |
|---|---|---|---|---|---|---|---|
| Product | P2 R1 | C R1 | C R2, C R3, P2 R3 | C R1 | P1 R2 | P2 R3 | P1 R3, C R3, P1 R1 |
| Tool economy | P1 R3, P2 R1 | P1 R2, C R2, C R1 | C R3, P2 R3 | C R3, C R1 | P1 R2 | P1 R3, P2 R3 | C R1, C R3, P1 R1 |
| Model economy | P2 R1 | C R1 | C R2, P2 R3 | C R1 | P1 R2 | P2 R3 | P1 R3, C R3, P1 R1 |
| Time split | P1 R3, P2 R1 | P1 R2, C R2, C R1 | C R3, C R2 | C R3, C R1 | P1 R2 | P1 R3, P1 R1, P2 R3 | C R1, C R3, P1 R3 |
| Resources | P1 R3, C R3 | C R1, C R2, P1 R1 | C R3, P1 R3 | C R1, C R2 | P1 R2, C R2 | P1 R3, C R3, C R1 | C R1 |
| Engineering | P1 R3, C R3 | P1 R2, C R2, P1 R1, C R1 | C R3, P1 R3 | C R3, C R2, C R1 | P1 R2, P1 R3, C R2 | P1 R3, C R3, C R1 | C R1 |

## 5. Findings: different tasks, different bottlenecks

- **T01:** Watch-skill has the product CZ lead on static reading.
- **T02:** all three VisuReach runs are faster and cheaper than all six competitors at full recorded coverage.
- **T12:** VisuReach and Watch-skill occupy distinct speed/cost trade-offs. Watch-skill R1 is a one-unique-frame failure.
- **T03:** Watch-skill leads under archived scoring; VisuReach R1 leads under the restored four-fact CZ view. Both remain visible.
- **T08:** Storyboard R2 leads semantic CZ. VisuReach's median tool wall time is 103.766 s versus 26.283 s, while its median model wait is 118.453 s versus 135.825 s. Tool-side work is a clear measured bottleneck; the causal mechanism is not yet established. The additional tool0 condition removes the three Storyboard runs with tool errors, not their legitimate semantic results.
- **T09:** all nine runs satisfy the three frozen facts. Watch-skill R3 is both fastest and cheapest (167.0 s, ¥0.253525), while VisuReach's median wall time is 372.2 s. The median VisuReach tool wall is only 10.765 s; model wait is 359.753 s. This differs sharply from the T08 bottleneck.
- **T11:** VisuReach and Storyboard each achieve 3/3 full-coverage runs; Watch-skill achieves 0/3. VisuReach R3 (292.438 s, ¥0.464050) lies between Storyboard R1 (305.938 s, ¥0.458420) and R3 (279.171 s, ¥0.610000) on the complete-coverage frontier.

### Real footage: same video, different goals

| Product | T09 mean U | T11 mean U | T09 tool median | T11 tool median | T09 model wait median | T11 model wait median |
|---|---:|---:|---:|---:|---:|---:|
| VisuReach CP04 | 1.000 | 1.000 | 10.77 s | 7.27 s | 359.75 s | 337.30 s |
| Storyboard | 1.000 | 1.000 | 9.94 s | 13.92 s | 238.47 s | 290.39 s |
| Watch-skill | 1.000 | 0.556 | 17.09 s | 21.61 s | 172.75 s | 141.66 s |

All 18 runs acknowledged structural blind spots. In T11, Watch-skill R1 had no delivered frame in the release window, R2 had one, and R3 made a documented orientation error despite available evidence. The three systems changed their answer structure in response to the explicitly different task; C and P1 retained full coverage. This does not isolate an internal algorithm or demonstrate causal improvement. Evidence provenance differs: C/P2 use image matching; P1 uses declared sampling windows, not independent tile-by-tile validation. See [per-item review](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/evaluations/THREE_FACT_REVIEW.json) and [same-video analysis](https://github.com/AporiFell/EvidenWeft-Archive/blob/e78cdabf09af45101ff4cc1f4b5b4337db8edf12/bm02/08/SAME_VIDEO_MULTI_GOAL_ANALYSIS.md). R2's release coverage is one matched frame, not zero as an older paragraph states.

## 6. Reliability and limitations

63/63 formal runs naturally completed; 2 additional invalid attempts remain archived (one runner fault and one malformed model response). 65 attempts in total. Proxy cost for the formal observations is ¥22.888254; actual billed amount unknown. Recomputed tool error counts by product: C 2, P1 16, P2 0. BM02-01 uses `tool_error_count` rather than `tool_errors`; the source aggregate omitted the four errors on T02/P1/R3. The publication reads the original behaviour records to correct this derived metric. No raw result was changed.

The earlier batches reported 17/45 integrable contemporaneous curves. BM02-08 flags 8/18 as having integrable checkpoints, but 0/18 actually contain both numerical AUBT and AUBC values. No missing process scores are imputed or treated as computed curves. No global AUB ranking is reported.

Limitations: three repeats per cell, previously exposed material, only one real clip, mixed rule/semantic single-review scoring, asymmetrical evidence-provenance methods, and no independent double review. A full-clip scan does not mathematically rule out arbitrary unseen events. Tool-visible isolation is not an OS sandbox audit. No cross-task pooled single-run ranking, stitched fastest/cheapest points, or significance claims.

### 6.1 Reproducibility and timing interpretation (post-publication clarification)

See [Reproducibility and interpretation](REPRODUCIBILITY.md) for the distinction between report regeneration, controlled deterministic regression/fixed-request replay and fresh agent observations. Network effects were not separately quantified; tool elapsed time is an interval union and still depends on workload, hardware and runtime conditions. No new experiment, score, timing coordinate or historical protocol was changed by this clarification.

## 7. Reproduce this publication

Source snapshot: [708ff4020a62](https://github.com/AporiFell/EvidenWeft-Archive/tree/708ff4020a62c4fa8dc737cc708392fa769e82f2).

From this repository, run `node bm02/benchmark/tools/bm02_publish.mjs` (Node.js, no external dependencies). It reads the archived aggregate, restored T03 facts, adjudication revisions, BM02-08 curve records and all four behaviour records. It rebuilds this page, diagnostic data and all SVGs without a model call or any modification to raw experiments. The existing source aggregate and historical reports remain available under their original scoring conventions.

