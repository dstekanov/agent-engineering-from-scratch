# 008 · EGO — UTC Midnight Restoration and Accounting Period Consistency

**GO for an independent UTC boundary regression.** This is the next [EGO contribution entry](../../00-home/current-priorities.md#ego-contribution-register), based on [007 BR-12](../../experiments/007-ego-budget-accounting/RESULTS.md#period-test). No additional experiment. Even one never-replaced evaluation can disappear until the next restart. In the other direction an operator can see yesterday's usage charged against today's allowance.

## Subsequent validation

[2026-12-28 fork experiment](../../experiments/008-ego-utc-midnight/RESULTS.md) confirmed both directions for Jev and judge tokens. Engine probes established sender and sample effects. The analysis below records the earlier evidence. See the [new inventory](../../experiments/008-ego-utc-midnight/ARTIFACTS.md) for the exact scope and remaining CI checks.

## Rechecked observations

The [online guide](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/online-evaluation.md#L51-L65) describes actual request and token accounting, a 00:00 UTC reset and restoration of today's sender spend. With the same stored records and instant, the process zone should have no bearing on this UTC interval.

These are **measured** run01 status times in 2026, in UTC. Cutoffs are **calculated** from the guide and the inspected query respectively, in UTC at 00:00. They were not logged SQL arguments. Totals are global Jev calls. The two archives differ, so compare within each archive.

|Local date vs UTC|Status time Z|Process TZ|Local date|Intended cutoff|Startup cutoff|Expected → observed and included rows|
|---|---|---|---|---|---|---|
|Behind|Dec 28 00:00:03.694537|Etc/GMT+12 (UTC−12)|Dec 27|Dec 28|Dec 27|1 → 3, both older rows also selected|
|Same archive, matches|Dec 28 00:00:03.832916|UTC|Dec 28|Dec 28|Dec 28|1 → 1, only C|
|Ahead|Dec 27 23:47:35.873401|Pacific/Kiritimati (UTC+14)|Dec 28|Dec 27|Dec 28|1 → 0, today's A excluded|
|Same archive, matches|Dec 27 23:47:36.010947|Etc/GMT+12|Dec 27|Dec 27|Dec 27|1 → 1, A included|

[Boundary archive](../../experiments/007-ego-budget-accounting/raw/midnight/run01/12-boundary.json.gz) · [single-pass archive](../../experiments/007-ego-budget-accounting/raw/run01/12.json.gz) · [reader](../../experiments/007-ego-budget-accounting/scripts/check.py) · [receipt](../../experiments/007-ego-budget-accounting/receipt.json)

The reader reconstructed local dates with IANA zones, summed qualifying stored costs and checked unchanged rows, results and dispatch counts across restarts. All four revised collections agreed. Four isolated archives shared **one** natural UTC transition. A and B had previous-day evaluation timestamps, though B's held response arrived after midnight. C was new. UTC restored one both before and after the westward check. The eastward observation uses an entirely separate single-pass schedule with no crossing call. No host clock changes. A fixed old trace timestamp does not set the budget day.

```mermaid
flowchart TD
    N["Dec 28 00:00:03 UTC = Dec 27 12:00:03 UTC−12"]
    N --> U["Use UTC date Dec 28"]
    U --> C["Intended midnight Dec 28 00:00Z selects C"]
    N --> L["Use local date Dec 27"]
    L --> W["Startup labels that date Dec 27 00:00Z and selects A, B, C"]
    L --> M["Actual local midnight Dec 27 00:00 UTC−12 is Dec 27 12:00Z"]
```

## Mechanism and scope at v0.11.0

[Engine time](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L100-L116) defaults to the process clock. [Start](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L157-L197) reads year, month and day **before** specifying UTC in the constructor. This labels local date fields as UTC midnight. It does not convert a local midnight instant. Whenever dates differ, the lower bound moves by a whole calendar day. [Queries](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L211-L277) use inclusive `at_ms >=` without an upper bound. Predictions assume no future-dated evaluations. [Live processing](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L321-L408) reuses its pre-scoring instant through settlement and persistence. The [meter](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L55-L75) rolls on the UTC date, and [Restore](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L233-L267) assigns its inputs to that day. A correct day label can hide incorrect amounts.

|Consumer|Evidence and implications|
|---|---|
|Global spend|Measured Jev discrepancy. The same SUM query selects judge tokens, so similar token overcount or omission is predicted. This could prematurely refuse or reopen work. No offset admission or financial impact measured.|
|Sender spend|Source prediction. The same cutoff selects tenant totals before SenderOf groups both costs. An affected sender could encounter an incorrect share balance. Recent sender membership instead uses a rolling seven days.|
|Sampling|Source prediction. The same bound counts non-golden rows by tenant and kind. [Seed and rollDay](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/sampler.go#L165-L213) put those counts under the UTC date. Per-day gates and the set of seeded streams could change. Hourly buckets are separate. This does not resolve the sample unit for growth or refusals.|
|Other consumers|The [restricted status projection](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L919-L942) repeats the construction even outside startup. So does the [golden replay quota](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/golden.go#L248-L260) with a [different query](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/goldenstore.go#L306-L322). Neither was zone-tested. The rolling 24-hour scored count differs from a daily limit.|
|Distinct state|[Extra findings tokens](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinefindings.go#L61-L103) use a UTC day key. [Interactive guard](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/evalguard.go#L129-L152) rolls separately in UTC. Open alerts and stale runs do not seed spend. No analogous cutoff inferred for these paths.|

## Decision and future test

The construction is visible in [early history](https://github.com/triageagent-dev/ego/commit/09c7345ebe2876c65b86e13cb8c7b0e1ce6e2575). [Daily sampling](https://github.com/triageagent-dev/ego/commit/4be0a4bb87e03d4ec1e15f95326f630534f82d7b) and [#59](https://github.com/triageagent-dev/ego/pull/59) consume the cutoff. [#60](https://github.com/triageagent-dev/ego/pull/60) addressed reservations crossing midnight and repeated sender restoration. Neither corrects the query date. On Dec 28 the [public inventory](https://api.github.com/repos/triageagent-dev/ego/issues?state=all&per_page=100) (84 issues and PRs, 45 discussion comments, zero inline comments) and relevant source history yielded no equivalent fix or discussion. Nine open PRs concerned dependencies. Private, unindexed and later work remain unknown.

Proposed minimum test using the [engine's injected clock](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online_test.go#L76-L94) and real SQLite store:

- At 00:05Z compare UTC with UTC−12. At 23:05Z compare UTC with UTC+14. Also test exactly 00:00Z. Represent each instant in the chosen location without changing the machine clock.
- Use distinct single-pass sessions just before midnight, exactly at it and just after it when already elapsed. Include two senders. Require identical UTC day, current-day sums only, sender admission and non-golden sample seeding across locations. Check extra tokens once and unchanged rolling membership.
- Conceptual correction: derive the UTC calendar date from the instant in UTC before constructing midnight. Share that boundary among startup consumers. Review tenant display and golden quota separately. Leave crossing-pass ownership, retention, sampling policy and [replacement of earlier costs](../../experiments/007-ego-budget-accounting/DECISION.md) independent. Owner review precedes any submission.
