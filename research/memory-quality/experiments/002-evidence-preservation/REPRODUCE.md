# Reproduce Experiment 002

Run from this experiment directory. Replays create disposable envtest stores and write new outputs. The captured originals are under `results/`.

## Verify published records

```sh
shasum -a 256 -c datasets/SHA256SUMS
shasum -a 256 -c results/SHA256SUMS
python3 harness/score.py results/native | cmp - results/metrics.json
python3 harness/verify.py results/native results/metrics.json results/cluster-control | cmp - results/verification.json
```

The two Python readers operate on local artifacts without running X-Ray. The second independently checks the original wire and persistence records and the administrative control. The matching receipt covers the frozen fixture hashes, 51 independent Native runs and three supplementary stores.

## Recorded runtime

| Component | Identity |
| --- | --- |
| Upstream X-Ray | v2.19.3, `e4ebc41c3038546d8960fd8a810e82f60b12aaae`, detached, clean before and after |
| X-Ray executable | SHA-256 `087100ccbff6638b257c3d17ebeebceaddc76f8eb21f1736d70fc83e386cca9e` |
| Upstream envtest launcher | SHA-256 `598961ea0702d5ddad7fc2d8d03c3278a60b032a3e97cfa683989a3ccfb7c3b4` |
| Experiment Go client | SHA-256 `218ef09b402744aba8e334fe6f15839237f5f548c01ae5aaf6adb5811e88a792`, SDK source pinned to the server commit, SDK version 2.0.0 |
| Dependencies | mcp-go v0.58.0, Kubernetes client-go v0.37.2, controller-runtime v0.25.2. [Complete Go build metadata](results/upstream-build-info.txt) |
| Host tools | macOS 26.7.3 build 25G342, arm64, Go driver 1.23.5 with toolchain 1.27.5 forced for the build, Python 3.11.9, Git 2.54.0, kubectl v1.37.3 |
| Storage | envtest kube-apiserver v1.34.0, etcd v3.6.4, upstream MemoryCell CRDs, one etcd store per run |
| Asset digest | SHA-256 `8afaf69ebd14177d8af37c044c28acafde016552517f42dfe732f42d2ecc52c7` for the darwin-arm64 envtest release archive |

Build IDs record `CGO_ENABLED=1`, `GOOS=darwin`, `GOARCH=arm64`, `GOARM64=v8.0`, `-trimpath=true`, and `vcs.modified=false` for upstream. A rebuilt binary can differ with host tools and build metadata. Match the commit and record the new hashes before comparing results.

The run manifests record actual normalized arguments with the run-specific loopback addresses. Default server flags are recorded in [X-Ray help](results/xray-help.txt). Environment supplied to subprocesses consists of inherited executable search path, scratch HOME and TMPDIR, the selected envtest asset directory, and `GOGC=100`. The harness alone receives a synthetic MCP bearer from the disposable namespace. Kubernetes defaults and CRDs come from the unmodified upstream launcher. One instance listens on loopback, UI and metrics are disabled, recall shaping is on, and each arm sets its write dedup switch. Embedding endpoint, Vertex project, Gemini API key and mental maps are empty. OAuth, mesh, and leader election stay at their single-instance defaults.

## Build

The launcher, loopback Native MCP, SDK and Kubernetes store setup follow [Experiment 001](../001-native-memory-quality/REPRODUCE.md). This run uses the latest pinned release and a wire-recording SDK HTTP transport. The commands below use the recorded macOS arm64 assets.

```sh
oss002_exp=$(pwd -P)
oss002_scratch=$(mktemp -d)
export GOTOOLCHAIN=go1.27.5

git clone https://github.com/triageagent-dev/x-ray.git "$oss002_scratch/x-ray"
git -C "$oss002_scratch/x-ray" checkout --detach e4ebc41c3038546d8960fd8a810e82f60b12aaae
git -C "$oss002_scratch/x-ray" status --porcelain=v1

(
  cd "$oss002_scratch/x-ray" &&
  GOWORK=off go build -mod=readonly -trimpath -o ../xray ./cmd/xray &&
  GOWORK=off go build -mod=readonly -trimpath -o ../devenv ./hack/devenv
)
(
  cd "$oss002_scratch" &&
  go work init "$oss002_exp/harness" &&
  go work edit -replace="github.com/triageagent-dev/x-ray/v2=$oss002_scratch/x-ray"
)
(
  cd harness &&
  GOWORK="$oss002_scratch/go.work" go build -mod=readonly -trimpath -o "$oss002_scratch/oss002" .
)
shasum -a 256 "$oss002_scratch/xray" "$oss002_scratch/devenv" "$oss002_scratch/oss002"

(
  cd "$oss002_scratch" &&
  curl -fsSLo envtest.tar.gz https://github.com/kubernetes-sigs/controller-tools/releases/download/envtest-v1.34.0/envtest-v1.34.0-darwin-arm64.tar.gz &&
  printf '%s  %s\n' 8afaf69ebd14177d8af37c044c28acafde016552517f42dfe732f42d2ecc52c7 envtest.tar.gz | shasum -a 256 -c &&
  tar -xzf envtest.tar.gz
)
```

Use the local `kubectl` executable on PATH. The harness uses it for direct cluster readbacks, the E09 human-origin seed, and the separately labeled cluster-only control. Native scenario writes, fetches and lifecycle operations use the actual official SDK.

## Execute

```sh
python3 harness/run.py \
  --source "$oss002_scratch/x-ray" --bin "$oss002_scratch" \
  --assets "$oss002_scratch/controller-tools/envtest" \
  --output "$oss002_scratch/attempt-01" --runtime "$oss002_scratch/runtime-01" --workers 3

python3 harness/run.py \
  --source "$oss002_scratch/x-ray" --bin "$oss002_scratch" \
  --assets "$oss002_scratch/controller-tools/envtest" \
  --output "$oss002_scratch/cluster-control" --runtime "$oss002_scratch/runtime-cluster-control" \
  --workers 3 --arm E07 --cluster-control

python3 harness/score.py "$oss002_scratch/attempt-01" > "$oss002_scratch/metrics.json"
python3 harness/verify.py "$oss002_scratch/attempt-01" "$oss002_scratch/metrics.json" \
  "$oss002_scratch/cluster-control" > "$oss002_scratch/verification.json"
```

Use `--arm E07 --repeat 1` for the minimal lost-update replay with new output and runtime directories. In its trace, `snapshot_a` and `snapshot_b` precede both writes. `after_a` precedes B's write and includes a Kubernetes barrier. Inspect `after_b` for the saved result and `after_serialized_union` for the recovery control. E10 stops and restarts only X-Ray and compares against the same active envtest store.

Keep local runtime directories private. They contain synthetic credentials, kubeconfig, process logs, and runtime databases. The runner terminates the experiment-owned processes at the end of each arm. If a run is incomplete, preserve its output and use new directories for a retry.
