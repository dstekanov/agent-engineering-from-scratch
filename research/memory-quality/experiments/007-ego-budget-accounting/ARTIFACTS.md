# 007 · Evidence and reproduction

[Environment](environment.json) · [Main input hashes](protocol.sha256) · [Extension hashes](supplement.sha256) · [Complete inventory](files.sha256) · [Independent receipt](receipt.json) · [Joined ledger](ledger.jsonl.gz)

## Inventory and interpretation

|Version|Frozen inputs|Evidence|
|---|---|---|
|Registration 8a2ca8e|[Questions and controls](PLAN.md)|No outcomes|
|First 4f7d17c|[First inputs](raw/first-fixtures.json.gz) and the original scripts and protocol.sha256 in that Git tree|[45 records](raw/first/), 42 complete, three partial. [Timing correction](CORRECTION.md)|
|Revised b2e1067|[Generator](scripts/fixture.py), [configurations, schedules and bodies](fixtures.json) and [driver](scripts/record.py)|53 daytime arms each in [run01](raw/run01/), [run02](raw/run02/), [run03](raw/run03/) and [replay](raw/replay/)|
|Coordinator 8f034e2|[Midnight driver](scripts/midnight.py) launches the same frozen 12-boundary arm|[One natural rollover](raw/midnight/), four archives|
|Additional edad5b5|[Registration](SUPPLEMENT.md), [wrapper](scripts/extra.py) and [four schedules](extra.json)|[Four collections](raw/extra/), including the extra-clean clone|
|Independent review|[Reader](scripts/check.py) and [filtered stock tests](raw/stock.json.gz)|One normalized matrix in the receipt. Exact IDs, observed costs and times in raw files and joined ledger.|

- Directory and stem identify an archive. Each action beginning with a capital letter names a fixed OTLP export. The letter identifies a synthetic session and digits identify turns. AL submits an extra non-root span of the first trace. X lacks a matching profile. P uses parcel. Replay inputs substitute the generated case ID for @CASE@. Ingest captures include actual body hashes and acknowledgments. The [005 span builder](../005-ego-online-evaluation/scripts/fixtures.py) supplies fixed event times. Its synthetic tool outcome does not affect the constant Jev score. No score-accuracy claim.
- The process runs in a fresh home with four ephemeral loopback listeners. Its environment is constructed explicitly. EGO_DECISION_URL routes Jev to the fixture. The pinned GenAI SDK reads GOOGLE_GEMINI_BASE_URL and receives a nonfunctional synthetic key and a closed HTTPS proxy for external destinations. Both providers are deterministic local handlers. No network model access is needed. Real sender identities here mean use of EGO's own local sender interface with fictional names. The raw collection omits HTTP headers, secret files, sign-in material, service logs and database files. Captured provider prompts originate from [stock EGO](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/LICENSE) with generated content.
- The recorder uses only OTLP, supported HTTP operations, OS child lifecycle and read-only SQLite projections. Provider barriers block responses until a reservation, queue, concurrent request, purge or genuine UTC rollover is observed. Snapshots are successive reads, without a transaction across interfaces. A provider send time is not a client acknowledgment. Do not infer a missing internal event from a polling gap. No hand-constructed archive or injected EGO hook.
- In each compressed JSON, states[].n is the cumulative HTTP count across both families. states[].results carries historical run and result IDs and metric statuses. rows holds the current evaluation table. state holds relevant extra-spend and calibration keys. A held snapshot's counters precede the first released response at that barrier. calls[].op is a driver phase, which can cover multiple sessions. The independent reader extracts the actual labels from the provider bodies and joins to new result rows by identity, including overlapping work. Interrupted, purged-in-flight, system or findings calls can have no corresponding run. For multipart uploads the trace ID is the item identity. The provider reply is stored only when attempted. All times are UTC unless explicitly identified as a zone or stock-test offset.
- The ledger contains one line per archive with request-level rows, trace sets, meter observations, result IDs and request hashes. Request IDs are local to an archive. observed_state and held_states index the observation sequence from zero. They locate a group, so overlapping work can share these indices. They are not per-request reservation IDs. The receipt reports [Jev calls, judge tokens] in that order. reported sums only present metadata. answers counts usable decision answers or judge candidates, including a malformed diagnosis candidate. It does not count successful metrics. wire counts HTTP across both families. The day_dispatch_cost reference sums dispatch-day work with an observed settlement, excluding interactive requests and interrupted groups. versus_dispatch subtracts this from the displayed balance. after_anchor_exception removes documented transient anchor Jev calls. Purge policy and crossing-day ownership remain separate interpretation questions. change is the difference from the preceding settled snapshot. delta_utc checks UTC selection of the **surviving** rows plus current-day extras, so zero there can coexist with lost historical costs.
- The independent reader imports no recorder code. It checks input joins, identity and clocks, recorded provider bytes, delivered responses, settlement deltas, materialized costs and result stability, the local date cutoff and counterfactual UTC cutoff, paired controls, arm completeness and cross-run agreement. For BR-11 the admitted set can vary with queue order. Only distinct-session counts, admission and accounting are matched across repetitions. A repeated trial is not another independent workload.

