# Reproduce Experiment 001

The pinned source commits, environment, configurations, run IDs, artifact hashes, and failed attempts are recorded in `results/experiment_manifest.json`. Run commands only against fresh experiment-owned services. Never point the harness to an existing X-Ray, memory, or embedding listener.

1. Verify the frozen files: `python3 harness/verify_dataset.py`.
2. From the workspace parent, ensure upstream clones exist at the commits in the manifest. Build outside Git: `cd ../upstream/x-ray && go build -o /tmp/xray-oss001 ./cmd/xray`.
3. For a fresh retrieval run, use an isolated X-Ray `hack/devenv` envtest cluster and synthetic MCP token. Read the token from that temporary runner's output and export it as `OSS001_MCP_TOKEN`; never write it to a tracked file. The captured experiment used Kubernetes envtest 1.34.0 and ports 19380 (HTTP), 19383 (MCP), 19390 (metrics).
4. Start the unmodified server with `--dev --namespace=xray --http-address=127.0.0.1:19380 --mcp-address=127.0.0.1:19383 --metrics-address=127.0.0.1:19390 --mcp-token-secret=xray-mcp-token --ui=false --search-recall-shaping=true --memory-write-dedup=false` for A. For C, change only `--search-recall-shaping=false`. Do not start an embedding endpoint.
5. From `harness/`, run `go run . --arm <arm-name> --url http://127.0.0.1:19383/mcp --corpus ../datasets/corpus.jsonl --queries ../datasets/queries.jsonl --out ../results/arms/<arm-name> --repetitions 3 --seed 20261217`. The exact original run IDs and responses remain in the checked-in artifacts.
6. Rebuild aggregates with `python3 harness/calculate_metrics.py`; verify dataset and artifact records as in `results/verification.json`.

The native SDK harness waits 210 ms between calls to respect the server's rate limit. The graph context fixture requires native MemoryCell link setup; lifecycle G/H use the dedicated lifecycle harness and distinct fresh disposable stores. See their source and captured JSONL before attempting those subexperiments. Ephemeral tokens, kubeconfigs, databases, binaries, and logs stay outside Git. Do not stop any process other than the PID owned by your fresh run.
