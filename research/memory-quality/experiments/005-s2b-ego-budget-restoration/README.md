# Budget restoration after restart

**Independent contribution candidate · CONDITIONAL GO for a focused regression test and contract review.** The online meter counted three local Jev requests before an orderly restart. After restart it reported two. The archive still held both scoring results. The opportunity concerns restoration of daily spend, independent of promotion, replay eligibility and score freshness. No change or upstream submission authorized.

## Primary evidence · 005-S2

The original [registered probe](../005-ego-online-evaluation/SUPPLEMENT.md) followed a one-turn live evaluation with a second turn in the same session. The growing session was evaluated again across both turns. The loopback endpoint recorded 1 + 2 requests. On the same UTC day the budget changed from 3 to 2 after startup, with no new dispatch. Both result IDs survived. This repeated in [run01](../005-ego-online-evaluation/raw/run01/supplement/restart.json.gz), [run02](../005-ego-online-evaluation/raw/run02/supplement/restart.json.gz), [run03](../005-ego-online-evaluation/raw/run03/supplement/restart.json.gz) and the [clean replay](../005-ego-online-evaluation/raw/replay/supplement/restart.json.gz). The [005 reader](../005-ego-online-evaluation/scripts/check.py) and [receipt](../005-ego-online-evaluation/receipt.json) were rechecked from the public checkout. That observation alone motivates this candidate.

## Independent control · 005-S2b

The [small control](PLAN.md) had already run when the scope was clarified. It adds one comparison to the existing evidence. No further accounting studies were undertaken.

|Archive|Passes|After first pass|Before restart|Restart 1|Restart 2|Persisted cost rows|History|
|---|---:|---:|---:|---:|---:|---|---|
|[Same session](raw/first/growth-1.json.gz)|2|1|3|2|2|2|2 results|
|[Separate sessions](raw/first/split-1.json.gz)|2|1|3|3|3|1 and 2|2 results|

All three paired repetitions agreed. Each archive recorded three answered requests, zero outstanding reservations and the same day throughout. No restart added a call. One of three booked calls is absent from the restored total in the growth arm. The second restart does not compound the difference. Split changes session and trace identities, item numbers and the first input wording to avoid sampling deduplication. It controls dispatch volume and number of passes. It is not an exact trace match.

## Source-backed interpretation

[Budget documentation](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/online-evaluation.md#L51-L65) describes daily dispatch accounting, including retries, and restoration per sender. [Settlement](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L190-L231) adds actual Jev calls. The [live write](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L372-L411) passes the latest pass cost to [INSERT OR REPLACE](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L154-L187) on a [session key](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L16-L48). [Startup](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L158-L181) sums [current rows](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/onlinestore.go#L231-L267) and [restores the meter](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/budget.go#L233-L253). A separate run history explains how both results survive. Counting result rows would conflate metrics with requests. [Golden-on-live accounting](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/goldenstore.go#L316-L322) uses a distinct additive path. It was outside this comparison.

The observed difference is consistent with replacement of the first cost before restoration. The meter can then show more headroom. We did not test admission at the boundary, measure any billing, establish a cap overrun, or measure per-sender effects. Token costs, purging, cross-day growth, retries, failures between settlement and persistence, multiple replicas, and the separate daily session counter remain untested.

## Decision and limits

[Sender budgets #59](https://github.com/triageagent-dev/ego/pull/59) and [review fixes #60](https://github.com/triageagent-dev/ego/pull/60) are related. Relevant stock checks cover [growth](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online_test.go#L76-L121), [budget refusal](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online_test.go#L241-L264) and [sender restoration](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/online_test.go#L644-L663). The [public inventory review](../../sessions/2026-12-27.md#follow-up-scope-and-source-check) found no equivalent growth-then-restart check. That search is bounded.

A possible acceptance criterion is that every settled same-day dispatch remains counted once after a restart, with unchanged current scores and no repeat calls. Clarify which day owns a pass crossing midnight and which state should survive purging before considering persistence options. Simple lifetime addition to a replacement row could rebook yesterday's work today. Defer design, implementation and outreach. This should be considered separately from any golden-case contribution.

[Reproduction and inventory](ARTIFACTS.md) · [Normalized receipt](receipt.json) · [Research index](../../00-home/index.md)
