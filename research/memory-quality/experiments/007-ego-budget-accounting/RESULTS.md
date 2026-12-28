# 007 · Restart changes admission for the same workload

**Finding.** EGO reloaded three of six settled Jev calls after one session was scored at one, two and three turns. The process that stayed up refused the next eligible session. A restarted twin admitted it and sent one more request. A judge-token limit and both tested sender shares produced analogous differences. These are local dispatch differences. They establish neither production frequency nor a monetary loss.

[Protocol](PLAN.md) · [Corrections](CORRECTION.md) · [Additional controls](SUPPLEMENT.md) · [Architecture](ARCHITECTURE.md) · [Decision](DECISION.md) · [Evidence](ARTIFACTS.md)

## BR-14 · Matched admission test

Each pair uses the same OTLP bytes, config, pre-probe provider bodies and settled state. A stays up. B restarts once and receives exactly the same probe as A. All ordinary cases in this table use UTC. The estimates shown for accepted probes are observed at the response barrier. Refusals have a skip reason and zero provider requests. We cannot observe the denied estimate directly.

|Pair and limiting quantity|Limit|Pre-stop|B restored|B headroom|Probe HTTP A / B|B extra work relative to A|
|---|---:|---:|---:|---:|---:|---|
|[A](raw/run01/14-a.json.gz) / [B](raw/run01/14-b.json.gz) · Jev, growth|6|6|3|3|0 / 1|1 Jev call|
|[A](raw/run01/14-cold-a.json.gz) / [B](raw/run01/14-cold-b.json.gz) · unused parcel profile|6|6|3|3|0 / 1|1 Jev call|
|[A](raw/run01/14-small-a.json.gz) / [B](raw/run01/14-small-b.json.gz) · small cap|3|3|2|1|0 / 0|0|
|[A](raw/run01/14-split-a.json.gz) / [B](raw/run01/14-split-b.json.gz) · independent 1+2+3|6|6|6|0|0 / 0|0|
|[A](raw/run01/14-token-a.json.gz) / [B](raw/run01/14-token-b.json.gz) · judge tokens|12,000|12,000|8,000|4,000|0 / 3|4,000 synthetic tokens in two judge requests, plus one Jev call|

Every A refused with budget. In the main B arm, the probe reserved three, dispatched one, settled one, and left the meter at four of six. The independent ledger counted seven including prehistory. The probe on an unused profile keeps both estimates cold, so resetting the learned estimate cannot explain the advantage. Conversely, the cold estimate of three prevents the small-cap B from using its one apparent spare unit. The judge pair used 2,000 tokens per judge response and a nonbinding 100-call Jev cap. Its B ledger reached 16,000 reported tokens at a displayed 12,000. Synthetic costs were fixed independently of prompt length.

```mermaid
flowchart TD
    A[One session at one then two then three turns] --> B[Six settled Jev calls at cap six]
    B --> C[Keep running with six spent]
    B --> D[Restart from latest cost of three]
    C --> E[Same probe refused for budget]
    D --> F[Reserve three and send one request]
    E --> G[Six observed calls]
    F --> H[Seven observed calls and four displayed]
```

## Scenario register

PASS indicates that the specified primary comparison was observed and checked. It makes no assertion that the product behaved correctly. Each daytime comparison agreed across three revised runs and a separately built replay. Values are per trajectory. A slash between spend units denotes Jev calls / judge tokens.

