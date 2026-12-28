# 008 · Future A/B validation plan

**Proposed only.** No patch, binary build or test run was performed for this review. The [independent evidence](008-utc-review.md) covers unrestricted Jev spend. The matrix below is prospective.

[Execution follow-up](../../experiments/008-ego-utc-midnight/RESULTS.md) records the actual native macOS comparison, static Linux cross-builds and limits. The original plan follows.

## Freeze the comparison

After owner and maintainer alignment, use one upstream base, initially [v0.11.0](https://github.com/triageagent-dev/ego/commit/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1). Refresh the pin and duplicate check before work. A is pristine upstream. B differs only by the approved startup correction. Apply the same proposed regression tests to disposable test copies of both. Preserve separate build and test diffs. No installed service or live archive participates.

Record source and binary hashes, OS and architecture, Go and Node versions, module and lockfile hashes, IANA timezone database version, environment and test output. Use a matched Linux runner, [Go toolchain from go.mod](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/go.mod#L1-L5), Node 22 and npm, Git, Go modules and system or Go timezone data. Use the same flags, embedded UI assets and dependency versions. Follow [CI](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/.github/workflows/ci.yml#L20-L61) with the UI built first. Run the focused API and online package tests and full Go build, vet, formatting and test checks on both. Compare existing failures separately. Check UI build, advisory lint, no-push image build and the Go dependency scan on their corresponding CI jobs. No paid model or deployment needed.

## Smallest upstream-native regression

Use [newTestEngine](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online_test.go#L165-L186) for a temporary SQLite store, session store and configuration. Follow [TestOnlineSpendIsPerTenant](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/runlifecycle_test.go#L116-L136) to insert distinct synthetic evaluations through InsertOnlineEval, with unique session IDs, assigned tenant, kind and non-golden lane. Never edit SQL rows by hand. No evaluator required. Construct a fresh engine over the seeded store for every case, set its injectable clock before [Start](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/online.go#L157-L197), and close the stop channel on cleanup. Keep the clock constant within each case. Use the same absolute instant in each location, without changing global time or TZ.

The smallest discriminating pair uses a previous-day and a current-day session, each costing one call, at 00:05Z with UTC and UTC−12 clocks. A should restore one and two respectively. B must restore one in both. Add a late-day UTC+14 comparison where A should omit the current-day call. The test oracle is the UTC date of each stored evaluation. Do not derive it from the production cutoff helper.

## Acceptance matrix

For a given UTC day D, seed rows at D minus 1 ms, D exactly, and D plus 1 ms only once elapsed. Give each row distinctive costs. Avoid future-dated input.

|Clock cases|Required result on B|
|---|---|
|Just before, at and just after 00:00Z|Prior-day usage expires at the boundary. The exact midnight row is included immediately.|
|00:05Z in UTC and UTC−12, 23:05Z in UTC and UTC+14, same-date nonzero offset|Identical UTC totals for the same instant. Preserve the correct UTC control on A and B.|
|March 1 after February 29 in 2028, January 1 after December 31|No dependence on month length, leap day or local year.|
|America/Los_Angeles on Mar 8 and Nov 1, 2026|Check 00:05Z and both sides of the 10:00Z spring gap and 09:00Z autumn fold respectively. No reset at a local DST change.|
|Empty archive, previous day only, second restart over unchanged records|Zero for empty or old-only input. Repeated startup is idempotent, no dispatch, no outstanding reservation and no changed evidence.|

**Parity checks.** Verify the day label and global Jev and judge totals, including current UTC findings tokens once. For sender grouping, use two tenants of sender A and one of B. Set a fixed half share of 12 Jev calls. Give A six current calls across both tenants and B one. With five global units free, a fresh three-call reservation must fail for A and fit for B. Use independent fresh instances or release successful reservations. Follow the [sender meter pattern](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/online_test.go#L542-L554). Repeat with judge tokens and a nonbinding Jev cap. Verify the rolling seven-day sender population is unchanged.

For sampling use a perDay cap, unrelated fingerprints and ample rate capacity. With one current non-golden row at cap one, require daily_cap only for its tenant and kind. Prior-day and golden rows must not seed it. Check both lanes with fresh instances following [TestSampler_DailyCap](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/online/sampler_test.go#L28-L49). Keep hourly state, sample-unit semantics, golden quotas, restricted views, retention and score persistence outside this change.

**Decision rule.** Require a discriminating failure on A, unchanged matching-date behavior, passing UTC invariants on B and no new suite failures. Stop for unexplained baseline behavior, dependency drift or scope expansion. A later optional isolated end-to-end check could use [countingDecisionServer](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/internal/api/decisioncap_test.go#L16-L37) and synthetic telemetry. QA Agent integration would require separate approval.