## Offline check

Run from this directory with Python 3.12.4, assertions enabled and an IANA time zone database. Use fresh scratch output and never replace raw captures. The commands below keep local work in the repository's private Git directory. A cloned worktree with a separate Git directory can use any empty private scratch path.

```sh
set -eu
scratch=$(mktemp -d "$(git rev-parse --absolute-git-dir)/br-check.XXXXXX")
shasum -a 256 -c files.sha256
shasum -a 256 -c protocol.sha256
shasum -a 256 -c supplement.sha256
python3 -B scripts/fixture.py | cmp fixtures.json -
python3 -B scripts/extra.py generate | cmp extra.json -
python3 -B scripts/check.py "$scratch/ledger.gz" > "$scratch/receipt.json"
cmp receipt.json "$scratch/receipt.json"
gzip -dc "$scratch/ledger.gz" > "$scratch/ledger.jsonl"
gzip -dc ledger.jsonl.gz | cmp "$scratch/ledger.jsonl" -
gzip -dc raw/run01/14-b.json.gz | python3 -m json.tool
```

## Stock build and test

From this directory, with a Go launcher capable of the pinned toolchain and the environment above. Network access may be needed for public source and Go modules. Paths with spaces must stay quoted. The stock test output is filtered by the original 005 reader. Ignore transient local timings and stream hashes when comparing different executions.

```sh
set -eu
scratch=$(mktemp -d "$(git rev-parse --absolute-git-dir)/br-live.XXXXXX")
mkdir "$scratch/tmp"
export TMPDIR="$scratch/tmp"
pin=fdbc73d32bfe246192941e6fba7fc374e4cdd0d1
git clone --no-checkout https://github.com/triageagent-dev/ego.git "$scratch/ego"
(
  cd "$scratch/ego"
  git checkout --detach "$pin"
  go version
  shasum -a 256 go.mod go.sum
  go build -mod=readonly -trimpath -o "$scratch/ego-bin" ./cmd/ego
  go mod verify
  env -i PATH="$PATH" HOME="$HOME" TMPDIR="$TMPDIR" go test -mod=readonly -count=1 -json ./internal/online ./internal/api ./internal/judge ./internal/decision ./internal/adk > "$scratch/stock.jsonl"
  test -z "$(git status --porcelain)"
)
python3 -B ../005-ego-online-evaluation/scripts/test_receipt.py "$scratch/stock.jsonl" > "$scratch/stock.json"
git clone --no-hardlinks --no-checkout "$scratch/ego" "$scratch/ego-clean"
(
  cd "$scratch/ego-clean"
  git checkout --detach "$pin"
  GOCACHE="$scratch/cache" go build -mod=readonly -trimpath -o "$scratch/ego-clean-bin" ./cmd/ego
  go mod verify
  test -z "$(git status --porcelain)"
)
shasum -a 256 "$scratch/ego-bin" "$scratch/ego-clean-bin"
```