|BR|Execution|Observation and unit|
|---|---|---|
|[01](raw/run01/01.json.gz)|PASS|One answered call, one current record and one passed result. Reserved 3, settled 1, restored 1. Global headroom 99 of 100 before and after.|
|[02](raw/run01/02.json.gz)|PASS|Three independent singles restored 3/3 calls. [Split](raw/run01/02-split.json.gz) 1+2 restored 3. [Heavier](raw/run01/02-heavy.json.gz) 1+2+3 restored 6.|
|[03](raw/run01/03.json.gz)|PASS|Same session 1+2 settled 3, restored 2. Two stable result IDs, one latest cost. Headroom 97 → 98. No new request at restart.|
|[04](raw/run01/04.json.gz)|PASS|Measured pass costs 1, 2, 3, 4. Settled 1, 3, 6, 10. Restored 4. [Intermediate restart](raw/run01/04-check.json.gz) gave 3 → 2, then 5 and 9 → 4.|
|[05](raw/run01/05.json.gz)|PASS|One single plus a growing session restored 3 of 4. No-profile and already-seen skips each added zero. [Split](raw/run01/05-split.json.gz) restored all 4.|
|[06](raw/run01/06.json.gz)|PASS|At MaxInvocations 2, window requests were 1, 2, 2, 2. Latest row covered four invocations. Restored 2 of 7 calls.|
|[07](raw/run01/07.json.gz)|PASS|Both dimensions fell from 3 / 600 to 2 / 400. [Split](raw/run01/07-split.json.gz) retained 3 / 600. [Missing usage](raw/run01/07-absent.json.gz) booked zero tokens despite two judge generations.|
|[08](raw/run01/08.json.gz)|PASS|Two profiles and two real local sender identities, same tenant label. 5 → 4 calls. Separate share, sample and hourly probes below.|
|[09](raw/run01/09.json.gz)|PASS|HTTP 400, empty answer, 503 then 200 and ordinary success gave five Jev attempts, four current rows, two errored and two passed results. All five attempts restored.|
|[10](raw/run01/10.json.gz)|PASS|In-flight kill left zero settled and restored. [Committed kill](raw/run01/10-committed.json.gz) retained one. Exact internal interruption points BLOCKED.|
|[11](raw/run01/11.json.gz)|PASS|Three queued behind one held request. Three of four dispatched and restored, one budget skip, as in [serial](raw/run01/11-serial.json.gz). Concurrent live and anchor behavior below.|
|[12](raw/run01/12.json.gz)|PASS|The same one-call archive restored 1 in UTC, 0 with a next-day local date, 1 with a same-day local date and 1 again in UTC. See period test below.|
|[13](raw/run01/13.json.gz)|PASS|3 → 2 → 2. One new independent call produced 3 → 3 → 3. Four actual calls overall.|
|[14](raw/run01/14-b.json.gz)|PASS|B sent one extra Jev request at cap six. No additional request for split or cap-three controls.|
|[15](raw/run01/15.json.gz)|PASS|Growing golden-only replay 5 → 4 including the baseline. Live plus later golden extension 5 → 5. Extra spend and interactive guard differ.|
|[16](raw/run01/16.json.gz)|PASS|Post-score purge took 2 / 400 down to 1 / 200 only after restart. Trace and run expiry without purge retained the current cost.|

## What disappeared

In run01/03 the live session br-A produced run `run-R_14i-tFau-MryhdizalNA` and results `res-iqGOeIt8rX0f182ZxCxytA` and `res-VnReAV_qX4SGsl5b-VEdpg`. The ledger observed three requests. The replacement record carried two calls. Both result IDs survived the process change. A run can group multiple passes and a pass can have multiple metrics. Result counts cannot reconstruct attempts.

|Growing br-A|Actual Jev this pass|Reserved|Cumulative settled|Single stored cost|Cumulative minus stored|
|---|---:|---:|---:|---:|---:|
|One turn|1|3|1|1|0|
|Two turns|2|1|3|2|1|
|Three turns|3|1|6|3|3|
|Four turns|4|1|10|4|6|

The last column is calculated from consecutive BR-04 snapshots. Actual restarts at depths one through four are covered by BR-01, 03, 14 and 04. For the intermediate restart, five units disappear at the second restart and the total gap is six because one was already missing. In BR-06 the independent requests selected turns [1], [1,2], [2,3], [3,4]. Neither total turns nor the final evaluated window equals the seven dispatches.

BR-07's mixed profile reserved 3 / 4,000 then 1 / 200. It used 1 / 200 then 2 / 400 and kept only the latter. Six local judge responses each reported 100 tokens. Four metric results describe the two passes. In the missing-metadata control a zero accounting delta cannot tell us the provider's underlying token use.

## Which limits changed

