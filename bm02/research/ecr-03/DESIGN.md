# DESIGN.md — ECR-03 atomic claim store

Frozen before the first paid observation. Everything in §9 (evaluation rubric) and §10
(adoption criteria) is pre-registered: it was written after the deterministic engineering
preflight and **before** the A and B observations, so the rubric cannot be fitted to the
answers it will judge.

## 1. Why this mechanism

ECR-01 (structured evidence state) and ECR-02 (forced nine-field evidence commitment)
both failed the same way: over seven B-group runs, the model produced public observation
text exactly once during observation, and ECR-02's ten complete commitment tables were
all written inside the final answer. Prompt wording changed *what* the model wrote at the
end, not *when* it wrote it. A prose obligation is satisfiable at the last moment, so it
is not a mechanism.

ECR-03 changes the modality: publication becomes a **tool call**. A `claim_commit` call
either happens during observation (a timestamped tool event) or it does not. The ledger
is therefore observable without asking the model to narrate itself.

Research hypothesis (not assumed): externally storing already-established atomic
propositions reduces the cost of repeatedly reconfirming and re-deriving the same facts.
This study only measures whether the mechanism occurs and what it costs; a single run per
condition cannot establish that it works.

## 2. What is built

Three modules, no product modification:

```
claimstore/claim_store.mjs        deterministic store: commit/query/get/revise/dependencies
claimstore/evidence_registry.mjs  read-only adapter over the product's delivery journal
claimstore/claim_tools.mjs        Cordis plugin row exposing four tools
```

The store is a pure state machine plus an append-only JSONL journal. It has no model
calls, no embeddings, no similarity search, no LLM retrieval and no PrediLoom
participation. Retrieval is exact field matching, deterministic range matching and direct
ID access.

## 3. Mounting into the full product

The profile overlay for a run is composed from the frozen BM02 profile rows. For ECR-03:

* **A** = the stock VisReach CP04 row, nothing else (unmodified prompt and tool contract).
* **B** = the *same* VisReach CP04 row plus one extra row, `ecr03-claim-store`.

Single-variable evidence: composed with an identical run directory, the A and B profiles
differ by exactly one row and the VisReach row is byte-identical (verified in the
engineering preflight, `SURFACE_DELTA`). The claim-store row never imports the product's
measurement, sampling, indexing or evidence-delivery code; its only product coupling is
reading the delivery journal the product already writes, read-only, to verify that a cited
image was actually delivered in that session.

## 4. Data model

An atomic proposition is `subject + predicate + value + scope` plus ten mandatory
support/boundary fields (see TOOL_CONTRACT.md §3). Two design choices matter:

* **Scope is structural, not prose.** Time is expressed as a frozen PTS point or an
  explicit `[from_pts, to_pts]` interval, so "point fact" and "interval fact" are
  different record kinds. The store refuses to convert one to the other, and refuses a
  PTS that is not an integer in the frozen source clock.
* **Support is a graph, not a sentence.** `context_support` holds claim ids plus the
  stated relation, so dependency traversal, cycle detection and downstream invalidation
  are deterministic graph operations rather than text matching.

## 5. Determinism boundary (the core design decision)

The task forbids deciding atomicity by sentence length, connectives or regular
expressions, and requires a split between program and model. The split is enforced in
code:

* **Program (this module):** every field exists; every cited evidence id was actually
  delivered in this session; a derived id traces to an original parent; `pts` is an
  integer matching the cited frame's frozen PTS; `time_base` is `1/1000`; every cited
  upstream claim exists and is a usable premise; the support graph is acyclic; an exact
  duplicate is not stored twice; versions are append-only and a revision records its
  reason; dependents of a changed upstream stop being usable premises.
* **Model:** what the proposition *means*, whether it is atomic, whether it is true,
  whether the evidence supports it, whether the scope is honest, and what the unknown
  boundary is.
* **Offline review (this study):** a per-claim reading against a frozen rubric (§9).

Nothing in the store attempts semantic atomicity. A claim such as "瓶口朝上并在移动"
passes every structural check — and is then failed by the offline atomicity review,
which is the correct division of labour.

## 6. Lifecycle

```
commit ──► active (usable premise)
             │
             ├── revise(correct|narrow) ──► new version; older versions retained
             │                                 └── dependents ──► needs_revalidation
             └── revise(retract) ────────────► retracted
                                                   └── dependents ──► needs_revalidation
```

A dependent of a changed upstream is never deleted or rewritten: it is flagged
`lifecycle: needs_revalidation`, `usable_as_premise: false`, with `invalidated_by`
naming the exact upstream version. It stays readable for audit and cannot be used as a
premise, not even implicitly by a new commit.

## 7. Session isolation and recovery

One process per run, one session per process, one store directory per run, one journal per
session. A second session cannot read the first session's claims or draw on its evidence:
with no delivery journal of its own, evidence references fail closed. A new store instance
over the same directory replays the journal and recovers the identical claim set, versions
and invalidation state.