The recorder intentionally checks the measured executable hash. A materially different toolchain or platform calls for a separately reviewed measurement. No model credentials are required. Retain the output of a failed attempt and choose a new directory for a retry.

## Repeat the comparison

Continue from the previous block in a local clone containing the frozen research commits. For the recorded offset comparison use an evening UTC slot after 12:00 UTC when Kiritimati is on the next date and GMT−12 on the same date, leaving enough time before midnight. Keep runs away from UTC hour changes for comparable run grouping. The original trial launched run02 while run01 was running. Serialization below is also suitable because the processes, provider endpoints and files are independent.

```sh
set -eu
project=$(git rev-parse --show-toplevel)
rel=research/memory-quality/experiments/007-ego-budget-accounting
mkdir "$scratch/extra"
for name in run01 run02 run03; do
  python3 -B scripts/record.py "$scratch/ego-bin" "$scratch/$name"
  python3 -B scripts/extra.py "$scratch/ego-bin" "$scratch/extra/$name"
done
git clone --no-hardlinks "$project" "$scratch/repro"
git -C "$scratch/repro" checkout --detach b2e106749d9df1bd1071eed08204b4ec255ea2e5
git clone --no-hardlinks "$project" "$scratch/extra-clean"
git -C "$scratch/extra-clean" checkout --detach edad5b5b0c1ed01bb605e5e3e0b0a47d61b6f42d
clean="$scratch/repro/$rel/scripts/record.py"
python3 -B "$clean" "$scratch/ego-clean-bin" "$scratch/replay"
python3 -B "$scratch/extra-clean/$rel/scripts/extra.py" "$scratch/ego-clean-bin" "$scratch/extra/replay"
for name in run01 run02 run03 replay; do
  python3 -B scripts/check.py matrix "$scratch/$name" "$scratch/extra/$name" > "$scratch/$name.json"
  cmp "$scratch/run01.json" "$scratch/$name.json"
done
```

The next block **waits for a real midnight**. Start before 23:59:30 UTC on a machine that will stay awake. Each process first scores A, then holds B's response across the transition. Four trajectories share that transition. Comparing the normalized receipt intentionally excludes absolute dates, random IDs, durations and queue winner identity.

```sh
python3 -B scripts/midnight.py "$scratch/ego-bin" "$scratch/ego-clean-bin" "$clean" "$scratch/midnight"
python3 -c 'import json; print(json.dumps(json.load(open("receipt.json"))["common"], sort_keys=True, indent=2))' > "$scratch/reference.json"
for name in run01 run02 run03 replay; do
  python3 -B scripts/check.py matrix "$scratch/$name" "$scratch/extra/$name" "$scratch/midnight/$name" > "$scratch/full-$name.json"
  cmp "$scratch/reference.json" "$scratch/full-$name.json"
done
```

For the original partial collection use a detached research checkout of 4f7d17ce3e5ce929a0ce9eba12a14bfe7a6332f0, verify that tree's protocol.sha256 and run its scripts/record.py with a fresh output named first. The timeout observations are historical. There is no requirement to reproduce a driver failure on all machines. The reviewed captures contain no runtime database. Do not import a new recording without confidentiality review.

## Collection totals

Each complete matrix has 53 daytime arms, four supplementary arms and one boundary arm. Each contributed 211 Jev and 67 judge HTTP requests. The earlier 45 archives contributed 165 and 44 respectively. Across all 277 archives there were 1,321 requests, including 14 responses deliberately withheld, 25 HTTP 503 responses and five HTTP 400 responses. Success at HTTP level does not establish a usable score. The first 42 complete comparisons also matched their revised counterparts. No independent host or human replication. Wall, user and system times are per invocation. Timings overlap and should not be summed as elapsed study duration.
