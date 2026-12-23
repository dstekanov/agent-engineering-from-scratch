# Environment and pins

23 December 2026 UTC. macOS 26.7.3 (25G342), darwin/arm64, 12 logical CPUs, 36 GiB RAM. Go driver 1.23.5 with GOTOOLCHAIN=go1.27.5, Git 2.54.0, Python 3.11.9, kubectl v1.37.3. Installed envtest kube-apiserver v1.34.0 and etcd 3.6.4 (5400cdc). Actual X-Ray CRDs, namespace xray, standalone hack/devenv per store. SDK 2.0.0 source matched to each checkout, mcp-go v0.58.0, client-go v0.37.2, controller-runtime v0.25.2. No random scenario generator. OS allocates ports, UIDs, opaque versions and timestamps. The relay uses a random private path, never a fixture input.

| Build | SHA-256 |
|---|---|
| A/D · cd5df3b · cmd/xray | 56ff09f38076992f3e068d127027be050faac96f783275f44919bc5152851bec |
| B/C · 5a5057e · cmd/xray | 482bbca3c992959bfaa87bb28f9ebd5b71902b4d4908da564c438759d624d74e |
| A/D · devenv | 0d34e1736fc90c858505b570f17d663edfc8884a2ab917827c03aba11359a5bc |
| B/C · devenv | 5e358fea602c21a0ac84a879fe53c4dbd8b911c211432c0427e90e7418a0b099 |
| A/D · oss002 | e5e2e39bdc5b7c9ef3c37315bf72861b0610299a372148b30d14c9e92cc14ae3 |
| B · oss002 | 097d9726279fa29022f9e53ac9df14f3ad53e3c28a402d11c46b0f4893317bf4 |
| initial, scaling, costs · acb1e86 | fa32609d231180a6e44a14ac1f410d059ee14347b486db9d84461826ea1b6591 |
| waves, benchmark · 72f6e0d | 14a52c3c03a390300cf81bc8e52d2ff8b03ba5fa4ae13f117efdd11d359e5e19 |
| recovery, indexing · identical binaries, indexing change in 9375823 | c1756d85d1b22e50732e1ab3e5cb2e01f8daaf2879b30781bae1ff869626babb |
| serial · final main.go | 99a79267e9d2a0810c717ac6fca8da90848bf7b3f506296573b84cac2e0819ea |

[Full pins](PLAN.md) · [Build commands](REPRODUCE.md). Both detached sources remained clean. Driver3 was rebuilding after a Go cache lookup failure while the index gate was added. Its bytes match driver4. No inference, production accounts or external services in the runtime.

## Process and load controls

A/B/D use the original transport's 205 ms spacing, dynamic loopback ports and per-case dedup. Manifests contain normalized commands. Five concurrent stores per group. C uses [launch.py](scripts/launch.py) and [main.go](harness/main.go). Clean scratch HOME, GOGC=100, dev mode, separate node directories, Native streamable HTTP, UI/metrics/OAuth/dedup off, default search shaping, shared disposable test credential. SDK HTTP timeout 30 s. Synthetic per-ten-request address groups through the test transport and one trusted hop model multiple local clients. These timings exclude the normal single-IP throttle. No scope modifications. A loopback relay in front of envtest observes individual MemoryCell GETs, PUTs and status writes from the server. The independent observer bypasses it. No credentials or headers in public captures.

Startup poll 100 ms, persistence gate up to 500 × 10 ms plus request time, mirror poll every 10 ms up to two seconds. S10 kills the process immediately after recording SDK success. S11 sets POD_NAME separately and enables leader election, no mesh. Reviewed logs show node0 acquired the lease in each pair. S12 alone supplies an OpenAI-compatible loopback vector response [1,0,0] after 200 ms. Four invalidation cycles then one overlapping PUT per store. S13 holds one preconditioned PUT, releases after authoritative confirmation and waits 150 ms before readback. S14 returns 503 on GET, 403 on PUT, cancels before dispatch, holds a PUT 350 ms against 100 ms timeout, or drops a successful storage reply. Wait 400 ms before observer read. S17 serial uses one fresh store per size and path, 5 warm-ups, 1000 timed operations and reset between samples. No other experiment groups ran concurrently with serial. Machine background load uncontrolled.

## Reporting supplement

The driver built from both Go files uses the same official 5a5057e SDK for all three arms to hold the caller constant. A uses only its existing Fetch, Upsert and Supersede surface against the matched stock binary. The original compatibility replay independently uses each checkout's own SDK. Driver SHA-256 is `b467e8196f761b99f301a38c8de1f3dccc746cf1c558952c235b0fc7b1f6d641`. Earlier serial driver source is main.go at c34675b. Rehashed the original binaries, inspected their Go metadata and compared the public traces against local originals, including decompressed ZIP entries.

SDK creation, indexed CR gate, one SDK session per writer, one process per store except graceful S08. Five stores at a time, overlapping some Go checks. Explicit event IDs in [reporting fixture](fixtures/reporting.json), no embeddings. The subject string is inherited from the original experiment. The relay also records non-status PUT response objects or HTTP codes. Legacy checkpoints wait up to 200 × 5 ms for expected write responses, then 45 ms before independent GET. All arms poll the ordinary mirror up to about two seconds. C verifies persisted reads separately. The recorded expected PUT counter is a legacy waiting aid, unused for C where rejection may avoid PUT entirely. No operation reads an external cluster.