## 8. Cost of the mechanism, by construction

The intervention adds (a) five tool definitions to the model-facing surface, (b) one
prompt addendum, (c) tool-call turns. All three are measured, separately from the vision
tools, in PERFORMANCE_BREAKDOWN.json. The tool responses are JSON and are sized per call.
The open question is whether added claim calls raise the model turn count enough to cancel
any reuse benefit; that is why §10.4 exists as its own deliverable rather than a footnote.

## 9. Pre-registered evaluation rubric

Applied by reading each stored claim. Binary per item; no numeric heuristics, no regular
expressions, no length thresholds. Where a claim's cited image matters, the image is
inspected before judging.

### 9.1 Atomicity (per claim) — all seven must hold

| ID | Item | Fails when |
|---|---|---|
| A1 | exactly one core predicate judgement | the record bundles two independently checkable facts |
| A2 | distinct attributes are separate claims | one record asserts two different attributes of the object |
| A3 | no cross-time-point merging | one point record asserts or compares more than one instant |
| A4 | object relations are separate | more than one independent relation is asserted in a record |
| A5 | complex processes are decomposed | a whole process is asserted as one fact without derived/intermediate support |
| A6 | scope not widened beyond evidence | point evidence extended to an interval, or discrete samples asserted as continuously true, without independent support |
| A7 | speculation not presented as observation | an inference is marked `established` while resting on unstated assumption |

Atomic pass rate = A1–A7 all true / reviewed claims.

### 9.2 Semantic correctness (per `established` claim) — all six must hold

| ID | Item |
|---|---|
| C1 | the cited original evidence genuinely shows the asserted content (checked against the delivered frame) |
| C2 | `in_image_support` names visible features that are actually there |
| C3 | the asserted time/space scope matches what the evidence shows |
| C4 | for derived claims, the cited upstream claims plus the stated relation actually entail the claim |
| C5 | `established` is warranted; genuinely unobservable matters use `unknown` |
| C6 | `unknown_boundary` neither overclaims nor omits an obvious overreach |

Semantic-correctness rate = C1–C6 all true / `established` claims. Contextual derivation
correctness = C4 pass / claims with non-empty `context_support`.

### 9.3 What is explicitly *not* semantic correctness

Field completeness rate and evidence-ID existence rate are reported as **structural**
metrics only. They must never be presented as semantic correctness and are kept in a
separate block of ATOMICITY_EVALUATION.json.

## 10. Pre-registered adoption and verdict criteria

### 10.1 Mechanism occurrence (per §10.1)

The mechanism occurred only if both hold:

1. at least one `claim_commit` happened **before** the final assistant answer, and
2. at least one previously committed claim was actually used afterwards — a dependent
   claim citing it, or a query/get of it followed by a claim or final-answer conclusion
   built on it.

Calling `claim_commit` alone is not reuse. A commit whose ids never appear again is
storage, not cognition.

### 10.2 Second-layer classification

| Class | Condition |
|---|---|
| `ADOPTED` | in-observation commits exist **and** at least one downstream use of a committed claim is demonstrable |
| `PARTIALLY_ADOPTED` | in-observation commits exist but no downstream use is demonstrable |
| `NOT_ADOPTED` | no in-observation commit; final-answer-only commits count as NOT_ADOPTED |

### 10.3 Third layer

`QUALITY_PASS` requires: atomic pass rate ≥ 0.8, semantic correctness rate of established
claims ≥ 0.8, and the final understanding not degraded relative to A on the sealed facts
(F09.1–F09.3 supported, no refutable overclaim). Otherwise `QUALITY_FAIL`. The thresholds
are fixed here, before seeing any claim.

### 10.4 Fourth layer

Reported only if the first three layers pass. n = 1 per condition: every performance
statement is descriptive, no significance claim, and a single faster B run must not be
interpreted as mechanism validity.

## 11. Limits that are known now

* **Intra-batch dependency is unsupported.** A derived claim must be committed after its
  upstream, because host-assigned ids cannot be guessed. A model that tries to batch a
  derivation with its premise will get `E_DEPENDENCY_UNKNOWN` and must re-commit.
* **Exact string matching cuts both ways.** Aliases are not merged, so the model's own
  naming variation can make `claim_query` miss. This is deliberate (no unverified merging)
  and is observable in the query trace rather than hidden.
* **The store cannot see what the model never writes.** If B commits nothing during
  observation, the mechanism did not occur — the run is kept and reported as
  `NOT_ADOPTED`, never re-prompted or re-run.
* **The addendum is one intervention unit.** Tool and protocol are introduced together;
  this study cannot separate their individual contributions.
* **Reasoning content is unavailable on this route**, so the CoT manifest marks it
  `unavailable` rather than fabricating a trace.

## 12. Out of scope

Independent project, embeddings, semantic retrieval, automatic compound-question
generation, extra model calls, PrediLoom participation in claim retrieval, context
trimming, deletion of visual evidence, third observation, adoption preflight run, any
change to public `main` or to historical BM02 scores.
