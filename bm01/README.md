# VisuReach-BM01 Complete Research Archive (`checkpoint-03-spatial-demand-candidate`)

This directory provides a complete, self-contained archive of **VisuReach-BM01** up through **SO-02 Spatial Demand Execution**, designed for full offline analysis and continuation without access to historical local disks.

## Contents
- `observations/`: Sanitized per-call receipts, timings, resource footprints, image metadata, and checkpoint evaluation ledgers for all **56 real Agent runs** (`round1` = 20, `round2_batch1` = 10, `system_b2` = 21, `so01` = 5).
- `evaluations/`: Complete 7-dimension metric JSON/CSV suites, AUBC/AUBT curve data, Pareto frontiers, CR-08 parity/benchmarks, SO-01 preflight/acceptance, and SO-02 semantic decomposition, cache audit, and 6-trace offline replay data.
- `reports/`: All phase reports, including `SO02_OFFLINE_REPLAY_REPORT.md`, `SO02_SUPPLEMENTARY_PERFORMANCE_AND_CACHE_AUDIT.md`, `SO02_PRODUCT_PERFORMANCE_SUMMARY.md`, and `SO01_EXPERIMENT_REPORT.md`.
- `protocols/`, `plans/`, `locks/`: Frozen `2.0.1` evaluation protocol, metric specs, version locks, and the `SO02_EXPERIMENT_PLAN.md` pending user budget approval.
- `corpus/`: All **8 synthetic controlled videos (`M01`–`M08`)**, `TASK_MANIFEST.public.json`, and Wikimedia source instructions for `M09_real_bottle_flip`.
- `evaluation_sealed/`: Path-sanitized `EVALUATION_LOCK.json` (`never_expose_to_observation_agent_at_runtime: true`) enabling deterministic re-execution of `analyze_bm01.py`.
- `tools/`: Portable runners, statistical analyzers, plotters, regression tests, and offline trace replay harnesses.
- `RAW_TO_PUBLIC_MAP.json` & `MISSING_AND_EXCLUDED_MATERIALS.md`: Complete SHA-256 lineage and exclusion accounting.
- `research/isi-integration/`: [ISI-01/02 integrated candidate](research/isi-integration/README.md), Windows SDK acceptance, complete-product offline replay and the pending paid-experiment plan. The frozen checkpoint remains available at its original commit.
