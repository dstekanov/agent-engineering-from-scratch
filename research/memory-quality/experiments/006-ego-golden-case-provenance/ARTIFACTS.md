# 006 · Evidence inventory and reproduction

[Plan](PLAN.md) · [supplement](SUPPLEMENT.md) · [correction](CORRECTION.md) · [environment](environment.json) · [manifest](files.sha256) · [receipt](receipt.json)

## What to inspect

|Freeze|Inputs and code|Original observations|
|---|---|---|
|d88e9d3|[Generator](scripts/fixtures006.py), [schedules](fixtures/schedules.json.gz), [oracle](fixtures/oracle.json), [profile](fixtures/profile.json), [capture](scripts/capture.py), [protocol hashes](protocol.sha256)|[run01](raw/run01/), [run02](raw/run02/), [run03](raw/run03/), [replay](raw/replay/)|
|3672d6e|[Extensions](scripts/extend.py), [schedules](fixtures/extension.json.gz), [oracle](fixtures/extension-oracle.json), [wide](fixtures/wide.json) and [email control](fixtures/unmasked.json) profiles, [driver](scripts/extra_capture.py), [hashes](extension.sha256)|[ext01](raw/ext01/), [ext02](raw/ext02/), [ext03](raw/ext03/), [ext-replay](raw/ext-replay/)|
|7315edc|[Paired REST listing reader](scripts/context_check.py), same P24 inputs|[Four additional controls](raw/context/)|
|9498143|[Independent reader](scripts/check.py), [filtered stock test outcomes](raw/stock.json.gz) and archived evidence|[Normalized comparisons](receipt.json)|

Each directory plus stem identifies an immutable run. Each ordinary collection has a manifest, driver and binary digests, schedule IDs and times. P24 controls carry binary and reader digests in each file. A fresh archive and process served each schedule. The dashboard, ingest and provider ran on loopback with ephemeral ports. The experiment used the [005 service helper](../005-ego-online-evaluation/scripts/run.py) and [synthetic span builder](../005-ego-online-evaluation/scripts/fixtures.py). Each service inherited only the supplied sandbox home and decision endpoint/model, with the state limit supplied by a short-lived launcher. No private server logs, databases, headers or temporary credentials in Git.

- The fixture gzip files contain JSON objects keyed by P number. Actions provide complete OTLP bodies or scripted label/manual operations. Replay replaces the single `@CASE@` marker with the actual case ID. The sent bytes are compact sorted JSON. OTLP event times are fixed. UTC capture times describe arrival. The oracle is read only during offline analysis.
- In an original gzip, `steps` are sequential observations. `first_call` through `end_call` is a half-open range into `calls`. Each call records actual UTF-8 body, digest, timestamp and reply. The provider uses 0.9 for tool choice, 0.1 for grounding and task on visible DENIED without RESTORED, 0.9 otherwise. No model inference. P33/34 add a response relay and `timing`. P33's late batch is in `during_hold`. The manual operations inside the barrier are recorded under timing.
- For score steps compare the OTLP acknowledgement, full span IDs, conversion, status, current rows and run history. For review steps inspect response, label history, case data, listings and actual eval-set reference when eligible. For replays inspect the versioned score rows and comparison. SQLite was opened read-only for observation. Reads across interfaces are successive, without a transaction across services.
- The independent reader checks fixture joins and IDs, actual paired tools and results, metric-specific coverage, request and response groupings, averages, label operations, case retention, reference membership, timing order, displayed means versus paired means, verdicts, oracle outcomes and matched controls. It compares normalized records across repetitions. It never imports capture code. The receipt stores common outcomes for **one** combined matrix. Random IDs, timestamps and timings stay in the originals. `different_wire` compares the score-supplying pass with v2. The content check strips regenerated invocation IDs only. It is specific to these fixtures.
- Clean reproduction used fresh local Git clones without hardlinks, a fresh Go build cache, the existing module cache, the same host and a new archive per schedule. Both executable hashes matched. Some matrices overlapped. Timings in the environment are elapsed, user and system seconds per command, including completion waits. No peak memory measurement. All experimental processes completed. P19, P27, P33 and P34 include expected HTTP refusals. P24's original option error remains in the record.

## Offline verification

From this directory with Python 3.12.4 and assertions enabled. Keep all original directories unchanged.

```sh
set -eu
scratch=$(mktemp -d)
shasum -a 256 -c files.sha256
shasum -a 256 -c protocol.sha256
shasum -a 256 -c extension.sha256
python3 -B scripts/fixtures006.py "$scratch/primary.gz"
python3 -B scripts/extend.py "$scratch/extension.gz"
cmp fixtures/schedules.json.gz "$scratch/primary.gz"
cmp fixtures/extension.json.gz "$scratch/extension.gz"
python3 -B scripts/check.py > "$scratch/receipt.json"
cmp receipt.json "$scratch/receipt.json"
gzip -dc raw/run01/P01.json.gz | python3 -m json.tool
```

Compressed fixture bytes may depend on Python and zlib. Compare decompressed JSON as well when diagnosing a platform difference. The independent reader pins the measured binary hash. A different platform or toolchain requires a separate reviewed replication.

## Stock build and live repetition

Use a new scratch directory from a research checkout containing 006. This fetches the measured source instead of relying on a pre-existing local clone. Go dependencies may require network access. Run away from hourly boundaries for complete multi-pass run history.

```sh
set -eu
scratch=$(mktemp -d)
git clone --no-checkout https://github.com/triageagent-dev/ego "$scratch/ego"
(
  cd "$scratch/ego"
  git checkout --detach fdbc73d32bfe246192941e6fba7fc374e4cdd0d1
  go version
  shasum -a 256 go.mod go.sum
  GOCACHE="$scratch/build" go build -mod=readonly -trimpath -o "$scratch/ego-bin" ./cmd/ego
  go mod verify
  env -i PATH="$PATH" HOME="$HOME" TMPDIR="${TMPDIR:-/tmp}" go test -mod=readonly -count=1 -json -run 'Golden|Anchor|Restore|Budget|Pending|InputCut|FitState|ClientMasks|Grown|CutInput|OnlineSpend|Context|StatePairs' ./internal/api ./internal/online ./internal/decision ./internal/adk > "$scratch/stock.jsonl"
  test -z "$(git status --porcelain)"
)
shasum -a 256 "$scratch/ego-bin"
python3 -B ../005-ego-online-evaluation/scripts/test_receipt.py "$scratch/stock.jsonl" > "$scratch/stock.json"
for name in run01 run02 run03; do
  python3 -B scripts/capture.py "$scratch/ego-bin" "$scratch/$name"
  python3 -B scripts/extra_capture.py "$scratch/ego-bin" "$scratch/ext-$name"
done
python3 -B scripts/context_check.py "$scratch/ego-bin" "$scratch/context/run01" "$scratch/context/run02" "$scratch/context/run03"
for name in run01 run02 run03; do
  python3 -B scripts/check.py "$scratch/$name" "$scratch/ext-$name" "$scratch/context/$name" > "$scratch/$name.json"
  cmp receipt.json "$scratch/$name.json"
done
```

For a clean fourth run, repeat the build in a fresh clone and the same three drivers once from a fresh research clone containing the local follow-up commits. Use new output directories and pass those three paths to the checker in the order shown. The remote publication at fb59f7e contains only the 005 baseline. Preserve any failed output before retrying with a new run ID. These are research commands for an isolated environment. Never disable masking for real data.
