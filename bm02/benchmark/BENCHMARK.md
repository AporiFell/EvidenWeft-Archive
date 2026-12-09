# VisuReach BM02 · Benchmark Preview

> **45 formal observations · 5 frozen tasks · 3 videos · 3 complete products · 3 independent rounds per cell.** A descriptive preview, not the completed 117-run suite or proof of general video-understanding superiority.

[Full research overview](BENCHMARK_OVERVIEW.md) · [Limitations](BENCHMARK_LIMITATIONS.md) · [Machine-readable aggregate](BENCHMARK_AGGREGATE_RESULTS.json) · [Diagnostic data](PARETO_DIAGNOSTICS.json)

## Scope and protocol

BM02 evaluates complete external visual-observation products used by an autonomous Agent, not standalone VLMs or isolated algorithms. The recorded observation model route is `deepseek-account/deepseek-flash`, max reasoning, 32,768 max tokens; sessions and product processes are isolated. Route configuration is not a signed backend model identity.

| Product | ID | Frozen version |
|---|---|---|
| VisuReach + EvidenWeft + PrediLoom | C | CP04 (6466eebe / 323df669 / 9e212088) |
| dsh-video-storyboard | P1 | 0.8.3 (7fa3d7be) |
| Watch-skill | P2 | 1.4.3 (f1317c8f) |

| Video | Duration | Tasks | Coverage |
|---|---:|---|---|
| M01 static board | 24 s | T01, T02, T12 | Static readout, local sequence, open observation |
| M02 micro-transient | 30 s | T03 | Sub-second event and motion distractor |
| M08 long monitor | 240 s | T08 | Long-video localization and second-event exclusion |

All three videos are controlled synthetic material. The three M01 tasks share one video; real footage, additional relation/occlusion tasks and broader generalization are not yet covered. The planned 117-run frozen suite is 45/117 complete (38.5%).

## Results

![Task-local product Pareto frontiers](pareto_product.svg)

The table uses the restored four-fact semantic review for T03 and archived evidence-strict scores elsewhere. Independent medians are descriptive summaries, not synthetic runs. CZ excludes unresolved claims and known semantic errors; tool errors are reported separately.