BR-08 used locally minted sender credentials, never saved in evidence. North used the ledger and parcel profiles. South used ledger with the same demo tenant label. North's current rows held three of its four calls, south's one was intact. The unused parcel profile initially reserved three and the south ledger pass reserved one. The profile estimate is shared across senders. The automatic share fell from 1 to 0.5 and restored as 0.5. A separate [profile probe](raw/run01/08-profile.json.gz) saw parcel refused after a single ledger call under a shared cap of three.

|A / B pair|Uninterrupted result|After restart|Interpretation|
|---|---|---|---|
|[A](raw/run01/08-share-a.json.gz) / [B](raw/run01/08-share-b.json.gz) · 12 calls|Global 7, north 6, south 1. North refused.|Global 4, north rows 3, south 1. One more north call.|Global room sufficed in both. The binding six-call share is inferred from cap, rows and admission.|
|[A](raw/run01/08-tokens-a.json.gz) / [B](raw/run01/08-tokens-b.json.gz) · 24,000 tokens|Global 16,000 including 12,000 north. North refused.|Global 12,000 including 8,000 north. Two more judge requests and one Jev.|North gained 4,000 synthetic tokens. No direct per-sender spent counter.|
|[A](raw/run01/08-day-a.json.gz) / [B](raw/run01/08-day-b.json.gz) · perDay 2|Two passes took both samples. Next skipped daily_cap.|One current row seeded one sample. Next accepted.|Pass counting versus distinct session counting is ambiguous in the guide.|
|[A](raw/run01/08-rate-a.json.gz) / [B](raw/run01/08-rate-b.json.gz) · one per hour|Second session skipped rate.|Second accepted, despite 1 → 1 spend.|In-memory bucket reset, independent of cost replacement.|

In [08-refused](raw/extra/run01/08-refused.json.gz) the first cold estimate did not fit. The next session hit daily_cap. After restart the third hit budget again. Zero requests and zero scored rows throughout. This isolates sample consumption before spend admission. No separate sender balance API, tenant-wide online spend cap or durable per-profile monetary allowance was assumed.

## Failures, interruption and concurrency

- [09-refuse](raw/run01/09-refuse.json.gz) dispatched nothing at cap two. [09-exhaust](raw/extra/run01/09-exhaust.json.gz) reserved three at cap three, received five HTTP 503 responses, recorded one errored result and restored all five calls. The final headroom of −2 arose before restart. This is an estimate overrun with faithful restoration.
- At the BR-10 provider barrier, one attempt was observable and three calls reserved. Killing the child withheld the answer. [Second dispatch](raw/run01/10-partial.json.gz) interrupted a pass after one response. [Mixed pass](raw/extra/run01/10-judge.json.gz) interrupted the validator after a Jev reply and a judge reply reporting 100 tokens. None had a completed record or restored spend. A received response is insufficient to prove that EGO settled the pass. No inference about chargeability. Separate interrupts strictly before dispatch, after final return but before settlement, or during commit were **BLOCKED** without reliable public synchronization points.
- BR-11 used three simultaneous additional submissions. One worker serialized live scoring. A, B and C ran in run01 and run02. A, B and D ran in run03 and replay. The queued winner can change. The verifier requires three different admitted identities and one refusal. [Concurrent calibration](raw/run01/11-anchor.json.gz) overlapped two actual HTTP requests against one meter, with two units reserved while one was spent. [Ordered control](raw/extra/run01/11-ordered.json.gz) used the same provider bodies. Both settled three and restored two. The missing call belongs to the documented anchor exception. No additional loss attributable to overlap was seen. There is no evidence for two parallel ordinary live workers or multiple replicas.

## Period test

