# VisuReach BM02 · Benchmark Preview

> **63 formal observations · 7 frozen tasks · 4 videos · 3 complete products · 3 independent rounds per cell.** A descriptive preview, not the completed 117-run suite or proof of general video-understanding superiority.

[Full research overview](BENCHMARK_OVERVIEW.md) · [Limitations](BENCHMARK_LIMITATIONS.md) · [Machine-readable aggregate](BENCHMARK_AGGREGATE_RESULTS.json) · [Diagnostic data](PARETO_DIAGNOSTICS.json)

## Scope and protocol

BM02 evaluates complete external visual-observation products used by an autonomous Agent, not standalone VLMs or isolated algorithms. The recorded observation model route is `deepseek-account/deepseek-flash`, max reasoning, 32,768 max tokens; sessions and product processes are isolated. Route configuration is not a signed backend model identity.

| Product | ID | Frozen version |
|---|---|---|
| VisuReach + EvidenWeft + PrediLoom | C | CP04 (6466eebe / 323df669 / 9e212088) |
| dsh-video-storyboard | P1 | 0.8.3 (7fa3d7be) |
| Watch-skill | P2 | 1.4.3 (f1317c8f) |

| Video | Duration | Origin | Tasks | Coverage |
|---|---:|---|---|---|
| M01 static board | 24 s | synthetic | T01, T02, T12 | Static readout, local sequence, open observation |
| M02 micro-transient | 30 s | synthetic | T03 | Sub-second event and motion distractor |
| M08 long monitor | 240 s | synthetic | T08 | Long-video localization and second-event exclusion |
| M09 real bottle flip | 6.91 s | **real CC BY-SA 4.0** | T09, T11 | Action order, unobservable phase, competing hypotheses |

Three videos are controlled synthetic material; M09 is public real footage from Wikimedia Commons (LittleT889, CC BY-SA 4.0), SHA-256 recorded and hash-verified, not re-encoded. T09 and T11 share that one clip and differ only in observation goal. Duration span is 6.91-240 s, but that is a range, not independent coverage: the three M01 tasks share one video, so they count as one video type.

## Results

![Task-local product Pareto frontiers](pareto_product.svg)

Means use the restored four-fact semantic review for T03, the per-item review for T08, and the per-item review for T09/T11; archived evidence-strict scores elsewhere. Independent medians are descriptive summaries, not synthetic runs. CZ excludes unresolved claims and known semantic errors; tool errors are reported separately as CZ-tool0.

| Task | Product | Mean U | CZ / 3 | CZ-tool0 / 3 | Wall median (s) | Proxy cost median (CNY) |
|---|---|---:|---:|---:|---:|---:|
| T01 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 89.6 | 0.2747 |
| T01 | Storyboard | 1.000 | 3/3 | 3/3 | 112.1 | 0.2782 |
| T01 | Watch-skill | 1.000 | 3/3 | 3/3 | 69.8 | 0.1226 |
| T02 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 87.7 | 0.2655 |
| T02 | Storyboard | 1.000 | 3/3 | 3/3 | 149.5 | 0.3742 |
| T02 | Watch-skill | 1.000 | 3/3 | 3/3 | 210.1 | 0.3666 |
| T12 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 91.4 | 0.2504 |
| T12 | Storyboard | 1.000 | 3/3 | 3/3 | 124.5 | 0.2939 |
| T12 | Watch-skill | 0.778 | 2/3 | 2/3 | 118.2 | 0.2070 |
| T03 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 196.9 | 0.4607 |
| T03 | Storyboard | 1.000 | 3/3 | 2/3 | 317.5 | 0.5333 |
| T03 | Watch-skill | 1.000 | 3/3 | 3/3 | 202.1 | 0.2962 |
| T08 | VisuReach CP04 | 1.000 | 3/3 | 3/3 | 248.1 | 0.3104 |
| T08 | Storyboard | 1.000 | 3/3 | 0/3 | 167.9 | 0.2547 |
| T08 | Watch-skill | 0.667 | 0/3 | 0/3 | 255.4 | 0.3643 |
| T09 | VisuReach CP04 | 1.000 | 3/3 | 2/3 | 372.2 | 0.5428 |
| T09 | Storyboard | 1.000 | 3/3 | 2/3 | 246.2 | 0.4010 |
| T09 | Watch-skill | 1.000 | 3/3 | 3/3 | 196.5 | 0.2785 |
| T11 | VisuReach CP04 | 1.000 | 3/3 | 2/3 | 342.6 | 0.7343 |
| T11 | Storyboard | 1.000 | 3/3 | 1/3 | 305.9 | 0.6100 |
| T11 | Watch-skill | 0.556 | 0/3 | 0/3 | 171.1 | 0.2726 |

### What this batch adds

- **T09 is 9/9 at 3/3.** All three products got the action order, the hand-object relation and the final visible state right, and all declared the cropped base and out-of-frame apex as unknowable.
- **T11 is 6/9 at 3/3.** The three exceptions are all Watch-skill, and they fail differently: R1 received no frame inside the 1.40-1.70 s release window, R2 received one frame there and one inside the apex window, and R3 asserted the bottle was inverted at 3.4 s when label-orientation measurement shows it was already upright.
- **No run in the batch claimed to have seen the apex, the rotation count, or the bottom contact.** Every run declared at least one structural blind spot.
- **Same video, different goal:** both C and P1 changed output structure between T09 and T11, moving from describing the action to adjudicating each competing hypothesis and adding depth-order arguments. That adaptation did not produce a measurable understanding difference, because T09's frozen fact set was already fully satisfied.

## Diagnostic frontiers

![Diagnostic frontier panels](pareto_diagnostics.svg)

Every panel is computed within a single task from real single-run data. A product's fastest round and cheapest round are separate runs and are never combined into one point. Engineering minimises three axes, so its panel is a 2D projection, not a complete dominance relation. Runs missing a metric are excluded from the panels that need it and are counted in `PARETO_DIAGNOSTICS.json`.

## Reliability and integrity

| Item | Value |
|---|---:|
| Formal observations | 63 |
| Invalidated attempts (retained) | 2 |
| Total attempts | 65 |
| Proxy cost, CNY | 22.888254 |
| Actually billed | unknown |

An invalidated attempt is kept, attributed and counted in the attempt total. The provider invoice was not obtained, so the actually billed amount is unknown rather than zero.

## Limits

- n = 3 per cell; no significance claim is made and none should be inferred.
- One real clip of 6.91 s. Real-footage coverage is a single sample, not a distribution.
- Semantic review is single-reviewer, not an independent double review.
- T03's negative-evidence limitation (P2's sparse sampling for F03.3) is still awaiting independent review; both the original three-fact and restored four-fact results are preserved and the frontier still uses the original.
- CZ-tool0 is a reliability diagnostic only. It does not replace CZ and does not negate a competitor's legitimate advantage on the original front.
- This is a baseline-coverage preview, not the full 117-run matrix, and not evidence that any product has general video-understanding superiority.
