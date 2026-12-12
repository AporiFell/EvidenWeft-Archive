# REUSE_ANALYSIS.md — ECR-03 cognitive reuse (condition B)

All values are read from `CLAIM_LEDGER.json`, `CLAIM_QUERY_TRACE.json`,
`CLAIM_DEPENDENCIES.json` and `evaluation/EXTRACT.json`. Times are wall-clock seconds
from process start, as recorded in the host receipts.

Run: `T09_real_bottle_flip__B__R1` · state `completed` · route verified · 393.14 s ·
31 tool calls · 25 model steps · one turn.

## 1. Did the mechanism actually happen? (task §10.1)

| Required record | Observed |
|---|---|
| first claim commit time | **288.4 s** (event #120), i.e. 73 % of the run, 70 s after the last vision call |
| commits during observation | **5** — all before the final answer (event #149) |
| claims existing before the final answer | **19 / 19** |
| query / get / dependency calls | **0 / 0 / 0** |
| later tool requests or derived claims that actually cite an established claim | **13 unique dependency edges**, 10 distinct upstream claims used by later commits |
| meaningful observation or derivation after the first commit | no new **visual** observation (last vision call at 218.2 s, first commit at 288.4 s); 3 further commit batches, 1 revision and 1 corrected re-submission of structurally rejected claims |

Against the pre-registered criterion in DESIGN.md §10.1 — in-observation commits **and**
at least one downstream use — both conditions hold, so the mechanism occurred.

### What the shape of the mechanism is, honestly

The committed sequence is not "observe one thing, publish it, observe the next". All
visual work finished at 218.2 s; the model then wrote the whole proposition set between
288.4 s and 367.5 s, and answered at the end. What changed relative to ECR-01/ECR-02 is
that publication did **not** wait for the final answer: it became a tool event with a
timestamp, so the ledger exists before the answer exists.

So the mechanism that occurred is **externalised record-building and explicit dependency
citation**, not interleaved observe→commit→observe. That distinction matters for the
research hypothesis and is not softened here.

## 2. Reuse evidence (task §10.3)

### 2.1 Per-claim reads and citations

`claim_get` and `claim_query` were never called, so **every claim has read count 0**. The
task explicitly allows this ("如果当前上下文已经包含完整有效的命题，则可以直接引用其 ID，无需
为形式要求额外调用工具"), and the §6 protocol told the model so. Reads are therefore not
the reuse signal here; the dependency graph is.

| claim | used as premise by | citation count (/as premise) |
|---|---|---|
| P05 | P18 | 2 (1 premise) |
| P06 | P18 | 2 |
| P07 | P18, P19 | 2 |
| P08 | P13 | 2 |
| P09 | P10, P16 | 4 |
| P10 | P14, P16 | 5 |
| P11 | P15 | 3 |
| P12 | P15 | 3 |
| P14 | P17 | 3 |
| P15 | P17 | 2 |
| P13, P16, P17, P18, P19, P01–P04 | — | final-answer mention only |

### 2.2 Derived conclusions that directly reuse existing propositions

13 unique edges (recorded in `CLAIM_DEPENDENCIES.json`):

```
P09 → P10  extends the same upright orientation to the last frame
P08 → P13  starts the no-catch interval
P10 → P14  same final frame and same bottle
P11 → P15  left-hand position supports no visible grip
P12 → P15  right-hand position supports no visible grip
P09,P10 → P16  upright orientation at both ends of the settled interval
P14,P15 → P17  base/support outside frame + no visible grip → cause unconfirmable
P05,P06,P07 → P18  absence in gap + re-entry blur + descending blur → apex/rotation unconfirmable
P07 → P19  descending blur → no hand reaching into it
```

P17 and P18 are genuine compositions: each is a claim that could only be written after
other claims were established and cited. That is the "use a stored proposition to form a
new one" behaviour the study was looking for, and it happened **before** the final answer.

### 2.3 Equivalents, duplicates, re-investigation, correction

| Item | Observed |
|---|---|
| repeated equivalent claims | 0 rejected as `E_DUPLICATE_CLAIM`; no exact duplicate was submitted |
| structurally rejected submissions | 4, all `E_DEPENDENCY_UNKNOWN` — the model cited ids (`P10`, `P12`, `P13`) that were in the same batch and therefore did not exist yet |
| what happened next | the model re-submitted exactly those claims in the next call, after the ids existed (t=317.0 s), and they were accepted |
| legitimate correction | P18 v1→v2 `revise(correct)`: scope narrowed from an interval-wide absence claim to the enumerated inspected frames, with the reason recorded verbatim ("The interval scope was broader than the discrete samples…") |
| invalid repeated confirmation | none observed |
| re-investigation of an established claim | 0 — no vision tool was called after the first commit, and no claim was re-observed |
| concrete reason for any re-investigation | not applicable |

The revised P18 is the clearest evidence that the tool changed behaviour rather than
decorating the answer: the model noticed its own scope was wider than its samples,
returned to the store, and narrowed the stored proposition with a stated reason.

## 3. Tool read vs actual use

The task requires distinguishing "reading a proposition with a tool" from "actually using
it to form new understanding". In this run the distinction is easy and the result is
unflattering to the retrieval side:

* **tool reads: 0** — the retrieval operations (`claim_query`, `claim_get`,
  `claim_dependencies`) were never used.
* **actual use: present** — 13 dependency edges in which later propositions are built on
  earlier ones, plus 18 of 19 claim ids cited in the final answer.

So the mechanism that fired is write-and-cite. The store's retrieval half was never
exercised in a 6.9-second, single-session observation where everything already fit in the
context window. §9 of the task already anticipated this: whether external storage can
replace part of the history context is left to a later experiment.

## 4. Final answer use

The final answer cites 18 of the 19 claim ids (P07 is described in prose at the descent
step but not by id) and 18 evidence ids, and it repeats the claim-derived structure:
action order, final visible state, pixel facts vs inference vs unconfirmable, and one
correction record. The answer's "unknown" section is materially the same as the stored
unknown boundaries of P14/P17/P18/P15 — the store's boundary fields were actually carried
into the answer rather than being a separate formality.

## 5. Assessment

* Mechanism occurrence: **occurred** (in-observation commits and downstream citation).
* Second layer classification: **ADOPTED** — per the pre-registered criteria
  (in-observation commits **and** demonstrable downstream use).
* Caveats recorded, not hidden: commits were batched after observation finished;
  retrieval tools were unused; the reuse is citation-of-ids within one context, not
  recall from storage across a long session.
