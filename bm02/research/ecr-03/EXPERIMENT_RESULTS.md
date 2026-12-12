# EXPERIMENT_RESULTS.md — ECR-03 atomic claim store

Both observations completed normally. `n = 1` per condition: everything about speed, cost
and resources below is **descriptive for these two runs only**. No significance is
claimed, and a single faster or slower run is not evidence that the mechanism works.

## 1. Verdict (task §13)

| Layer | Verdict | Basis |
|---|---|---|
| 1 · engineering | **ENGINEERING_PASS** | 19/19 host-integration cases in B and 2/2 surface cases in A, zero paid model calls during preflight; surface delta is exactly the five claim tools; unit tests 25/25 (`ENGINEERING_PREFLIGHT.md`) |
| 2 · adoption | **ADOPTED** | 5 commits / 19 claims during observation, all before the final answer, plus 13 dependency edges in which later claims are built on earlier ones (`REUSE_ANALYSIS.md`) |
| 3 · quality | **QUALITY_FAIL** | semantic correctness of established claims **1.00 (19/19)** and final understanding intact, but the pre-registered atomicity threshold is **not** met: **0.579 (11/19)** against a required 0.8 (`ATOMICITY_EVALUATION.json`) |
| 4 · performance signal | **not reported** | §13 reports the fourth layer only if the first three pass; they do not. The §10.4 overhead measurements are still recorded below because §10.4 requires them regardless |

One-sentence result: the tool solved the ECR-01/ECR-02 failure (propositions were
published before the answer, not inside it) and the propositions are semantically right,
but the model wrote rhetorically dense claims that bundle several facts, so the atomicity
requirement was not met.

## 2. Run validity

| | A (baseline) | B (claim store + protocol) |
|---|---|---|
| run id | `T09_real_bottle_flip__A__R1` | `T09_real_bottle_flip__B__R1` |
| started / finished | 18:17 / 18:20 (+08:00) | 18:22 / 18:28 (+08:00) |
| state / stop | `completed` / `{kind: completed}` | `completed` / `{kind: completed}` |
| route verified | yes (`deepseek-account` / `deepseek-flash` / max / 32768) | yes (identical) |
| prompt bytes / sha256 prefix | 664 / `3f79058c…` | 3053 / `aba14312…` |
| profile difference | — | exactly one extra plugin row |
| tool surface | 11 tools, 12 825 schema bytes | 16 tools, 19 092 schema bytes (+6 268 for the five claim tools) |
| turn count | 1 | 1 |
| model steps | 21 | 25 |
| tool calls | 22 | 31 |

Both runs are valid and comparable; the only profile difference is the claim-store row
plus the §6 addendum in the prompt.

## 3. Frozen-fact support (sealed rubric, denominator 3)

| Sealed fact | A | B |
|---|---|---|
| F09.1 early frames: translucent bottle with blue label near/held by a hand | supported | supported |
| F09.2 gesture tosses the bottle up, exits/nears the upper boundary, descends back to the foreground | supported | supported |
| F09.3 late frames: bottle upright and settled across consecutive timestamps to pts=6910 | supported | supported |
| **fact support rate** | **3/3** | **3/3** |
| refutable claims made | none | none |
| must-remain-unknown respected (apex trajectory, liquid volume, bottom contact surface) | yes, explicitly | yes, explicitly |

Both answers also refuse the two rubric refutables (exact 3D height / bounce count / liquid
volume; directly observed bottom-contact surface). B states the three unknowns as stored
propositions P14, P17 and P18 with explicit unknown boundaries, and the final answer
carries the same boundaries.

Neither answer asserts the unobservable rotation count that the reference description of
F09.2 mentions; both describe the visible toss, exit and return. That is the correct
reading of the fact plus its `must_remain_unknown` clause.

## 4. §10.2 metrics

| Metric | Value |
|---|---|
| structural validation pass rate (submitted → accepted) | 19/23 = **0.826** |
| claims rejected | 4, all `E_DEPENDENCY_UNKNOWN` (same-batch dependency), all re-submitted successfully |
| evidence-reference validity rate | 1.00 by construction (the store refuses unknown ids) — **structural only** |
| field-completeness rate | 1.00 by construction — **structural only** |
| **atomic pass rate (offline reading)** | **0.579 (11/19)** |
| **semantic correctness of established claims** | **1.00 (19/19)** |
| contextual derivation correctness | 1.00 (13/13 claims with upstream support) |
| claims failing atomicity | P01, P03, P04, P08, P11, P12, P14, P16 — every one fails only on A1/A2 "bundled facts"; none on A3–A7; none is factually wrong |

