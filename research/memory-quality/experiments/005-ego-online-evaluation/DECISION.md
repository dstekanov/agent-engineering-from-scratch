# 005 · Applicability and contribution decision

**CONDITIONAL GO** for a narrow clarification of what a live result covers and how it can be reused when creating a golden case. The [measured evidence](RESULTS.md) justifies the question. The intended promise needs maintainer guidance before any design or implementation. No authorization for outreach. Preserve growth handling, rate limits, segment closure and intentional suffix coverage. No justification here for unconditional retries, a new service or a general schema migration.

## What a consumer can establish

The [recording path](ARCHITECTURE.md#records-and-alternatives-already-present) combines a current session/metric value, a representative trace ID and an hourly run containing individually identified results. In these Jev runs, the ordered turn IDs and some text identify the selected behavior. Upstream already captures more than a session-level scalar. An invocation ID identifies a turn whose contents can still change. A judge identifier helps compare configurations. Neither establishes the exact evidence sent.

|Question|Available evidence|Remaining ambiguity|
|---|---|---|
|Did the trace change?|Keep successive span views or exports. A reopened session can still be marked scored. A later completion time is a useful hint.|Event time can predate delivery. The score timestamp precedes the call. One present-day summary cannot reconstruct the old tree.|
|What was covered?|Ordered Jev run turns, user and answer text, per-turn decisions. Compare with the then-current full export to infer F's exclusions.|Explain can reorder or clip. The current trace may differ. Count alone cannot identify selection or per-metric filters.|
|Did relevant input change?|D's IDs no longer match. B and C are distinguishable with a separately retained baseline. F-out and G controls prove some changes are immaterial.|No complete input identity or explicit applicability flag found on the tested read paths. Same IDs, timestamp ordering, scalar equality and the scored flag are insufficient.|
|Can a historical score be trusted?|Keep it as a record of a past evaluation under its original selection and judge. E's two result IDs survive the tested restart.|Current evidence cannot automatically be attributed to a past call. Missing history, configuration or retained evidence makes comparison unknown. S1 demonstrated why promotion time matters.|

A response can be historically authentic while unsuitable to support a present claim. Applicability describes whether the same configured metric would see the same effective inputs. It says nothing about the truth of the claim, whether a stochastic judge would repeat itself, or the completeness of unobserved events.

## Alternatives after measurement

Conceptual comparison only. False alarms mean a change reported with equal effective input. Misses mean treating different effective inputs as the same. Costs are qualitative relative to already converting a session. All options assume that independently detected differences consume zero judge calls unless policy separately approves a new evaluation.

|Approach|Correctness, false alarms and misses|Determinism, compute, storage and privacy|Compatibility, growth, cost and replay|
|---|---|---|---|
|Invocation count|Detects E. Misses equal and decreasing B/D. Growth can leave a metric unaffected after filtering.|Stable for the same conversion, constant comparison and one integer. Minimal exposure.|Native historical default, inexpensive gate. Keeps current growth policy. Insufficient for promoting an exact reference.|
|Span IDs or revisions|A and G-extra overflag. An ID alone misses replaced content. Revisions over all spans flag F-out.|Requires stable identities, ordering rules and linear set comparisons or maintained revisions. Sets expose identifiers.|Additional mapping for older data and replay IDs. Can trigger unnecessary checks. Keep growth separate.|
|Trace snapshot|Can reconstruct old sources with complete immutable contents and configuration. Raw equality overflags G and F-out. External context or changed rendering can still be missed.|Snapshot identity is simple, retention and reconstruction expensive. Greatest raw data and purge burden.|Older runs lack snapshots. Useful for forensic replay if retained, excessive for simple equality. No effect on growth entitlement.|
|Invocation IDs|Shows D and F coverage. Misses B/C. Regenerated IDs can differ with equal input.|Ordered list proportional to selected turns, modest identifier exposure. Requires stable conversion.|Already useful for Jev. Reuse run details. Correspondence across replay versions needs alignment. No automatic spending.|
|Canonical evaluator-input fingerprints|Detect exact material changes under the same transformations. Wrong canonicalization can erase order or flag serialization noise. Equal payloads can come from different evidence histories.|Requires versioned rendering and linear work in actual bytes. Compact digest. Equality can leak membership, especially for predictable data. Enforce tenant scope, retention and access limits.|Old results remain unknown. Compare locally before reuse, preserve E's growth and all caps. Distinguish actual vs reference and intentional model changes in replay.|
|Explicit coverage metadata|Can name selection, exclusions and skips without binding values. Stable IDs still miss late outcomes.|Linear in selected IDs or larger for exclusions. Exposes identifiers and potentially sensitive reasons.|Use existing turns first. Additional fields need compatibility handling. Useful to audit costs and replay alignment, weak alone for freshness.|
|Linked revisions|Distinguishes reruns, replacement and historical use. Links alone miss edits between runs. Creating a revision per arrival overflags noise.|Needs stable ordering and transaction semantics. Grows with history, increases correlation and deletion risks.|E already has run history. Backfill uncertain. Useful for longitudinal comparisons. Additional calls and durable spend must remain separately controlled.|
|Native views, references and replay|Combine run details, current export, judge key, existing labels and golden cases. Supports manual mismatch checks. S1 rules out assuming a golden snapshot equals original input.|Existing reads plus retained exports. Reconstruction and storage proportional to retained data. Protect exports as sensitive trace content.|Best immediate fit. No migration. Offline algorithms need no paid inference. New judged replay consumes budget and answers a different question.|

## Smallest next step

Use the existing ordered result and conversion views. For a consumer that can observe both evaluation and current inputs, keep the comparison in that consumer under its existing data controls. Without a trusted baseline, report that applicability is unknown. Require a review of the current evidence before adopting an old score as truth. The study's external capture is acceptable for synthetic data. Do not log production judge bodies merely to recreate it.

A possible future comparison at the point of reuse would need four separate decisions. The existing [online path](ARCHITECTURE.md#eligibility-coverage-and-cost) separates sampling, reservation and dispatch. Its early count check currently also ends the decision for many changed inputs. No distinct per-score freshness decision was observed.

```mermaid
flowchart TD
    original[Original selected evidence and judge settings] --> baseline[Retained comparison basis if available]
    current[Current trace and same metric] --> project[Select and transform locally]
    baseline --> compare{Comparable?}
    project --> compare
    compare -- No --> unknown[Unknown]
    compare -- Yes --> equivalent{Same effective input?}
    equivalent -- Yes --> currentScore[Applicable to this input]
    equivalent -- No --> history[Historical, input changed]
    unknown --> policy{Review or request another score?}
    history --> policy
    policy -- Review --> hold[Keep history without a call]
    policy -- Request --> gate[Existing eligibility, sampling and budget]
    gate --> dispatch[Dispatch only if admitted]
```

1. Detect a difference against an observed, comparable baseline. Include effective ordered turns, pairing, reference, earlier context, masking, clipping, question, model, aggregation and scoring revision as appropriate. Treat unavailable inputs, changed semantics and incomplete request groups as unknown.
2. Represent the old result as applicable, historical with changed input, or unknown. Preserve its original verdict and identifiers. A changed result need not mean a worse answer.
3. Decide independently whether the owner's use needs a new evaluation, human review or abstention. Respect completed segments and avoid changing historical series merely because more spans arrived.
4. Apply rate and budget limits only when another evaluation is requested. Keep existing growth eligibility. S2 merits an independent accounting review before considering expansion of paid work.

This is a conceptual comparison, without a proposed wire format. The next research action is a blinded synthetic promotion study with independent evidence labels, clipped and redacted results, mixed metrics, pending turns and capped coverage. Include one case with identical final visible text but different durable state. Treat unavailable originals as unknown. Seek agreement on whether online scores are historical samples only or intended for reuse against current evidence before proposing a code change. Recheck prior work first. Keep the restart finding separate.

## Independent evaluation of autonomous memory maintenance

[Existing tools](ARCHITECTURE.md#what-the-evaluator-sees) can judge a recorded argument or compare it with a reference. [Cases, replay and offline comparisons](ARCHITECTURE.md#records-and-alternatives-already-present) support regression work. These capabilities do not give EGO direct access to independent truth or storage state. An emitted execution result is distinguishable from model text in Jev input, yet a sender can supply both. No authenticity or causal learning measurement was performed.

|Decision|Independent observations required|Validation boundary|
|---|---|---|
|Create or update|Prior search, stable target, source IDs and versions, proposed delta, precondition, tool result and independent read-back|Check duplicates, authorization, concurrency, preserved evidence and exact durable state. Judge whether novelty and stated reasoning are supported.|
|Consolidate or link|All inputs, relation direction, scope, retained contradictions, source lineage and resulting graph|Validate edges, provenance and lifecycle effects mechanically. Use a rubric or reviewed reference for semantic fit.|
|Retire or refute|Counterevidence, old dependencies, intended affected set, persisted transitions, later retrieval and audit access|Verify invalidation and collateral loss against an oracle. Judge whether the explanation addresses counterevidence. See [004](../004-relation-aware-memory-refutation/RESULTS.md).|
|Reuse|Later independent task, applicable evidence, what was retrieved, what was actually used and verified outcome|Separate retrieval from correct application. Compare paired tasks and evaluate missed changes as well as redundant work.|

Instrument one bounded operation with trace, session, call and evidence identities, timing, failures, expected postconditions and versioned before/after facts. Use trusted tool or storage observations, independent of the model's report. Emit supported calls, results and evidence documents. Retain a completion signal at the workflow level and verify coverage before scoring. An arbitrary attribute is insufficient, as G shows. The C checks are synthetic executions inside one turn. Their arrival does not prove the answering model had seen them. Keep evidence available **when deciding** separate from evidence learned **after execution**. A well-grounded answer and an eventually durable write are different judgments.

Score factual correctness against independent labels, support against the evidence available at decision time, and reuse quality on later tasks. Use separate custom Jev questions or rubric metrics where suitable, supported reference comparisons offline, and measured durable outcomes for execution. Text and trajectory agreement alone did not distinguish the mismatched S1 baseline. For long workflows, explicitly check joins across traces and selected windows. EGO can assess a complete recorded workflow only to the extent its metric actually receives the necessary context.

**Decision for autonomous use.** Retain deterministic validation of permissions, invariants, persistence, provenance, chronology and state transitions. Use EGO for sampled assessment, triage, regression comparisons and human review. Before replacing any independent verifier, measure error rates against independently adjudicated synthetic cases, including misleading self-reports, contradictory tools, missing evidence, delayed failure, replay version changes and unseen follow-up tasks. Measure abstention and agreement per action and failure type, plus cost under the true sampling policy. No autonomous memory system was changed or tested.
