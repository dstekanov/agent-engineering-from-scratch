# Where the counters come from

[Results](RESULTS.md) · [Decision](DECISION.md) · [Reproduction](ARTIFACTS.md)

All source links below resolve to **EGO fdbc73d**, the fetched main and peeled v0.11.0. The descriptions in this file are readings of that revision. The measurements use an external provider and public routes, plus read-only observations of this revision's SQLite schema. Table names are implementation detail.

## Accounting contract

The [specification](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/spec.md#L103-L112) and [online guide](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/online-evaluation.md#L51-L66) describe daily dispatch and usage limits. Reserve an estimate before evaluation and charge the actual cost afterward. Today's sender spend is supposed to survive restart. A failed score need not mean zero spend. A daily cap governs admission using available estimates. It cannot guarantee a hard final bound when the cost of admitted work is unknown.

|Quantity|Unit and owner|How 007 measures it|
|---|---|---|
|Requests reaching the evaluator|One HTTP POST per attempt, including retries|Independent handler ID, reception time, body hash and answer. Client attempts that never arrive are invisible here.|
|Successful answer|Usable Jev answer or returned judge candidate|Separate from HTTP status, score validity and whether EGO consumed the answer.|
|Completed evaluation|One scoring pass, potentially many metrics and turns|Current evaluation row after each pass and distinct run result IDs. An errored metric can have a durable row.|
|Reservation|Predicted Jev attempts and judge tokens in flight|Global reserved at a provider barrier. No API exposes every internal reservation or release.|
|Settled consumption|Daily Jev requests counted client-side and judge tokens observed by a usage hook|Delta of global spent after a decision, with no outstanding reservation. The status route does not show ledger entries.|
|Reported usage|Synthetic totalTokenCount on Gemini-format replies|No attribution of tokens to Jev. No usage field means unknown, even when charged zero. The OTLP agent's inference tokens are a different series.|
|Persistent cost|Current evaluation's jev_calls and judge_tokens plus any separate daily extra tokens|Read-only rows and selected online_state values. No attempt to infer spend by counting result IDs.|
|Restored usage|What a new process reports before new dispatch|Same archive, same configuration, measured values at startup and independent reconstruction from snapshots.|
|Headroom|Global cap less spent and reserved in each family|Arithmetic only. A cold estimate, sender share, rate or sample limit can still prevent admission. A disabled family has no usable capacity.|

## 1. Selection, reservation and settlement

1. [Serve](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/server.go#L88-L136) requires an archive for online evaluation. It loads sessions, builds an engine and registers the completion hook. The [session timers](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/sessions.go#L1708-L1749) distinguish a finished root with a short grace interval from an idle session. The [engine](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L211-L285) has **one** live queue consumer. Closed segments stay closed. A plain session may reopen. Conversion and the previous whole invocation count precede sampling. Equal or smaller counts produce already_seen. A case identifier diverts eligible work to the golden path.
2. [Profiles and configuration](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/config.go#L41-L96) key on kind with optional service and tenant. [Matching](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/config.go#L570-L605) favors specificity and exact kinds. [Validation](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/config.go#L438-L522) and the [allowed families](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/config.go#L618-L663) constrain the evaluator list. Jobs may override profiles while caps remain file settings. A matching profile has **no separate daily Jev or token balance**.
3. [Eligibility and windowing](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L286-L339) exclude unprofiled, trivial, empty and wholly unratable input as applicable. New growth changes the deduplication key. The [sampler](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/sampler.go#L156-L266) owns boosted and base rate buckets and a UTC day counter per sender-qualified tenant and kind. A profile supplies perHour and perDay policy. Both lanes increment the same daily counter **before** spend admission. A refused reservation does not undo a sample. At startup only non-golden current rows seed those daily counts. Hourly bucket fill, fingerprints and learned cost estimates have no corresponding restore in Start.
4. The scheduler remembers total coverage before selecting the last MaxInvocations. [Judged input](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L1170-L1184) approximates user, answer and context bytes divided by four. The [meter](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L96-L188) starts at three calls and/or 4,000 tokens, depending on families. For a used family, even an estimate trained to zero is at least one. The judge estimate also has an input-size floor times [configured samples](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/config.go#L646-L656). This heuristic need not equal the number of provider calls. A single hallucinations_v1 sample in these fixtures produced a segmenter and a validator request.
5. Reserve checks sender and global totals under a mutex, including outstanding reservations. The sender is the prefix of a qualified tenant, empty for shared-token traffic. The [automatic share](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L34-L94) goes from one to one half with multiple remembered senders. Explicit shares override this. Reserve remembers even a sender that later fails the fit check. Startup rebuilds recent senders from up to seven days of scored rows, which is a different population. A system reservation bypasses the sender share. There is no independent online spending pool per metric, model, tenant label, run, golden case or profile.
6. [Dispatch](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L340-L373) passes a counter through context. Jev [groups eligible questions](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/evaluate.go#L735-L773). [Retry loop](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/decision/client.go#L329-L390) and [request counter](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/decision/client.go#L412-L452) increment before the HTTP client call, including retry attempts. A client attempt is not proof a server received it. [Gemini usage](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/judge/client.go#L76-L92) reaches the [online callback](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L492-L510) via response metadata. The judge may issue multiple generations. Token counts are unweighted here.
7. [Settlement](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L190-L231) releases the estimate, adds the supplied actual cost, and updates the profile estimate. The first actual replaces the cold guess. Thereafter the new observation has weight 0.2, with truncated tokens and rounded calls. A nil actual only releases. The ordinary live path supplies a cost even on metric errors. This is separate from any later failure to persist.

```mermaid
flowchart TD
    A[Completed session] --> B{New coverage and eligible?}
    B -->|No| C[Skip without dispatch]
    B -->|Yes| D[Take sample and select trailing turns]
    D --> E{Estimate fits global and sender caps?}
    E -->|No| F[Budget skip after sampling]
    E -->|Yes| G[Reserve estimated calls and tokens]
    G --> H[Count Jev attempts and reported judge tokens]
    H --> I[Release estimate and settle actual usage]
    I --> J[Update learned cost and persist results]
```

## 2. Score history and cost have different lifetimes

[Live accounting](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L372-L411) settles first. The purge guard then decides whether history and current scores can be written. [recordRun](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L525-L593) groups live work by tenant, kind and UTC hour within a process. A later pass may share a run ID and receive new result IDs. [Run schema](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/runsstore.go#L19-L65) stores metric results without authoritative per-pass request or token totals. Run creation and current evaluation storage are separate operations.

The [online schema](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L16-L48) keys online_evals by session and online_scores by session and metric. [InsertOnlineEval](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L154-L187) replaces the session record including its timestamp and both costs, clears obsolete metrics and writes the new scores transactionally. For a growth pass with two requests this correctly captures the latest cost as two. The missing input for restart is the earlier settled cost of one. This mechanism is sufficient to explain the paired completed, same-day UTC result without invoking retries, purges or crashes.

```mermaid
flowchart LR
    A[Pass one costs 1] --> R[Hourly run]
    B[Pass two costs 2] --> R
    R --> H[Two distinct result IDs]
    A --> S[Current session cost 1]
    B --> T[Current session cost 2]
    S -->|Replaced| T
    A --> M[Live settled total 3]
    B --> M
```

[Shutdown](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/server.go#L395-L407) returns on SIGTERM or SIGINT. Deferred cleanup stops background work and [closes the store](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/sessions.go#L1434-L1465). Session snapshot flushing is not a checkpoint of the in-memory meter. A hard kill during provider execution gives no durable receipt of that in-flight pass. The supported APIs have no deterministic stop between internal reservation and dispatch or between settlement, run write and evaluation commit.

## 3. Startup and date selection

[Start](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L158-L199) loads jobs and uses a lower-bound timestamp for [global spend, tenant sums, sample counts and recent senders](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L211-L277). It folds tenants into senders, adds [day-keyed extra tokens](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinefindings.go#L61-L103) globally and calls [Restore](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L233-L267). Despite a comment mentioning online_scores, the spend query actually sums **online_evals**. No run-results join or surviving aggregate covers ordinary replaced rows. On a global query error Start logs a warning and skips the restore. This failure was not injected.

```mermaid
flowchart TD
    A[New process] --> B[Compute lower bound]
    B --> C[Sum current online_evals by at_ms]
    C --> D[Global calls and tokens]
    E[UTC findings_spent tokens] --> D
    C --> F[Group tenants into senders]
    G[Recent scored senders] --> H[Restore meter]
    D --> H
    F --> H
    B --> I[Seed non-golden daily samples]
    H --> J[New admission with cold estimate]
    I --> J
```

**Clock distinction.** The meter rolls on the UTC date. The scheduler samples time once before scoring and reuses it at settlement and in the evaluation timestamp. A provider reply received tomorrow does not move that timestamp. The meter unit tests also exercise callers that explicitly supply a later time. These two cases must be distinguished.

The startup query constructs UTC midnight from the year, month and day of the **local process clock**. Where the two calendar dates differ, this can query from tomorrow's UTC midnight or yesterday's. The lower bound has no upper cutoff. The [restricted status view](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L918-L939) separately reads tenant rows with the same lower-bound construction and hides reservations. The unrestricted view used here reads the meter. A displayed tenant amount cannot be substituted for a direct sender-counter observation. The [golden quota](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/golden.go#L248-L260) also constructs a date this way. That specific offset effect was not runtime-tested for golden traffic.

## 4. Other paths and record deletion

|Path|Meter and durable source|
|---|---|
|[Golden replay](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/golden.md#L58-L73)|[Bypasses sampling](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/golden.go#L225-L328) and shares global and sender spend. Separate tenant replay quota equals three times maxCases. [Counting](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/goldenstore.go#L306-L322) unions session identities, including retained golden scores. A golden-only record uses replacement. A later replay attached to an existing live record adds usage and coverage while preserving the original timestamp, profile and run. This exception cannot by itself allocate costs across days.|
|[Anchor re-scoring](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/rsi.md#L200-L203)|[System reserve and settle](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinelabels.go#L420-L478) use the common meter. Extra judge tokens persist. Jev calls intentionally do not survive restart here. A calibration pass is not a new ordinary online result.|
|[Findings](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinefindings.go#L218-L259)|ReserveJudge uses the common global token cap with its own estimate. Even an unusable reply can consume reported tokens. Extra spend is day keyed and shared with anchors.|
|[Interactive upload](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/spec.md#L87-L96)|[Upload and streaming routes](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/evaluate.go#L367-L425) use a [separate guard](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/evalguard.go#L129-L215). Daily weighted judge tokens, member share, raw per-model limits, concurrency and start rate are different controls. [Limits API](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/usagelimits.go#L127-L159) distinguishes eval.tokens from online.tokens. Jev calls do not consume that interactive token balance. On restart configured limits can reload, the in-process spent counters start over. Standalone CLI work does not enter this online engine. Only the multipart HTTP upload was measured here.|
|[Explicit purge](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/purge.go#L224-L296)|Erases selected session evidence including current cost rows. [Tenant deletion](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/purge.go#L455-L501) also removes online rows. For live work purged in flight, the post-settlement guard suppresses the score and persists only extra judge tokens. Privacy semantics constrain any alternative.|
|Retention|[Session pruning](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/sqlitestore.go#L412-L459) and [run pruning](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/runsstore.go#L203-L227) are distinct from [online pruning](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L516-L535). The latter uses a [90-day horizon](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L26-L33) at a [detector tick](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L728-L744). Ordinary expiry of a trace or a run is insufficient to erase today's current cost row in the observed configuration.|

[Back to the experiment](README.md)
