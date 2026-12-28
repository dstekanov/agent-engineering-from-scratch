# EGO-008 · UTC startup results

## Red and green

On fdbc73d plus [only the test](https://github.com/dstekanov/ego/commit/e4afbf77c4ae88faf797f07116ca9dbe6b1fbac1), the UTC control passed. The west and east subtests failed. The same focused command with the [cutoff change](https://github.com/dstekanov/ego/commit/9cf23f4e0c8eef904f7a7e296e331154e6687c49) passed all three. The existing API and online tests passed separately with the new test excluded before the fix. Selected verbatim output from the failing run follows.

```text
    online_test.go:219: restored {JudgeTokens:100000 JevCalls:3 day:}, want 1 Jev call and 50000 judge tokens
    online_test.go:230: sender a: reserved = false, want true
    online_test.go:234: sender a: decision = {Sample:false Lane: Reasons:[] Skip:daily_cap}, want sample = true
    online_test.go:219: restored {JudgeTokens:0 JevCalls:0 day:}, want 1 Jev call and 50000 judge tokens
    online_test.go:230: sender b: reserved = true, want false
    online_test.go:234: sender b: decision = {Sample:true Lane:base Reasons:[base] Skip:}, want sample = false
```

The test stores two distinct sessions at 2028-02-29 23:59:59.999Z and 2028-03-01 00:00:00.000Z. At 11:00Z the same instant spans three local dates. Only the second session belongs to the UTC day. Each sender had 50,000 tokens on its respective day. The west failure also exhausted the global cap, so that failure alone cannot isolate the sender limit.

[Red](evidence/red.txt) · [Green](evidence/green.txt) · [Reversal](evidence/reverse.txt). Putting just the pristine production file back via a Go overlay on B under Pacific/Kiritimati reproduced the same six diagnostics. All three tests in the extended run (fork regression, calendar, compatibility) passed three times under the race detector with process TZ Etc/GMT+12.

## Independent binary comparison

**2026-12-28, 21:54 UTC.** Unmodified A matched the UTC oracle in 72/96 readings, B in 96/96. Every change corrected a mismatch. Each cell gives **Jev calls / judge tokens** from unrestricted `GET /api/online/status`. Each combination of history, zone and binary had three private database copies and two successive starts per copy. Every repeat agreed. Two matching zones are grouped. [All 192 readings](evidence/comparison.csv) · [Inputs](evidence/inputs.json)

|Persisted history|UTC oracle|A behind|A same (both)|A ahead|B all four zones|
|---|---:|---:|---:|---:|---:|
|Mixed|1 / 13|3 / 31|1 / 13|0 / 0|1 / 13|
|Empty|0 / 0|0 / 0|0 / 0|0 / 0|0 / 0|
|Previous only|0 / 0|2 / 18|0 / 0|0 / 0|0 / 0|
|Current only|1 / 13|1 / 13|1 / 13|0 / 0|1 / 13|

The templates contain distinct sessions at UTC midnight −2 ms, −1 ms and exactly midnight. Each costs one call and respectively 7, 11 and 13 tokens. The seed test used upstream SQLite insertion on A. No direct SQL edits. Each launch used a fresh process and loopback ports. Initial database bytes matched within history, and evaluation rows stayed unchanged. Stored costs are synthetic. No traces or model requests were needed.

UTC and Etc/GMT+12 had the same date at run time. Pacific/Kiritimati was ahead. A **synthetic UTC−23 child zone** made the previous date observable in the same short window. It represents no production region. Logged process offsets and dates agreed with the intended zones. The injected-clock suite below separately used ordinary UTC−12. The original BR-12 captures were historical controls only. All nine archive hashes and all 36 observed Jev readings matched the [earlier review](../../knowledge/decisions/008-br12-review.csv).

The [driver](validation/compare.py) used integer division of Unix milliseconds by 86,400,000 for UTC-day membership. The [independent reader](validation/verify.py) used UTC calendar dates and reconstructed each fixture. Against the raw captures it checked child logs, times, rows and the entire status payload after removing spend. It also predicted A by applying the local calendar date as a UTC lower bound. All 96 local-date predictions for A and all 96 UTC predictions for B agreed. Both methods assume no future records. Reservations and queue stayed zero, counts stayed empty and all exits were clean. For mixed, empty, previous and current, the rolling 24-hour counts were 3, 0, 2 and 1. Automatic shares were 0.5, 1, 1 and 1. No other status difference occurred within any history. The 192 starts span one UTC day. They are repeated measurements of 16 history/zone combinations per binary.

## Injected clocks and compatibility

[Calendar table](evidence/calendar.csv) gives all 22 cases across UTC-01–15, including local times and expected and observed totals. Two fresh engines over each unchanged fixture always agreed. A passed 8/22 cases and B passed 22/22. Each mixed fixture used 4 calls / 17 tokens at D−1 ms, 1 / 11 at D and 2 / 13 at D+1 ms once elapsed, relative to the instant’s UTC day D. The just-before case uses the outgoing day. These are independent snapshots.

|Cases|UTC oracle and B|Observed A|
|---|---|---|
|01 UTC and Tokyo, 15 mixed UTC|3 / 24|3 / 24|
|02 behind, 06 just after, 07 month, 08 Jan 1, 09 after leap day, 11 repeat|3 / 24|7 / 41|
|03 ahead, 05 just before, 08 Dec 31, 14 current only|3 / 24|0 / 0|
|04 exactly midnight|1 / 11|5 / 28|
|10 Los Angeles at 00:05Z on both transition dates|3 / 24|7 / 41|
|10 either side of spring gap and autumn fold|3 / 24|3 / 24|
|12 empty|0 / 0|0 / 0|
|13 previous only|0 / 0|4 / 17|

The [compatibility probes](validation/matrix_test.go) used actual reserve, release and sampler decisions without scoring. [A observations](evidence/baseline-compatibility.txt) · [B observations](evidence/patched-compatibility.txt). For each of the base and boost probes, the expected spend was 7 / 9,031. A restored 10 / 13,031 west, 7 / 9,031 UTC and 0 / 31 east. B restored 7 / 9,031 in all six runs. The additional 31 findings tokens counted once.

- With fixed half shares of 12 calls and 16,000 tokens, sender a used six calls and 8,000 tokens across two tenants. Sender b used one and 1,000. For both a three-call Jev reservation and a separate 4,000-token judge reservation, B refused a and admitted b. Successful reservations were released. A refused both west and admitted both east. Global headroom also constrained A west.
- For each lane B returned `daily_cap` for each of the three current live streams. The older stream, a golden-only stream and another kind remained eligible. A also blocked the old stream west and allowed the current streams east. The zero-cost golden row tests sample exclusion only.
- The automatic share included a second sender exactly seven days old and excluded it one millisecond earlier in all three locations on both builds. At the next UTC boundary the meter cleared and the capped stream could sample again. These are engine-level observations. The binary API comparison did not exercise sender admission or submit work.

## Builds and quality gates

A and B used Go 1.27.5, Node 22.24.0, npm 10.9.9 and macOS 26.7.3 ARM64. Go dependencies from binary metadata, module files, npm lock and UI file digest agreed. Both native builds used CGO_ENABLED=0 and the upstream release flags with version dev. The native Mach-O files link macOS system libraries. The extra Linux ARM64 builds were identified as statically linked ELF files and were not executed. [Manifests and commands](ARTIFACTS.md)

|Check|A|B|
|---|---:|---:|
|Full Go suite, top-level tests + subtests|769 + 128 passed|770 + 131 passed|
|API and online race runs|564 + 40 passed|565 + 43 passed|
|Full Go suite with CGO disabled|15 packages passed|15 packages passed|
|Embedded UI, TypeScript, Go build, vet, gofmt, diff check|Pass|Pass|
|Advisory UI lint|108 errors, 9 warnings|108 errors, 9 warnings|
|No-push Docker build|Blocked|Blocked|
|Local Go vulnerability scan|Not run|Not run|

No failed or skipped test in either normal suite or race run. Three packages reported no test files (skills, ui, flatted under node_modules). There is no separate npm test script. Test-name comparison added only the new test and its three subtests. ESLint output matched after normalizing worktree paths and spacing. Both UI builds warned about chunk size. The isolated home did not expose Buildx on the first try. Retrying with the installed plugin reached an unavailable Docker daemon. The existing [baseline CI](https://github.com/triageagent-dev/ego/actions/runs/51207161861) reported success including image and dependency checks. Those historical results do not cover B. No fork check runs were returned at verification. The default workflow targets main pushes and PRs.

## Diff review and decision

The [complete comparison](https://github.com/dstekanov/ego/compare/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1...472011fbd5b53d99b2072717b5e1276b96a02b8c) contains three commits, 48 additions and one deletion. GitHub independently reported three ahead and zero behind. Both main refs stayed at the baseline.

1. [e4afbf7](https://github.com/dstekanov/ego/commit/e4afbf77c4ae88faf797f07116ca9dbe6b1fbac1) adds 46 lines in `internal/api/online_test.go`. The existing fixture, shared stored history, fixed clock, fresh engine and stop channel keep the three subtests deterministic. The checks exercise all three consumers. The broader matrix stays external.
2. [9cf23f4](https://github.com/dstekanov/ego/commit/9cf23f4e0c8eef904f7a7e296e331154e6687c49) replaces one line of `OnlineEngine.Start` in `internal/api/online.go`. Previously the process supplied local year, month and day to a UTC constructor. Go truncates absolute durations from the zero time, which is UTC midnight. Thus `now.UTC().Truncate(24 * time.Hour)` produces midnight on the UTC date. UTC has no DST change. The original clock reading, including any monotonic component, stays available to every other consumer. Changing the shared lower bound avoids three independent conversions. The inclusive SQL, seven-day lookback, per-day meter and sampler algorithms remain intact.
3. [472011f](https://github.com/dstekanov/ego/commit/472011fbd5b53d99b2072717b5e1276b96a02b8c) adds the one-sentence startup contract to `docs/STATUS.md` under the [contribution checklist](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/CONTRIBUTING.md). No research harness or artifacts entered the fork.

A separate review pass checked all changed lines, traced the consumers again and reversed the production change in isolation. No unrelated production difference was found. This was a self-review with independent measurements. No second human or upstream review took place. See the [UTC contract and source map](../../knowledge/decisions/008-utc-review.md).

**Conditional GO.** The correction meets the local acceptance criteria. Before upstream submission, obtain the missing CI results on the patch and owner approval for the [reporting route](../../knowledge/decisions/008-contributing.md). Affected servers may gain or lose headroom relative to the old result. Future rows, retention, ownership of a pass crossing midnight, restricted tenant displays, golden quotas and [007 session replacement](../007-ego-budget-accounting/DECISION.md) remain separate. No conclusion about production prevalence, billing or model quality. No issue, PR, contact, merge, deployment or integration.
