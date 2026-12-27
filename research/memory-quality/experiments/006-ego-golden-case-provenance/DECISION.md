# Contribution decision · Golden case provenance

**CONDITIONAL GO for a small documentation and regression-test discussion. NO-GO for an automatic rejudge or a production fix on this evidence.** The [measured comparison](RESULTS.md) shows that a replay verdict can move when delivery timing changes. The [recorded-score baseline is deliberate](ARCHITECTURE.md#how-a-verdict-reaches-a-consumer). Its arithmetic and the observed lifecycle agree with the inspected implementation. The open question is what a consumer may infer about unchanged inputs.

## Recommended scope

Prioritize the P01/P02 matched pair. It needs one session, one late outcome and one fresh control per archive. Hold the service behavior, selected text, model, questions, final conversation and v2 requests constant. Show the first baseline, reference eligibility and paired verdict separately. Include P03 as a case where evidence changes without a scalar change. Reuse native run details and the existing golden tests. A minimal clarification would explain when adoption inherits a historical score and when an additional baseline replay is appropriate. The guide already suggests replaying the current version before a change. P01's identical v2 and v3 verify why that can help. A replay costs budget and cannot reconstruct missing history.

Keep two boundary questions separate. P25/26 show that a full 20-turn case may keep an earlier window. P30 shows that sharing metric names can qualify a shorter replay. Ask whether retaining the historical reference and permitting partial replay are intended before suggesting any semantic change. Do not conflate these with same-count late evidence or [restart accounting](../005-s2b-ego-budget-restoration/README.md).

## Alternatives and limits

|Consumer choice|Benefit|Failure or cost|
|---|---|---|
|Retain a historical score with explicit scope|Preserves history, cost and compatibility|Missing historical input remains unknown. Turn IDs and judge IDs alone miss changes.|
|Review the case, selected results and external postcondition before endorsement|Works without changing EGO. Can catch denied writes and unintended edges.|Requires a trusted observation. A manual add is itself an endorsement. A correction in truth does not replace the recorded comparison baseline.|
|Replay both versions against the same retained tasks|Measures a comparable pair when coverage, rendering and environment agree|Additional local or paid work subject to normal limits. Partial replays, changed policies and nondeterminism remain confounders.|
|Compare a per-metric identity at reuse, if already captured under suitable controls|Could distinguish unchanged, changed and unknown effective inputs without dispatch|Needs versioned selection, ordering, context, question, transformation and privacy rules. Existing cases lack the original bytes. Retaining raw production requests creates exposure.|
|Rejudge on every span or compare entire traces|Simple trigger|Duplicate and irrelevant telemetry, excluded turns and masking make it noisy. Unbounded repeat cost and historical churn are unjustified.|

**For memory maintenance**, check source preservation, exact state transitions and directionality independently. Compare claimed success, evidence available when answering, evidence available at scoring and the terminal postcondition as distinct facts. A high trajectory score can accompany a denied operation. A missing result can hide either outcome. Use the unknown state explicitly. These synthetic checks do not evaluate cognition, learning, production telemetry frequency, or a real judge's ability to understand memory operations.

Proceed only after owner review, renewed duplicate search and explicit authorization for any upstream communication. No upstream issue, PR, implementation or outreach was prepared or submitted.
