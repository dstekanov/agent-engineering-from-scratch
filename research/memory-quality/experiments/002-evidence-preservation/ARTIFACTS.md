# Experiment 002 artifact inventory

| Artifact | Contents |
| --- | --- |
| [Canonical plan](PLAN.md) | Original proposal, contribution-first amendment, frozen baseline protocol, and separately authorized local Kubernetes control |
| [Fixture](datasets/fixture.json), [labels](datasets/labels.json), [freeze hashes](datasets/SHA256SUMS) | Fictional claims, explicit applicability, independent sources, required refs, authorization expectations and arm definitions |
| [Go SDK harness](harness/main.go), [envtest runner](harness/run.py) | Wire-capture transport, ordered Native interleavings, cluster readbacks and process lifecycle |
| [Native originals](results/native/) | 51 original run directories with one manifest and one main JSONL trace each, plus three E10 post-restart traces |
| [Kubernetes control originals](results/cluster-control/) | Three additional E07 setup runs and the cluster-admin conditional replacement traces |
| [Metrics](results/metrics.json), [independent receipt](results/verification.json) | Per-run exact readback-derived measurements and separate verification from raw evidence |
| [Build metadata](results/upstream-build-info.txt), [release](results/upstream-release.json), [HEAD](results/upstream-head.txt), [tag refs](results/upstream-tag-refs.txt), [settings](results/xray-help.txt) | Independent resolution of the upstream revision and tags, Go dependencies and flags |
| [Reproduction](REPRODUCE.md), [result checksums](results/SHA256SUMS) | Executed commands, runtime versions, and checksums for all published result files |

MCP rows store the original SDK HTTP POST body and response body as JSON strings, plus status, timestamp and content type. Initialization and `tools/list` are included where issued. Headers, credentials and session transport metadata stay outside the trace. Kubernetes rows hold the full MemoryCell list at each barrier. Refutation data in a raw response can contain a base64-encoded JSON blob consisting of synthetic reason, evidence ID and timestamp. No runtime Secret objects went into this inventory. The original traces and manifests were copied byte for byte. Runtime logs, certificate/key data, environment paths and databases stayed outside Git.

## Upstream evidence and attempts

- Resolved remote HEAD and tags with `git ls-remote` and the latest release with `gh api repos/triageagent-dev/x-ray/releases/latest`. The upstream annotated release tag peeled to the current main commit. Public issue/PR enumeration used `gh api --paginate 'repos/triageagent-dev/x-ray/issues?state=all&per_page=100'` (186 listed records), matching titles and bodies for evidence refs, evidence enrichment, optimistic concurrency, resourceVersion, lost updates, supersede, refute, consolidation, dedup, conditional updates and compare-and-set. Read the related restore and shaping entries identified in the [result](RESULTS.md#contribution-candidates).
- The first attempt to query the executable version with `./xray --version` exited 2 because this binary has no `--version` flag. The help output and Go build metadata established flags and actual binary identity.
- The stock focused test suite passed in `pkg/memstore`, `pkg/xray` and `internal/xray` under Go 1.27.5. The exact invocation was `GOWORK=off go test -mod=readonly ./pkg/memstore ./pkg/xray ./internal/xray -run 'Test.*(Dedup|Consolidat|Persist|Supersed|Refut|GitOpsRestore|Resurrect|PrivateItem|Member_Changes|OriginOfAnEdit)'` from the upstream checkout.
- All 51 baseline and three control attempts completed on their first runtime invocation. No transport errors or persistence warnings appeared in the measured calls. Expected domain denials and CR conflicts remain in the original records. The first offline scoring check reported E10's full timestamp-bearing records as unequal. Field-by-field verification confirmed all changed values were creation, update or note-deadline timestamps; the final scorer reports exact and non-timestamp equality separately.
- The Kubernetes control uses the existing cluster-admin update contract. Its additional Native setup traces are preserved separately and excluded from the 51-run matrix. No inference was made about shared-secret Native users having cluster credentials or whether concurrent mixed writers always converge.