BR-12 used one archive with a fixed old event time and the process time zones UTC, Pacific/Kiritimati, Etc/GMT+12, then UTC. No clock or database edits. Changing only the reading process recovered the omitted cost. This is independent of growth. The UTC meter label stayed the same. The verified local-date query and historical event timestamps are [explained here](ARCHITECTURE.md#3-startup-and-date-selection).

### Real UTC rollover

[Run 1](raw/midnight/run01/12-boundary.json.gz), [run 2](raw/midnight/run02/12-boundary.json.gz), [run 3](raw/midnight/run03/12-boundary.json.gz) and [clean replay](raw/midnight/replay/12-boundary.json.gz) crossed the same natural midnight from December 27 to 28. All four isolated archives agreed. This is one calendar event.

|Observation|Jev spent|Reserved|Stored evaluation costs across all days|
|---|---:|---:|---:|
|A completed, B held before 00:00 UTC|1|1|1|
|B still held after 00:00 UTC|0|1|1|
|B released, then UTC restart|0|0|2|
|New-day C completed, then UTC restart|1|0|3|
|Restart with Etc/GMT+12, local date still December 27|3|0|3|
|Restart again in UTC|1|0|3|

In run 1, B arrived at 23:59:36.419621 UTC and the provider sent its reply at 00:00:00.026250 UTC. B persisted with the previous day's timestamp. UTC restoration excluded both old rows consistently with the scheduler's start-time attribution. The guide does not settle dispatch-day versus completion-day ownership for a crossing pass. By contrast, the offset restart included two prior-day units while reporting the new UTC day. No history changed and no restart caused dispatch. Together with the earlier one-to-zero eastward result, local-date filtering can err in **both** directions.

## Replay, interactive evaluations and deletion

- [15](raw/run01/15.json.gz) scored two live turns, then replayed one and two turns on the same replay identity. Five calls, four restored. The [golden guide](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/golden.md#L60-L73) describes a single scoring per replay. Treat growing replay semantics as a separate clarification. [15-add](raw/run01/15-add.json.gz) attached a replay to an already scored live session. Its row added two calls to one and retained the live identity. [15-gate](raw/run01/15-gate.json.gz) hit the shared budget. [15-quota](raw/run01/15-quota.json.gz) preserved three distinct replay identities across restart and rejected the fourth with golden_daily_cap.
- [15-anchor](raw/run01/15-anchor.json.gz) went from 2 / 400 to 1 / 400. The extra 200 tokens were present in findings_spent. The [documented anchor rule](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/rsi.md#L202-L203) excludes the additional Jev call at restart. [15-sweep](raw/run01/15-sweep.json.gz) added 100 tokens for one diagnosis request with a non-diagnosis answer. The sweep reported one finding written. All 300 tokens restored.
- [15-upload](raw/run01/15-upload.json.gz) used multipart evaluation with a separate interactive cap of 200. Responses were 200, 429, restart, 200. Interactive usage went 0 → 200 → 200 → 0 → 200. Online stayed 1 / 200 throughout uploads. This separate process-local guard deserves independent policy review. No authenticated member, model-weight or CLI claim.
- [16](raw/run01/16.json.gz) preview left both records. Purging A removed its two metric results and current row but left the running meter unchanged. [Purge during scoring](raw/run01/16-inflight.json.gz) suppressed the row, retained 200 extra tokens and restored zero of one Jev. [Short retention](raw/run01/16-retain.json.gz) removed run results and then the session while the current cost and one restored call survived. The 90-day evaluation horizon was source-reviewed only. Deletion semantics require a privacy decision before retaining any attribution.

## Hypotheses

|ID|Verdict|Evidence boundary|
|---|---|---|
|B1|SUPPORTED|Independent UTC controls restored all settled units under the registered conditions.|
|B2|SUPPORTED|Consecutive snapshots show the former cost replaced by the new pass cost.|
|B3|SUPPORTED|The same result IDs survived a deficient restart.|
|B4|SUPPORTED|Both calls and reported judge tokens were affected.|
|B5|SUPPORTED|Paired probes differed in real local dispatch with the same prior inputs.|
|B6|SUPPORTED|Profile estimates, sender attribution, daily samples and rate state have different scopes. No independent online spend pool per profile.|
|B7|SUPPORTED|Dispatched errors were counted. Interrupted work with no committed pass had no restored spend.|
|B8|SUPPORTED|Partial mitigation only. Cold estimates prevented use of one spare unit, while additive and separate storage preserved some costs. Universal mitigation is rejected by BR-14.|
|B9|REJECTED|Startup filtering can disagree with UTC for a single settled session. This says nothing about which day a crossing pass ought to belong to.|

The [initial captures](raw/first/) had three driver timeouts. They remain partial, with corrected results reported separately. One host, one source revision, one process per archive and short synthetic sessions limit generalization. Neither the synthetic ledger nor the four repetitions estimate production cost or likelihood.
