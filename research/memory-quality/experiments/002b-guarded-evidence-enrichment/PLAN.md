# 002-B · Guarded evidence enrichment

2026-12-23. Validate OSS-024 against OSS-030. Can two independent Native clients preserve independently applicable sources without undoing corrections? Test the published implementation as-is. The historical [002](../002-evidence-preservation/PLAN.md) data, labels and runner are read-only. No paid calls or upstream activity.

| Arm | Pin and path |
|---|---|
| A | upstream v2.22.2 cd5df3b178e24072ab28e3f93d65213ed31087e4, legacy SDK |
| B | owner 5a5057e05a40fc668aa3f39f95b26dc6b66476fd, direct child, legacy SDK calls |
| C | same child, FetchPersisted / AppendEvidence, caller checks exact active claim before retry |
| D | isolated admin Kubernetes replacement with resourceVersion on stock stores |
| E | conditional on newer main. Fetch resolved main and owner main to A. No separate E. |

Use Go 1.27.5, darwin/arm64, envtest 1.34.0 + etcd 3.6.4, real CRDs, cmd/xray, isolated loopback Native HTTP, independent sessions, scratch directories. Keyword mode except synthetic local deterministic embedding response for indexing. No external model. Use Experiment 002 flags for replay. For load use the upstream test arrangement with one trusted loopback proxy hop and synthetic source IPs to separate throttling from storage work. No permission changes. Use dedicated stores across arms and repetitions, distinct new objects to reset rounds within a store. Independent authorizer and scheduling tests may use real handlers against envtest as explicitly labeled supplements. Record failures separately and rerun setup failures with a new store.

[Hypotheses](HYPOTHESES.md) · [Schedule](SCENARIOS.md) · [Decision rule](ACCEPTANCE-CRITERIA.md) · [Inputs](fixtures/matrix.json) · [Oracle](fixtures/expected.json). Protocol revision is the introducing Git commit. No measured runs before freeze.

[Reporting-service supplement](REPORTING-PROTOCOL.md) · separate request numbering, hypotheses, schedule and scoring frozen before the additional runs.
