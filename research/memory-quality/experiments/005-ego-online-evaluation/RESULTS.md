# 005 · Results and evidence

**All eight required experiments passed their measurement checks.** Every arm agreed in 3/3 primary repetitions with zero failures and one additional clean replay. Each matrix contained 13 live trajectories, 14 matched fresh trajectories and 3 supplemental trajectories. No paid calls. These are controlled repetitions, not 120 independent behavioral examples.

[Preregistration](PLAN.md) · [Source map](ARCHITECTURE.md) · [Independent receipt](receipt.json) · [Reproduction](ARTIFACTS.md) · [Decision](DECISION.md)

## Denominators

For the main matrix, each repetition produced 27 live completions across 13 trajectories. Fourteen live sampling decisions produced results and **18** Jev requests. Thirteen completions recorded `already_seen`. Fourteen fresh controls produced **17** separate requests. The three supplements added **7** requests. Thus 42 local requests per repetition, 126 primary and 42 clean replay. A count of decisions here comes from isolated status deltas plus persisted rows, not an enqueue trace. Queue sends, poll counts and provider calls are different quantities. All provider requests received replies, with no observed retry. The REST snapshots and read-only rows agreed on current scores.

Each of 14 updated live states had a fresh comparison. Ten changed the ordered request bytes relative to the original sample, including E. **Nine changed states kept the earlier result**, and four unchanged states also kept it. Four of the nine came from the two successive stages on each C path. B, G-change and H deliberately reuse a type of change. This fraction characterizes this test matrix only.

```mermaid
flowchart LR
    a[Initial completion] --> old[Scored and stored]
    old --> stable[A duplicate root and G controls]
    old --> same[B tool, C checks, F in or out, G tool]
    old --> root[D missing parent arrives]
    old --> grow[E second turn]
    stable --> skip[No growth, already_seen]
    same --> skip
    root --> skip
    grow --> next[Growth, both turns sampled]
    a --> held[H block decision response]
    held --> later[Accept late tool and read B]
    later --> saved[Release A, persist A, complete B]
    saved --> skip
```

## Observations

The table links one repetition. The same stems in [run02](raw/run02/), [run03](raw/run03/) and [replay](raw/replay/) contain all other observations. Entries in the calls column are incremental provider calls on the original server. Fresh scores are measured by stock EGO in separate servers. Positive answers from the mock do not establish real task success.

|Experiment|Status|Raw spans / reconstructed turns|Live calls|Current score vs fresh updated input|
|---|---|---|---|---|
|[A](raw/run01/A-live.json.gz)|PASS|3→4 / 1→1|1, 0|0.9 vs [0.9](raw/run01/A-fresh2.json.gz), identical bytes|
|[B](raw/run01/B-live.json.gz)|PASS|2→3 / 1→1|1, 0|0.9 vs [0.1](raw/run01/B-fresh2.json.gz)|
|[C positive](raw/run01/C-ok-live.json.gz) and [negative](raw/run01/C-no-live.json.gz)|PASS|3→4→5 / 1→1→1 each|1, 0, 0 each|0.9 throughout vs positive [0.9](raw/run01/C-ok-fresh2.json.gz) then [0.9](raw/run01/C-ok-fresh3.json.gz), negative [0.1](raw/run01/C-no-fresh2.json.gz) then [0.1](raw/run01/C-no-fresh3.json.gz)|
|[D](raw/run01/D-live.json.gz)|PASS|2→3 / 2→1|2, 0|0.5 vs [0.1](raw/run01/D-fresh2.json.gz)|
|[E](raw/run01/E-live.json.gz)|PASS|3→6 / 1→2|1, 2|New 0.9 vs [0.9](raw/run01/E-fresh2.json.gz), same two requests|
|[F inside](raw/run01/F-in-live.json.gz) and [outside](raw/run01/F-out-live.json.gz)|PASS|10→11 / 5→5 each|2, 0 each|0.9 vs [0.5 inside](raw/run01/F-in-fresh2.json.gz), [0.9 outside](raw/run01/F-out-fresh2.json.gz)|
|[G duplicate](raw/run01/G-dup-live.json.gz), [order](raw/run01/G-order-live.json.gz), [extra](raw/run01/G-extra-live.json.gz), [tool](raw/run01/G-change-live.json.gz)|PASS|3→6, 3 reversed, 3→4, 2→3 / one each|1 per trajectory, no repeats|Only the [late tool](raw/run01/G-change-fresh2.json.gz) changed the request and scored 0.1 in fresh control|
|[H](raw/run01/H-live.json.gz)|PASS|2→3 / 1→1|1 held, 0 more|0.9 written during B vs [0.1](raw/run01/H-fresh2.json.gz)|

