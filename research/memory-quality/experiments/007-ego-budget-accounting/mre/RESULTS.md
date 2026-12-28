# 007 MRE · Offline verification of five executions

**All three primary trials reproduced the accounting discrepancy and the admission difference.** All three independent-session controls preserved spend. These are new measurements from the standalone comparison frozen at `70f898b`, separate from the [published BR matrix](../RESULTS.md). Verification used only the completed Dec 28 records.

[Receipt](receipt.json) · [Evidence inventory](ARTIFACTS.md) · [Environment](environment.json) · [Accounting and regression design](ACCOUNTING.md)

## Measured outcomes

The expected amount is the number of answered Jev requests observed before intervention, which matched the settled live meter in every arm. All measurements below are per trial. “After” is the reading before the follow-up, with the control still running.

|Primary arm|Requests per pass|Live spent|Expected after|Observed after|Probe decision|Total requests|Final meter|
|---|---|---:|---:|---:|---|---:|---:|
|A · same session|1 + 2|3|3|2|None|3|2|
|B · uninterrupted|1 + 2 + 3|6|6|6|Skipped for `budget`|6|6|
|B · restarted|1 + 2 + 3|6|6|3|Admitted|7|4|
|C · separate sessions|1 + 2|3|3|3|None|3|3|

A retained two distinct result IDs but only one session row costing two calls. C retained rows costing one and two. C matches pass count and volume. Its second input necessarily has a distinct session identity, trace IDs and wording. No restart changed the recorded provider count, projected rows or result IDs.

Both B systems started with the same caps, profiles, sampler settings, sender share, four OTLP payload hashes including the probe, six ordered pre-probe request hashes, observed reservations of 3, 1 and 1, and matching pre-probe counters and row contents. The first three passes targeted ledger. The new parcel profile had no learned cost on either side. The control recorded one budget skip with no seventh dispatch. The restarted server reserved three, sent one and settled one. **Seven** measures cumulative dispatches, **four** the final meter. The refusal did not expose an estimate. A cold estimate of three follows from the [pinned implementation](ACCOUNTING.md#why-admission-changes).

## Secondary observations

- **Tokens, one paired run.** Each arm had three Jev and six judge requests. The stub reported 100 tokens per judge response. Growth restored 400 of 600 tokens and two of three calls. Independent sessions restored 600 and three. No monetary cost was measured.
- **Sender, one paired run.** One fictional named sender had a fixed half share of 12 calls. Both systems still had global room for three. The uninterrupted one skipped for budget at six. The restarted one showed three globally and sent a seventh request. The projected rows identify the sender. The share effect is inferred from the controlled decision. The JSON contains no direct per-sender balance. This differs from the historical two-sender automatic-share test.

## Execution summary

|Record|Mode|Driver seconds|External wall seconds|Exit|Outcome|
|---|---|---:|---:|---:|---|
|[trial1](evidence/trial1.txt)|Observation|39.166|39.64|0|DEFECT_REPRODUCED|
|[trial2](evidence/trial2.txt)|Observation|38.971|39.47|0|DEFECT_REPRODUCED|
|[trial3](evidence/trial3.txt)|Regression check|39.084|39.55|1|DEFECT_REPRODUCED|
|[tokens](evidence/tokens.txt)|Optional|14.042|14.50|0|DEFECT_REPRODUCED|
|[sender](evidence/sender.txt)|Optional|25.999|26.44|0|DEFECT_REPRODUCED|

All five reported COMPLETE. Trial 3's exit 1 is the intended invariant failure. All 28 EGO child exits were zero. No unexpected execution failures in this collection. Median primary time was 39.084 seconds, excluding compilation. Runs overlapped on one host. Recorded start and finish times span 15:29:31.856174–15:30:11.024162 UTC on December 28, 2026. Driver durations exceed the timestamp differences by less than 4 ms. The timer starts before the UTC start and stops after the UTC finish. External process timing includes additional overhead.

## Limits

This review independently recomputed the recorded measurements. It provides no separate machine, live rerun, later EGO release, production prevalence or billing evidence. One binary served both the original pin and main as observed at execution. Sampling state and process counters reset on restart. The fresh probe profile, sufficient sampling capacity and explicit skip reason isolate the tested admission difference. They cannot establish equality of all internal state. The within-day evidence says nothing about timezone offsets, purges, interruptions, interactive charges or sample-counting policy.
