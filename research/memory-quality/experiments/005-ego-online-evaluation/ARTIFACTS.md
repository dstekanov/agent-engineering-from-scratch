# 005 · Evidence and reproduction

[Plan](PLAN.md) · [Supplement](SUPPLEMENT.md) · [Results](RESULTS.md) · [Environment and resource measurements](environment.json) · [File integrity](files.sha256)

## What was measured

The input freeze is `6d545a7` in local Git. See [protocol hashes](protocol.sha256), [synthetic generator](scripts/fixtures.py), [27 OTLP exports](fixtures/otlp.jsonl), [profile](fixtures/profile.json), [driver](scripts/run.py) and [supplement driver](scripts/supplement.py). Event time is fixed and distinct from server wall time. One JSON line contains arm, zero-based step, export body and SHA-256 of its compact, key-sorted UTF-8 JSON. Submitted bytes use this encoding. IDs deliberately recur across controls or retries. A new turn uses a new trace and unique span IDs. Synthetic operations are telemetry only. The ledger is fictional.

[run01](raw/run01/) · [run02](raw/run02/) · [run03](raw/run03/) · [clean replay](raw/replay/). Each directory holds a run manifest and 27 independent server records plus three [supplementary schedules](raw/run01/supplement/). Full ID is directory plus file stem. Each gzip is one original sanitized JSON record. The driver creates files exclusively. Preserve failed outputs in new directories. No failed measurement attempts in these four matrices. Primary processes overlapped on one host. Timings measure harness execution, including completion waits. No peak memory measurement. The clean run used new Git clones, empty module and build caches, new scratch data, the same host and toolchain, and the driver tree at 98daf1e. Original stock test outcomes are [filtered Go JSON](raw/go-tests.json.gz). [Reader](scripts/test_receipt.py) keeps test names, timestamps, durations, outcome, and the source stream hash. Local environment values, unfiltered logs, ephemeral credentials, transport headers, binaries and databases are excluded.

- `*-live` sends ordered batches across actual completion boundaries. `*-freshN` submits the same first N batches before first completion in a fresh server. One fresh sample is a real online run in its own archive. It provides the counterfactual for a skip. It does not count against live calls. G-order reverses the spans inside one export, with G-dup step zero as its comparator.
- `ingest` joins to the fixture by arm, step and digest. The acknowledgement alone cannot establish acceptance. Inspect immediate summaries, then `observations` for the full span view, current ADK conversation, online status, current database rows, run spec and result history, and explanation. REST data objects are decoded. The two online tables are read through a separate SQLite connection opened with mode=ro. Reads are successive, not a multi-API transaction. No writes through SQLite.
- `requests` records the exact UTF-8 decision body after EGO's transformations, external SHA-256, receipt and response-send times and deterministic reply. The stub returns a probability of 0.1 for DENIED anywhere in the state, 0.9 otherwise. This is a controlled discriminator. EGO selects, transforms, dispatches, aggregates and persists. The model name is synthetic. No scientific inference from score magnitude.
- H blocks the first HTTP response with an event. While held, capture A, append evidence, capture B and only then release. Verify the reservation and zero score rows before release and read back the score while B is open. Polling checks state or decision changes with deadlines. Completion timers use the unmodified defaults. Ordinary transient queue occupancy and reservations may be missed.
- S1 stores the exact dynamically marked OTLP body, its hash, returned case ID, decoded case data, golden replay results and deterministic interactive comparison. S2 restarts only its own temporary store. All sessions terminate and temporary archives are removed. A nonzero exit or recorded error requires review.
- [Independent reader](scripts/check.py) uses no driver code. It verifies delivery multiplicity and identity, parent intervals, completion, actual payload bytes, result IDs, turn selections, provider answers, arithmetic, status counters, database rows, API evidence, H ordering, S1 and S2. It compares normalized observations across matrices and emits [receipt.json](receipt.json), one matrix of common results. For step zero the request and score refer to the initial evaluation. Later first-completion fields refer to fresh controls. In H the first held snapshot has no score yet. The research-side projection only models these short, uncut, uniquely keyed turns. It never feeds EGO.

## Verify saved evidence

From this directory with Python 3.12 and assertions enabled. Use a new scratch directory outside both repositories. No inference or network is needed for this check.

```sh
set -eu
scratch=$(mktemp -d)
shasum -a 256 -c files.sha256
shasum -a 256 -c protocol.sha256
python3 -B scripts/fixtures.py "$scratch/otlp.jsonl"
cmp fixtures/otlp.jsonl "$scratch/otlp.jsonl"
python3 -B scripts/check.py > "$scratch/receipt.json"
cmp receipt.json "$scratch/receipt.json"
gzip -dc raw/run01/B-live.json.gz | python3 -m json.tool
```

## Repeat live on the measured pin

Use a fresh directory. Git, Python, Go with automatic toolchain selection, and public dependency access suffice. A web UI build is unnecessary. The clean build used the same Git objects cloned locally without hardlinks. The following fetches them from the public source. Check current main separately for any new investigation. Keep module and build caches outside the checkout. To compare same-hour history and same-day budgets, start away from UTC hour boundaries. Use an idle host with enough loopback ports and open files. Do not run the provider on an external interface.

```sh
set -eu
scratch=$(mktemp -d)
git clone --no-checkout --single-branch --branch main https://github.com/triageagent-dev/ego "$scratch/ego"
(
  cd "$scratch/ego"
  git checkout --detach fdbc73d32bfe246192941e6fba7fc374e4cdd0d1
  export GOCACHE="$scratch/cache" GOMODCACHE="$scratch/mod"
  go version
  shasum -a 256 go.mod go.sum
  go build -mod=readonly -trimpath -o "$scratch/ego-bin" ./cmd/ego
  go mod verify
  env -i PATH="$PATH" HOME="$HOME" TMPDIR="${TMPDIR:-/tmp}" GOCACHE="$GOCACHE" GOMODCACHE="$GOMODCACHE" go test -mod=readonly -count=1 -json ./... > "$scratch/test.jsonl"
  test -z "$(git status --porcelain)"
)
python3 -B scripts/test_receipt.py "$scratch/test.jsonl" > "$scratch/test-receipt.json"
for name in run01 run02 run03; do
  python3 -B scripts/run.py "$scratch/ego-bin" "$scratch/$name"
done
python3 -B scripts/supplement.py "$scratch/ego-bin" "$scratch/run01/supplement" "$scratch/run02/supplement" "$scratch/run03/supplement"
python3 -B scripts/check.py "$scratch/run01" "$scratch/run02" "$scratch/run03" > "$scratch/new.json"
cmp receipt.json "$scratch/new.json"
```

The actual first build used normal Go caches, with the same build flags. Stock tests ran once in the initial source checkout with only PATH, HOME and TMPDIR inherited. Each primary invocation used 16 workers. The clean run also passed Python's isolated-mode flag to run.py. The supplement accepts one or more new output directories. The saved matrices group its separately collected output under the matching run. Compare decoded outcomes across reruns. Run IDs, timestamps, durations and new golden case IDs naturally vary. The check expects the tested same-hour E history and same-day S2 conditions. This is replication on one machine, without independent human review.
