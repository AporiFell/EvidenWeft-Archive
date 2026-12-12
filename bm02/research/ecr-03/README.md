# ECR-03 · Atomic Claim Store

Engineering-verified experimental tool that turns publishing an atomic proposition into a tool call, then two
frozen real observations (A baseline → B claim store + protocol).

Read in this order:

1. `DESIGN.md` — mechanism, determinism boundary, pre-registered rubric
2. `ENGINEERING_PREFLIGHT.md` — deterministic §7 verification (zero paid calls)
3. `EXPERIMENT_RESULTS.md` — four-layer verdict, measurements, confound
4. `ATOMICITY_EVALUATION.json` / `SEMANTIC_EVALUATION.json` — per-claim offline review
5. `CLAIM_LEDGER.json`, `CLAIM_QUERY_TRACE.json`, `CLAIM_DEPENDENCIES.json` — what the store held
6. `REUSE_ANALYSIS.md` — whether and how stored propositions were reused
7. `PERFORMANCE_BREAKDOWN.json` — claim-tool cost separated from vision-tool cost

Result: ENGINEERING_PASS → ADOPTED → QUALITY_FAIL (atomic pass rate 0.579 against a pre-registered 0.8
threshold, while semantic correctness of stored claims is 1.00) → fourth layer not reported.
