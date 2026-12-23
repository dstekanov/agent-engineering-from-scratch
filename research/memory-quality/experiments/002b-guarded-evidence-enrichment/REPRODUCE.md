# Reproduce 002-B

Start in this experiment directory in a clean checkout. The preceding experiment is required at its sibling path. The last step in each runtime launcher stops its own processes. Use a fresh scratch directory, no existing kubeconfig, and a local development machine. Do not publish scratch directories.

## Offline verification

Python 3.11 with assertions enabled and shasum suffice.

```sh
shasum -a 256 -c verification/SHA256SUMS
shasum -a 256 -c fixtures/SHA256SUMS
shasum -a 256 -c fixtures/reporting.sha256
python3 -B scripts/verify.py | cmp - results/original.json
python3 -B scripts/reporting.py | cmp - results/reporting.json
python3 -B scripts/receipt.py | cmp - verification/receipt.json
```

For a new execution of the [notebook](notebooks/002b.ipynb) use a temporary output. Recorded packages include Matplotlib 3.11.2, nbformat 5.11.1, nbclient 0.11.0 and ipykernel 7.4.0. The notebook runs both readers before plotting.

```sh
python3 -m jupyter nbconvert --to notebook --execute notebooks/002b.ipynb \
  --ExecutePreprocessor.timeout=180 --output-dir="$(mktemp -d)"
```

## New runtime observations

These are replay instructions. Earlier interrupted attempts have preserved originals and need no recreation. Use the darwin-arm64 Go, kubectl and envtest versions in [environment](ENVIRONMENT.md). For another platform select corresponding envtest assets and record new hashes. Run in a shell with a working Go module cache or network for public source dependencies. The experiment itself uses loopback.

```sh
set -eu
exp=$(pwd -P)
work=$(mktemp -d)
export GOTOOLCHAIN=go1.27.5 GOWORK=off
unset KUBECONFIG
git clone https://github.com/triageagent-dev/x-ray.git "$work/base"
git -C "$work/base" checkout --detach cd5df3b178e24072ab28e3f93d65213ed31087e4
git clone https://github.com/dstekanov/x-ray.git "$work/src"
git -C "$work/src" checkout --detach 5a5057e05a40fc668aa3f39f95b26dc6b66476fd
(
 cd "$work"
 curl -fsSLo envtest.tar.gz https://github.com/kubernetes-sigs/controller-tools/releases/download/envtest-v1.34.0/envtest-v1.34.0-darwin-arm64.tar.gz
 printf '%s  %s\n' 8afaf69ebd14177d8af37c044c28acafde016552517f42dfe732f42d2ecc52c7 envtest.tar.gz | shasum -a 256 -c
 tar -xzf envtest.tar.gz
)
export KUBEBUILDER_ASSETS="$work/controller-tools/envtest"
for tree in base src; do
 bin="$work/$tree-bin"
 mkdir "$bin"
 (
  cd "$work/$tree"
  go build -mod=readonly -trimpath -o "$bin/xray" ./cmd/xray
  go build -mod=readonly -trimpath -o "$bin/devenv" ./hack/devenv
  cd "$bin"
  unset GOWORK
  go work init "$exp/../002-evidence-preservation/harness"
  go work edit -replace="github.com/triageagent-dev/x-ray/v2=$work/$tree"
  cd "$exp/../002-evidence-preservation/harness"
  GOWORK="$bin/go.work" go build -mod=readonly -trimpath -o "$bin/oss002" .
 )
 shasum -a 256 "$bin/xray" "$bin/devenv" "$bin/oss002"
done
(
 cd "$work/src"
 go build -trimpath -mod=readonly -o ../report "$exp/harness/main.go" "$exp/harness/reporting.go"
 go build -trimpath -mod=readonly -o ../driver "$exp/harness/main.go"
)
shasum -a 256 "$work/driver" "$work/report"
DRIVER=report python3 scripts/launch.py "$work" reporting 5 S01 S02 S04 S05 S06 S08 S03
```

A small replay can specify individual IDs instead, e.g. `DRIVER=report python3 scripts/launch.py "$work" example 1 S02-1-A S02-1-B S02-1-C`. The launcher records each job's exit in run.json even when the batch command exits successfully. Inspect those files. Never overwrite a run. For compatibility and original controls run the following separately.

```sh
python3 scripts/legacy.py "$work"
python3 scripts/launch.py "$work" functional 3 S02 S04 S05 S06 S07 S08 S09 S10 S11 S12 S13 S14 S16
python3 scripts/launch.py "$work" waves 1 S03
python3 scripts/boundary.py "$work"
python3 scripts/launch.py "$work" serial 1 S17
```

The legacy adapter applies only the pin and repetition changes to the prior Python launcher in memory. Original outputs B2E07 and B2E08-correct replace only B E07-r9 and E08-correct-r2 using the same pin with `--arm E07 --repeat 9` and `--arm E08-correct --repeat 2` in separate output and runtime directories. Driver versions are in [environment](ENVIRONMENT.md). The replay combines accepted fixes, including deterministic S12 and S17 close synchronization. The original driver can be recovered with `git show c34675b:research/memory-quality/experiments/002b-guarded-evidence-enrichment/harness/main.go` for the serial series. Original launch concurrency for every preliminary batch was not recovered. A rerun will differ in identity, timing, interleavings and possibly outcomes. The original reader audits the exact historical batch layout, including known partial streams. Use a separate output for new results. The reporting reader can run in a disposable checkout with the new reporting folder in place of the archived one. Review before importing. The collector accepts a new output directory followed by named batches, for example `python3 scripts/collect.py "$work" "$work/review" reporting waves serial boundary functional`. It also collects any existing legacy groups. Never add runtime logs, relay configs or Kubernetes credentials.

## Candidate checks

[Check output](verification/checks.txt) records command status then lint, package, integration and race output. Formatting returned no text. Use a separate throwaway detached copy to avoid writing into measured sources.

```sh
git clone --local --no-hardlinks "$work/src" "$work/checks"
(
 cd "$work/checks"
 git checkout --detach 5a5057e05a40fc668aa3f39f95b26dc6b66476fd
 (unset KUBEBUILDER_ASSETS; make fmt && make lint && make test)
 git diff --exit-code
 go test -count=1 -v ./internal/xray -run 'TestNativeEvidenceCAS_|TestMCPMember_WriteToolsAreScopeGated'
 go test -race -count=1 ./pkg/memstore ./pkg/xray ./internal/xray -run 'TestNativeEvidenceCAS_|TestMCPMember_|Test.*(Upsert|Fetch|Evidence|Persist|Mirror|Supersede)'
)
```
