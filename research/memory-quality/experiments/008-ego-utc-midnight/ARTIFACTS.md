# EGO-008 · Evidence and reproduction

Local originals include separate worktrees, red and green logs, Go JSON test streams, per-command timing and memory records, UI logs, build manifests and binaries. Runtime databases and unfiltered output stay outside Git. Only reviewed synthetic data and summaries are included here.

## Inventory

- **A** · [fdbc73d32bfe246192941e6fba7fc374e4cdd0d1](https://github.com/triageagent-dev/ego/commit/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1) · [manifest](evidence/baseline-manifest.json) · [gate records](evidence/baseline-gates.json)
- **B** · [472011fbd5b53d99b2072717b5e1276b96a02b8c](https://github.com/dstekanov/ego/commit/472011fbd5b53d99b2072717b5e1276b96a02b8c) · [manifest](evidence/patched-manifest.json) · [gate records](evidence/patched-gates.json)
- **Test-first** · [red](evidence/red.txt), [green](evidence/green.txt), [production reversal](evidence/reverse.txt). Go INFO lines removed from excerpts. B’s gate file includes the intermediate red and existing-only runs before correction, then green before the documentation commit. Both build manifests use clean committed trees.
- **Matrix** · [Go overlay](validation/matrix_test.go) · [calendar readings](evidence/calendar.csv) · [A](evidence/baseline-compatibility.txt) and [B](evidence/patched-compatibility.txt) decision excerpts. Matrix exit 1 on A was expected. Each calendar row represents two matching starts per arm. Compatibility excerpts retain spend, admission and decision lines.
- **AB01** · [seed overlay](validation/seed_test.go) · [driver](validation/compare.py) · [inputs and hashes](evidence/inputs.json) · [observations](evidence/comparison.csv) · [independent reader](validation/verify.py). Wall time 19.02 s including seed preparation. Maximum RSS reported by macOS time was 647,430,144 bytes. Three repetitions × two starts × two builds × four histories × four zones. No paid inference.
- **Integrity** · [SHA-256 inventory](files.sha256) covers the evidence and validation code. Local gate records preserve stdout hashes even when the full stream is excluded. Binary inspection commands have paths made relative. Local raw files, including SQLite and per-process logs, are excluded. No private inputs are needed.

|Binary|Bytes|Build seconds|SHA-256|
|---|---:|---:|---|
|A macOS|37,716,002|3.251|`41a09b83468c353db8560962367a48ffac2531bc3abf2bb0c77d211265e0ea69`|
|B macOS|37,716,002|3.575|`eaeb3ceab92c903d7794a4551c7f24b785bcb082420f6ed21a7628bc4cdcf704`|
|A Linux|36,896,928|22.097|`a9494783ca614a98063c15920a74536319ef3202a964c7b97b314f65a569a809`|
|B Linux|36,896,928|2.818|`0cd6f3ef04b93e912935fc13e9629c407e9e3a663b27c354f143d36a48461b8a`|

Recorded OS and tools are in each manifest. Additionally Python 3.11.9, system tzdata 2026f and zic were used. Builds shared caches. Durations are observations only. The UI digest hashes the concatenation, in sorted path order, of each relative file path beneath ui/dist (including the ui/dist prefix), a colon, its hexadecimal SHA-256 and a newline. The restored tracked .gitkeep is included. The full diff from `git diff upstream/main..HEAD --binary` had SHA-256 `6fbb53aff408d126fea23f492bc64aa68afd412673d8827bc707cf1a64c8aea3` with the recorded Git version.

## Reproduction

From this experiment directory, use a clean development shell with no agent environment, provider keys or service configuration. Keep Python assertions enabled. Recount saved observations offline first.

```sh
shasum -a 256 --check files.sha256
python3 -B validation/verify.py evidence/comparison.csv
```

For a fresh comparison, use Go 1.27.5 (including its gofmt), Node 22.24.0 and npm 10.9.9. These commands reconstruct separate worktrees under a fresh directory, with no installation. Run the builds on macOS ARM64 to execute them locally. Set GOOS=linux and name the output ego-linux instead for the additional static build. Build timings and database byte hashes can vary.

```sh
v="$PWD/validation"
work=$(mktemp -d)
git clone --branch fix/utc-budget-restoration https://github.com/dstekanov/ego.git "$work/patched"
cd "$work/patched"
git remote add upstream https://github.com/triageagent-dev/ego.git
git fetch upstream main
git switch --detach 472011fbd5b53d99b2072717b5e1276b96a02b8c
git worktree add --detach ../baseline fdbc73d32bfe246192941e6fba7fc374e4cdd0d1
cd "$work"
export TZ=UTC
for arm in baseline patched
do
  mkdir -p "builds/$arm"
  (
    set -e
    cd "$arm"
    (cd ui && npm ci && npm run build && npx tsc -b)
    git restore -- ui/dist/.gitkeep
    CGO_ENABLED=0 GOOS=darwin GOARCH=arm64 go build -trimpath \
      -ldflags "-s -w -X github.com/triageagent-dev/ego/internal/api.Version=dev" \
      -o "../builds/$arm/ego" ./cmd/ego
    go build ./...
    go vet ./...
    gofmt -l .
    go test -json -count=1 ./... > "../$arm-suite.jsonl"
    go test -race -json -count=1 ./internal/api ./internal/online > "../$arm-race.jsonl"
    CGO_ENABLED=0 go test -count=1 ./...
    git diff --check fdbc73d32bfe246192941e6fba7fc374e4cdd0d1 HEAD
  )
done
```

Verify gofmt produced no paths. To isolate the production change without editing either worktree, run the new test on B and then substitute A’s online.go with an overlay. The second command should fail only west and east.

```sh
python3 -c 'import json,sys; print(json.dumps({"Replace":{"internal/api/online.go":sys.argv[1]}}))' \
  "$work/baseline/internal/api/online.go" > reverse.json
(cd patched && go test -v -count=1 -run '^TestOnlineEngine_RestoresUTCDay$' ./internal/api)
(cd patched && TZ=Pacific/Kiritimati go test -overlay ../reverse.json -count=1 -v -run '^TestOnlineEngine_RestoresUTCDay$' ./internal/api)
```

Run `npm run lint` in each ui directory separately as an advisory check. Recreate the external test overlay with an absolute source path. The baseline is expected to exit 1. Inspect its specific failures. The patched suite must pass.

```sh
python3 -c 'import json,sys; print(json.dumps({"Replace":{"internal/api/matrix008_test.go":sys.argv[1]}}))' \
  "$v/matrix_test.go" > matrix.json
(cd baseline && go test -count=1 -v -overlay ../matrix.json -run '^Test(Calendar|Compatibility)008$' ./internal/api)
(cd patched && go test -count=1 -v -overlay ../matrix.json -run '^Test(Calendar|Compatibility)008$' ./internal/api)
```

For the exact recorded calendar relationships use an evening slot such as 21:30 UTC, away from a date transition. The raw reader below expects the recorded four-zone evening design. The driver seeds relative to the current UTC date and uses only the child’s TZ. It creates fresh synthetic history through a test overlay. No model configuration or OTLP token is supplied. EGO's corresponding startup warnings are expected. Every HTTP listener is loopback-only.

```sh
python3 -B "$v/compare.py" baseline builds/baseline/ego builds/patched/ego fresh
python3 -B "$v/verify.py" fresh
```

The recorded run used an isolated home and explicit Go module/build caches. Manifests give the actual commands and timings. The commands above are a reconstruction guide. The reader was executed against both the retained raw run and the reviewed CSV. The no-push container build was blocked on both arms. See [results](RESULTS.md#builds-and-quality-gates).