Atomicity was judged by reading each claim, never by length, connectives or a regular
expression. The boundary between "supporting descriptor" and "second predicate" was not
pre-specified in the frozen rubric, so `ATOMICITY_EVALUATION.json` reports both the
primary strict rate (0.579, used for the verdict, aligned with the task's own example that
a claim must not also contain "是否发生接触") and the alternative reading (0.895). The
verdict uses the primary reading; the sensitivity is disclosed rather than resolved
quietly.

## 5. §10.4 tool overhead, separated from vision time

| | A | B | Δ (B−A) |
|---|---|---|---|
| wall clock | 189.375 s | 393.140 s | +203.765 s |
| model wait | 180.202 s | 329.281 s | +149.079 s |
| vision-tool wall (union) | 7.363 s | 61.936 s | +54.573 s |
| claim-tool wall (union) | 0.000 s | **0.076 s** | +0.076 s |
| startup + unaccounted | 1.810 s | 1.847 s | +0.037 s |
| model steps | 21 | 25 | +4 |
| output tokens | 29 496 | 50 371 | +20 875 |
| input tokens | 50 416 | 55 475 | +5 059 |
| cache-read tokens | 609 536 | 1 027 584 | +418 048 |
| total tokens | 689 448 | 1 133 430 | +443 982 |
| proxy cost (CNY, peak estimate) | 0.406329 | 0.624399 | +0.218070 |
| CPU total | 18.328 s | 89.141 s | +70.813 s |
| peak RSS | 357.59 MB | 684.23 MB | +326.64 MB |
| images delivered / unique | 71 / 71 | 61 / 61 | −10 / −10 |
| evidence ids delivered | 88 | 68 | −20 |
| tool errors | 1 (`source_resample` fps+count) | 0 | −1 |

Claim-tool specifics (B): 6 calls, 5 `commit` + 1 `revise`, total **9 ms**, response
payload **9 675 chars**; journal **34 010 bytes** for 19 claims / 20 versions.

Context overhead of the mechanism: prompt +2 389 bytes, claim-tool schema +6 268 bytes.

### Confound that must not be silently corrected away

B called `video_open` with `analysis: "full"` (55.188 s); A used the default source
binding (1.063 s). That single voluntary choice accounts for **54.125 s** of the raw
wall-clock difference and for most of the vision-tool difference and cache growth. It is a
model choice inside condition B, not an effect of the claim tool. No correction is
applied to the reported numbers; the raw values and the confound are reported together.

With the opening equalised on paper only, B would be ~339 s vs A's 189 s, still slower, and
B still wrote ~21k more output tokens. So even after removing the confound the mechanism
in this run is not cheaper; and per §13 no performance signal is claimed.

### The turn-count question

The mechanism did add turns: 25 vs 21 model steps and 9 more tool calls, of which 6 were
claim calls. Whether this cancels the benefit of reuse cannot be answered from one run;
here there was no measured benefit to cancel, because the final understanding was already
at ceiling (3/3 facts for both conditions).

## 6. Understanding comparison

Both answers reach the same correct understanding: bottle appears held low (≈0.54–0.77 s),
raised above head height (≈1.34 s), released with an open hand (≈1.54 s), out of frame
(≈1.7–2.7 s), re-entering as an unresolvable blur (≈2.8–3.3 s), definitively upright from
≈3.4 s, settled upright to the last frame 6.910 s, hands hanging outside the bottle, bottle
base below the lower frame edge, support and cause unconfirmable. Both state the same
three unknowns. Understanding did not degrade under the intervention; it also did not
measurably improve, because A was already correct.

## 7. Limitations

* `n = 1` per condition. No significance, no effect size, no generalisation.
* The model chose different `video_open` depths (see §5), so the raw cost comparison is
  confounded by an in-condition choice.
* Reasoning content is unavailable on this route (`REASONING_TRACE_MANIFEST.json`), so the
  §11 CoT categories cannot be filled from thinking traces; behavioural evidence is used
  instead and labelled as such.
* The atomicity boundary interpretation is post-hoc in one specific respect (supporting
  descriptor vs second predicate) and is disclosed with both counts.
* One intervention unit: tool availability **and** protocol were introduced together; this
  study cannot separate their contributions.
* Retrieval tools were never used, so this run says nothing about store-based recall at
  scale.

## 8. What would change the conclusion

* Atomicity: a protocol or tool schema that forces one predicate per record (e.g. a
  predicate vocabulary that cannot express "position and relation") would plausibly lift
  the atomic rate above 0.8; that is a design change for a later study, not something to
  retrofit here.
* Adoption: a longer task where the claim set does not fit in context would test the
  retrieval half; the current task cannot.
* Performance: two or more repetitions with the same `video_open` depth would be needed
  before any timing statement, and even then `n` would be small.

## 9. Stop condition

Per §14, this study stops after the engineering verification and the two real
observations. No third run, no prompt retuning, no additional optimisation.