| Task | Product | Mean U | CZ / 3 | Tool-error-free CZ / 3 | Wall median (s) | Proxy cost median (CNY) | Tool wall median (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| T01 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 89.6 | 0.2747 | 27.8 |
| T01 | Storyboard | 1.000 | 3/3 | 3/3 | 112.1 | 0.2782 | 12.2 |
| T01 | Watch-skill | 1.000 | 3/3 | 3/3 | 69.8 | 0.1226 | 15.5 |
| T02 | VisuReach CP04 | 1.000 | 2/3 | 2/3 | 87.7 | 0.2655 | 28.9 |
| T02 | Storyboard | 1.000 | 3/3 | 2/3 | 149.5 | 0.3742 | 22.4 |
| T02 | Watch-skill | 1.000 | 3/3 | 3/3 | 210.1 | 0.3666 | 58.2 |
| T12 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 91.4 | 0.2504 | 15.4 |
| T12 | Storyboard | 1.000 | 3/3 | 3/3 | 124.5 | 0.2939 | 14.5 |
| T12 | Watch-skill | 0.778 | 2/3 | 2/3 | 118.2 | 0.2070 | 35.4 |
| T03 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 196.9 | 0.4607 | 20.9 |
| T03 | Storyboard | 0.917 | 2/3 | 2/3 | 317.5 | 0.5333 | 31.0 |
| T03 | Watch-skill | 0.750 | 0/3 | 0/3 | 202.1 | 0.2962 | 33.8 |
| T08 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 248.1 | 0.3104 | 103.8 |
| T08 | Storyboard | 1.000 | 3/3 | 0/3 | 167.9 | 0.2547 | 26.3 |
| T08 | Watch-skill | 0.667 | 0/3 | 0/3 | 255.4 | 0.3643 | 1.7 |

## Product frontiers and scoring sensitivity

Within the same task, a run dominates another when supported understanding is no lower, every minimized objective is no worse, and at least one objective is strictly better. **S** includes all valid observations; **Z** excludes known refuted/overclaimed answers and unresolved claim adjudications; **CZ** additionally requires full supported understanding. Z denotes semantic cleanliness, not tool reliability. **CZ-tool0** additionally requires zero recorded tool errors; it does not replace the benchmark definition.

| Task | Legacy-score CZ | Revised S | Revised Z | Revised CZ | CZ-tool0 sensitivity |
|---|---|---|---|---|---|
| T01 | P2 R1 | P2 R1 | P2 R1 | P2 R1 | P2 R1 |
| T02 | C R1 | C R1 | C R1 | C R1 | C R1 |
| T12 | C R2, P2 R3, C R3 | P2 R1, C R2, P2 R3, C R3 | C R2, P2 R3, C R3 | C R2, P2 R3, C R3 | C R2, P2 R3, C R3 |
| T03 | P2 R1 | C R1, P2 R1 | C R1, P2 R1 | C R1 | C R1 |
| T08 | P1 R2 | P2 R1, P1 R2 | P2 R1, P1 R2 | P1 R2 | C R1, C R2 |

The source overview retains T03's legacy three-fact score for its main frontier. Restoring four facts changes P1/R3 and all P2 runs to 0.75; revised CZ is C/R1. P1/R3 contains a documented wrong end-state assertion, excluded from revised Z. This is a **single-reviewer, post-hoc sensitivity analysis**, not independently adjudicated replacement. The review itself contains an inconsistent sampling-density description (a 1.00 s gap called denser than a 0.44 s event); F03.3 sufficiency across products needs independent verification. The unresolved T02 C/R2 inference is excluded from revised Z/CZ, not deleted.

## Diagnostic frontiers

![Task-local diagnostic Pareto frontiers](pareto_diagnostics.svg)

All fronts retain U as a maximization objective. Cost is whole-session token proxy cost, not an independently attributed tool-side or model-side charge. Tool wall time is the interval union, not cumulative duration.

| Diagnostic | Minimized objectives |
|---|---|
| Tool economy | Tool wall time, proxy cost |
| Model economy | Model wait, proxy cost |
| Time split | Tool wall time, model wait |
| Resources | CPU time, peak RSS |
| Engineering | Tool wall time, CPU time, peak RSS |

| Frontier (CZ) | T01 | T02 | T12 | T03 | T08 |
|---|---|---|---|---|---|
| product | P2 R1 | C R1 | C R2, P2 R3, C R3 | C R1 | P1 R2 |
| tool_economy | P2 R1, P1 R3 | C R1, P1 R2, C R3 | P2 R3, C R3 | C R1, C R3 | P1 R2 |
| model_economy | P2 R1 | C R1 | C R2, P2 R3 | C R1 | P1 R2 |
| time_split | P2 R1, P1 R3 | C R1, P1 R2, C R3 | C R2, C R3 | C R1, C R3 | P1 R2 |
| resource | C R3, P1 R3 | P1 R1, C R1, P1 R2, C R3 | P1 R3, C R3 | C R1, C R2 | P1 R2, C R2 |
| engineering | C R3, P1 R3 | P1 R1, C R1, P1 R2, C R3 | P1 R3, C R3 | C R1, C R2, C R3 | P1 R2, C R2, P1 R3 |

The engineering figure projects the joint tool/CPU/RSS frontier onto tool time and CPU; RSS participates in dominance. No cross-task pooled single-run ranking is used. Missing resource measurements (T01 P1/R1) are excluded only from affected fronts. Raw coordinates and all S/Z/CZ/CZ-tool0 memberships are in [PARETO_DIAGNOSTICS.json](PARETO_DIAGNOSTICS.json).

## Current findings

- T01: Watch-skill leads product CZ.
- T02: VisuReach's three runs are faster and cheaper than all six competitor runs at archived full understanding; one VisuReach inference is unresolved. Eligible CZ is C/R1.
- T12: VisuReach and Watch-skill occupy different latency/cost trade-offs.
- T03: Watch-skill leads with the archived score; VisuReach leads with the restored score. Both are disclosed.
- T08: Storyboard leads semantic CZ (P1/R2: 122.406 s, CNY 0.199207). VisuReach's median tool wall time is 103.766 s versus Storyboard's 26.283 s, while median model wait is 118.453 s versus 135.825 s. All three Storyboard runs recorded tool errors (1, 1, 4). The additional CZ-tool0 filter changes the frontier, but does not invalidate Storyboard's semantic result. Redundant computation, query scope and scheduling remain research hypotheses.

## Reliability, cost and limitations

45/45 formal runs completed naturally; two invalidated attempts remain archived (one runner fault, one malformed model response). Total formal-run proxy cost: CNY 14.149890; actual billed amount unknown. 17/45 runs have integrable contemporaneous benefit curves, 28/45 are endpoint-only; missing trajectories are not fabricated. Evidence, autonomy, resource and detailed failure measurements are provided in the [full overview](BENCHMARK_OVERVIEW.md).

Three repetitions do not establish statistical significance. Scores mix rule-based initial review and single-reviewer checks. Full-clip measurements and sampled images have different exclusion power; neither proves arbitrary events cannot be missed. Tool-visible isolation is not an OS sandbox audit. Results remain conditional on these materials, model and protocol.

## Provenance

Input snapshot: [`7167bff82a4c16a0fa619ed690c3e2d75a95b950`](https://github.com/AporiFell/EvidenWeft-Archive/tree/7167bff82a4c16a0fa619ed690c3e2d75a95b950).

- [Aggregate](BENCHMARK_AGGREGATE_RESULTS.json)
- [BM02-01 corrected timing and claim audit](../01-audit/CORRECTED_STATS.json)
- [T03 restored four-fact review](../02/evaluations/SCORES_WITH_FOUR_FACT.json)
- [BM02-07 results](../07/EXPERIMENT_RESULTS.md)
- [Diagnostic coordinates and memberships](PARETO_DIAGNOSTICS.json)

Derived from existing archived runs; no new observation, model call, product change or modification of historical scoring files.