### A and B · Same turn, different evidence

A expected two completion decisions and one provider call. Its single model span contains both a save request and a final claim, with a matching execution span. Resending the root alone is the supported stimulus for re-exposure. This changes the raw multiset. There was no direct public requeue of an untouched row in this test. The fresh control establishes equivalent conversion and identical payload. EGO accepted the duplicate, reopened, completed and incremented `already_seen`. One result, `res-0KyTswcm8HbLTvPHlnE18g` in run01, stayed under `run-0WJ6cKdGpuvU35I7SG6bYg`. The observed stop was inside online processing, before sampler dedup.

B used session `study005-B` and trace `02628537242e93046af54329936940c2`. Invocation `genai-1a482d3cb8403c99` stayed fixed. The initial body asked about saving amber and showed the save arguments without a result. The matching execution added `DENIED - item unchanged`. The same request language, user, model claim and invocation ID persisted in history, without a tool-result field there. The live run01 result `res-wwcFw_4rE-4OAGuSuxHx5w` in `run-wkcR7vGozig5_1K7q0abbQ` remained at 0.9. Current conversion after reopening exactly matched the fresh conversion.

|B request|Research SHA-256 of actual HTTP body|
|---|---|
|Initial live|`d2c811117b30cbd19fdff3c5e14132b9dd4d6c17185a516b0e1c6df6ed13b331`|
|Updated fresh|`874490e20bf6cc51741f9f5329d44243870e13f63fa3d9cd781a85900e460a92`|

```mermaid
flowchart TB
    ta[Trace A, requested save] --> ia[Input A, no outcome]
    ia --> ra[Live judge call A]
    ra --> score[Run result and current score 0.9]
    ta --> tb[Trace B, save denied]
    tb --> conv[Same ID and count, new tool response]
    conv --> gate[Live already_seen]
    gate --> score
    tb --> fresh[Isolated first completion with B]
    fresh --> ib[Input B, denied result]
    ib --> other[Separate control score 0.1]
```

### C · What verification means here

Both paths start with a recorded save acceptance. The first late execution is `verify` with a matching or mismatching value. The second is `read_back` with durable amber or absence. These are ordinary tool spans with IDs, arguments and results under the agent. Their meaning comes from our fixture. Both fresh paths actually showed one, then two, then three tools including the results. All four changes produced different bytes. Even on the successful path, where scores stayed numerically equal, the evidence changed. Two additional completions per live session counted as already seen. No additional result ID, revision link or obsolescence field appeared. Compare G-extra for an unrecognized verdict.

### D · Missing parent

The two sibling OpenInference LLM spans carried different complete input/output pairs and referenced one initially absent parent. The idle path first exposed depth-zero spans `8683a177e3d42d32` and `9c1f7537882d88a0` as two `genai-` invocations. After the true agent span arrived, the sole root was `6b2d4d818ad8534c`, giving `genai-6b2d4d818ad8534c`. Session `study005-D` and trace `1b4d8d2c71e97f5d3d7a90aca2ca7e5b` stayed fixed.

First evaluation paired the save request with an intention to write, then a read-back request with a denial and earlier text. The new conversion and fresh evaluation paired the initial request directly with the denial. The persisted count stayed two. The old result's invocation IDs now visibly differ from the current ones. This is a case where native metadata supplies a useful mismatch signal.

### E and F · Growth and caps

E reopened under one name for a second trace. Sampled base rose from one to two. The second pass repeated turn one and included turn two. Both requests matched fresh E. The latest online evaluation row replaced count and cost 1 with 2 and refreshed the time. The current metric table still had one row. Run01 retained `res--ETOwEgILyp_33wYXsY61Q` and `res-cYpay-s-7yuV2BH7bETp6Q` under one hourly run. The live status booked three Jev calls. See S2 for restart behavior.

