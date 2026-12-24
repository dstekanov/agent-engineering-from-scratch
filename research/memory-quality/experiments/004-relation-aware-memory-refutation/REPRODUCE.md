# Reproduction

Work in a disposable clean checkout at the published revision. Enter this experiment directory. For offline verification use Python 3.11.9 with assertions enabled and Bash or zsh with pipefail. No network or model access is needed after checkout for the standard-library verifier.

```sh
set -eo pipefail
shasum -a 256 -c files.sha256
python3 -B verification/check.py | diff - verification/receipt.json
python3 -B scripts/design.py
shasum -a 256 -c protocol.sha256
python3 -B scripts/score.py
shasum -a 256 -c results.sha256
git status --short
```

The scorer and generator rewrite derived tables and fixtures deterministically. Never overwrite raw streams. To execute the notebook in a disposable copy, use a Python 3.11 virtual environment with its bin directory first on PATH.

```sh
python -m pip install -r notebooks/requirements.txt
python scripts/render.py
```

The renderer validates ten figures before saving. Kernel metadata and rendered bytes can vary. The original execution used local Jupyter TCP transport with synthetic data only. The kernel warned that TCP messages were unencrypted.

## Live stock replication on macOS arm64

Install Go 1.27.5 and Kubernetes envtest 1.34.0 assets for darwin/arm64. Export KUBEBUILDER_ASSETS pointing to the directory containing kube-apiserver and etcd. Verify the two binaries against [source hashes](sources.txt). The run uses macOS time -l. Use private scratch space on loopback. Run from this experiment directory, with no cluster credentials needed.

```sh
export GOTOOLCHAIN=go1.27.5
export W="$(mktemp -d)"
export X="$W/x-ray"
export D="$PWD"
git clone --depth 1 --branch v2.22.2 https://github.com/triageagent-dev/x-ray "$X"
test "$(git -C "$X" rev-parse HEAD)" = cd5df3b178e24072ab28e3f93d65213ed31087e4
(cd "$X" && go build -o "$W/xray" ./cmd/xray && go build -o "$W/probe" "$D/harness/main.go")
shasum -a 256 "$W/xray" "$W/probe"
sh scripts/run.sh run01
git -C "$X" status --short
```

The original clone selected main at the same commit. Go builds may embed source paths, so compare source and build context when binary hashes differ. The runner checks the clean source and protocol. Each process creates a new exclusive gzip output. The Native driver uses a transient local credential, administrative CR creation, explicit SDK Expire and Supersede for S16 and full-access Refute. It checks both seeded views, polls for acknowledged persisted statuses then records a single post-state fetch. Exact launch flags are in [main.go](harness/main.go).

Fresh traces are in the new scratch run directory. Keep private logs outside Git. To compare, create a separate analysis copy with only fixtures, policies, scripts and empty raw and results directories. Put the six new gzip files in that copy's raw directory. Run the scorer there and compare decisions, alignment and retrieval to the archived results. Do not expect matching timestamps, latency, preload retries or gzip checksums. The published verifier deliberately rejects changed records. Preserve any failure separately and use a fresh run ID on retry.

The supplemental source-contract check ran in the same upstream checkout.

```sh
(cd "$X" && go test ./pkg/memstore ./internal/xray -run '^(TestStore_RefuteCascadesOneHopToDerivedCitations|TestRefute_RetiresCellAndCascadesToDerivedCitations|TestMCP_RefuteAndConsolidateTools|TestMCPMember_RefuteNeverCascadesOntoOthersCells|TestStore_AddLinkRulesCapAndEviction|TestStore_ContextSpreadsActivationOverLinks)$' -count=1 -v)
```
