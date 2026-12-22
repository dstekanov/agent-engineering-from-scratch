# Reproduce Experiment 001

Run these commands from `research/memory-quality/experiments/001-native-memory-quality` in a public checkout. The [artifact inventory](ARTIFACTS.md) records which steps were verified during the import. The [original instructions](docs/REPRODUCE.md) preserve the earlier repository layout and run settings.

## Verify the captured results

```sh
shasum -a 256 -c results/import-checksums.sha256
python3 harness/verify_dataset.py
python3 harness/verify_import.py
```

Rebuild the aggregates in scratch space using Python 3.11 for exact byte comparison. The original scorer rewrites the three output tables beside its inputs.

```sh
oss001_exp=$(pwd -P)
oss001_replay=$(mktemp -d)
cp -R datasets harness results "$oss001_replay/"
(
  cd "$oss001_replay" &&
  python3.11 harness/calculate_metrics.py > metrics.stdout.json &&
  cmp results/metrics.json "$oss001_exp/results/metrics.json" &&
  cmp results/metrics.csv "$oss001_exp/results/metrics.csv" &&
  cmp results/latency.csv "$oss001_exp/results/latency.csv"
)
```

## Build the recorded X-Ray revision and harnesses

The Go workspace below keeps the original module replacement and public checkout intact. The workspace points the SDK at the same public X-Ray commit used for the server. AlwaysOn, EGO and Spot pins are in the [run manifest](results/experiment_manifest.json) for provenance. These tools are outside the executed harness path.

```sh
oss001_exp=$(pwd -P)
oss001_scratch=$(mktemp -d)
oss001_upstream="$oss001_scratch/x-ray"
export GOTOOLCHAIN=go1.27.5

git clone --no-checkout https://github.com/triageagent-dev/x-ray.git "$oss001_upstream"
git -C "$oss001_upstream" checkout --detach 669eddbb8cbec7dfd10c4ca0596bfac861f2f586
(
  cd "$oss001_upstream" &&
  GOWORK=off go build -mod=readonly -o "$oss001_scratch/xray" ./cmd/xray &&
  GOWORK=off go build -mod=readonly -o "$oss001_scratch/devenv" ./hack/devenv
)
(
  cd "$oss001_scratch" &&
  go work init "$oss001_exp/harness" &&
  go work edit -replace="github.com/triageagent-dev/x-ray/v2=$oss001_upstream"
)
(
  cd harness &&
  export GOWORK="$oss001_scratch/go.work"
  go test -mod=readonly ./... &&
  go run -mod=readonly . --help &&
  go run -mod=readonly ./lifecycle --help &&
  go run -mod=readonly ./graph --help
)
"$oss001_scratch/xray" --help
```

## Collect a new run in a disposable envtest stack

Use local Kubernetes 1.34.0 envtest assets for your platform and set `KUBEBUILDER_ASSETS` to their directory. The pinned helper needs the upstream CRDs under `config/crd` in its working directory. In a dedicated shell, with `oss001_scratch` and `oss001_upstream` set from the build step, start it in an empty runtime directory:

```sh
oss001_runtime=$(mktemp -d "$oss001_scratch/runtime.XXXXXX")
mkdir "$oss001_runtime/config"
ln -s "$oss001_upstream/config/crd" "$oss001_runtime/config/crd"
(cd "$oss001_runtime" && exec "$oss001_scratch/devenv")
```

The helper prints the temporary kubeconfig path and synthetic MCP token. Keep that output, the kubeconfig and the token in the disposable environment. In a second shell, use that runtime directory for `oss001_runtime`, set `oss001_shaping=true` and `oss001_dedup=false`, and start X-Ray on free loopback ports:

```sh
"$oss001_scratch/xray" --dev --namespace=xray \
  --kubeconfig="$oss001_runtime/.devenv/kubeconfig" \
  --http-address=127.0.0.1:19380 --mcp-address=127.0.0.1:19383 \
  --metrics-address=127.0.0.1:19390 --mcp-token-secret=xray-mcp-token \
  --ui=false --search-recall-shaping="$oss001_shaping" --memory-write-dedup="$oss001_dedup"
```

In the harness shell, export the synthetic token as `OSS001_MCP_TOKEN` and run A with the following arm name. For C, restart only the experiment-owned X-Ray process against the same envtest store with `oss001_shaping=false` and change the arm name to `C-lexical-shaping-off-write-dedup-off`. Keep the embedding endpoint unset.

```sh
oss001_arm=A-lexical-shaping-on-write-dedup-off
(
  cd "$oss001_exp/harness" &&
  GOWORK="$oss001_scratch/go.work" go run -mod=readonly . \
    --arm "$oss001_arm" --url http://127.0.0.1:19383/mcp \
    --corpus ../datasets/corpus.jsonl --queries ../datasets/queries.jsonl \
    --out "$oss001_scratch/rerun/arms/$oss001_arm" --repetitions 3 --seed 20261217
)
```

For lifecycle G and H, start a distinct fresh stack for each arm. Use `oss001_dedup=true` for `G-write-dedup-on` and `oss001_dedup=false` for `H-write-dedup-off`. From `harness/`, run `GOWORK="$oss001_scratch/go.work" go run -mod=readonly ./lifecycle --arm "$oss001_arm" --out "$oss001_scratch/$oss001_arm.jsonl"` with the matching arm and token.

For graph measurements, use a fresh stack and seed the five cells using `kubectl --kubeconfig="$oss001_runtime/.devenv/kubeconfig" create -f "$oss001_exp/datasets/graph/cells.yaml"`. From `harness/`, run `GOWORK="$oss001_scratch/go.work" go run -mod=readonly ./graph --out "$oss001_scratch/graph.jsonl"` with that stack's token. The graph fixture uses native MemoryCell links and the explicit context tool.

Give every new collection its own scratch directory and retain the checksummed archive. Tear down the server and envtest processes you started after collection.