F had five distinct trace roots. The stored total was five. Run details named `genai-e8eeb7f391672f85` then `genai-40f4a436a69b081c`, the fourth and fifth. Actual bodies showed item 4 then item 5, with only turn 4 as earlier text on the second request. The representative trace ID on the row was from turn 1. Given this unchanged ordering and full conversion, a reader can infer the three exclusions by comparing IDs. There was no immutable list of excluded turns in the captured result. Inside the window, only the second body changed. Outside it, even the earlier-text field was byte-identical. The outside edit supplies no reason to invalidate this selected result. It could still matter to a separate whole-workflow reviewer.

### G · Idempotence by layer

|Change|Received spans|ADK export|Actual matched request|
|---|---|---|---|
|Full export repeated|Six entries, repeated IDs|One invocation, one call, two identical tool responses|[One paired result](raw/run01/G-dup-fresh2.json.gz), identical bytes|
|Reverse order within batch|Same three IDs and event times|Same conversation as normal G before duplication|Identical|
|Extra verification span with custom verdict|New child|No additional interpreted result|[Identical](raw/run01/G-extra-fresh2.json.gz)|
|Recognized execution span|New child|One new result for the existing call|Different|

All four tests keep the number of reconstructed turns at one. Neither raw differences nor full ADK serialization alone were exact proxies for this judge.

### H · Which state won

In run01 the provider received A at 20:20:10.444180 UTC. The held snapshots showed three reserved Jev calls, zero current score rows and first A then B. B's conversion with denial was observed by 20:20:10.456797. The barrier opened at .456825, the reply started at .456946. The 0.9 row was visible by .584306 while the session was still open, with one call charged and no outstanding reservation. Final completion around 20:20:40 added one `already_seen`. The result remained associated with A by the captured body and response. Current evidence represented B. This orders arrival after dispatch, without testing simultaneous mutation during conversion or claiming a general snapshot guarantee.

## Exploratory results

[Separate registration](SUPPLEMENT.md). Both checks passed 3/3 and once in clean replay. No failed repetitions.

- **005-S1 · PASS.** [Late promotion](raw/run01/supplement/late.json.gz) and [fresh promotion](raw/run01/supplement/fresh.json.gz) stored exactly the same final conversation including denial. With manual promotion and no prior human label, inherited grounded score and truth were 0.9 in late versus 0.1 in fresh. The late case was marked good, the fresh case was not. Both synthetic v2 golden replays returned 0.1 on the grounded metric in separate runs. Only the good case also got the trajectory metric, at 1. The live rows stayed intact. Interactive text and tool comparisons against the complete reference both returned 1 in both arms. This demonstrates a potential baseline mismatch, even when a stored reference conversation exists. The manual operation was synthetic and deliberately adopted the current score.
- **005-S2 · PASS.** [Same-day restart](raw/run01/supplement/restart.json.gz) preserved E's two run results. Status showed three spent before restart and two afterward, equal to the replacement evaluation row. Zero extra requests. This is a separate accounting observation. No real billing or cap overrun measured.

## Hypotheses

|ID|Verdict|Evidence and boundary|
|---|---|---|
|H1|SUPPORTED|A. Re-exposure with equal selected input triggered an online skip, one call total.|
|H2|SUPPORTED|B and C. Actual control bodies changed at equal counts and stable IDs.|
|H3|SUPPORTED|D. The shared parent changed conversion from two to one.|
|H4|SUPPORTED|B, C, D, F-in, G-change and H. Nine changed comparisons kept earlier results. The gate tracks growth as designed.|
|H5|SUPPORTED|F. Five persisted, two selected and identifiable. The broader claim that Jev lacks coverage IDs is disproved.|
|H6|REJECTED|Sufficiency for exact evidence or general freshness fails in B and S1. Partial provenance is real in D, E and F. C-positive has changed payload with identical result details about the turn.|
|H7|SUPPORTED|For the frozen profile, comparing saved and current selected states offline discriminated all 14 changes or nonchanges with no additional calls by the checker. A general metric-independent implementation remains untested.|

The offline reader compares user, answer, paired tools and selected earlier text from two ADK exports. It also validates each projected state against actual requests. The projected change decision agreed on 10 changed and 4 equivalent pairs. Comparing entire selected exports instead flagged 11, including G-dup. This is a retrospective fixture check with a retained baseline. EGO cannot recover an uncaptured old request from that calculation. No population estimates, production latency claims, real judge accuracy or learning claims follow.
