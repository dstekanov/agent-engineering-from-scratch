# Experiment 002-B · Concurrent evidence preservation in X-Ray

**NO-GO for submitting this implementation.** The proposed operation protected an already persisted contribution and rejected stale evidence after a correction. An ordinary fetch could still return older evidence. A queued legacy write could still erase a guarded addition. These are reasons to discuss the design boundary before adding a public API.

[Results and execution matrix](RESULTS.md) · [Executed notebook](notebooks/002b.ipynb) · [Sequence diagrams](ANALYSIS.md) · [Decision](CONTRIBUTION-DECISION.md) · [Limitations](LIMITATIONS.md)

Start with the [reporting service schedule](REPORTING-PROTOCOL.md) for S01–S08. It adds a prospective replication to an earlier [Aster Quay protocol](PLAN.md) with different scenario numbers. The S07 compatibility check reuses that protocol's S15 records. [Original hypotheses](HYPOTHESES.md) · [Original scenarios](SCENARIOS.md) · [Acceptance criteria](ACCEPTANCE-CRITERIA.md)

[Environment and checksums](ENVIRONMENT.md) · [Inventory](ARTIFACTS.md) · [Reproduce](REPRODUCE.md) · [Reader receipt](verification/receipt.json) · [Upstream review](UPSTREAM-REVIEW.md) · [Architecture review](ARCHITECTURE-REVIEW.md) · [Alternatives](ALTERNATIVES.md)

Local synthetic envtest only. [Experiment 002](../002-evidence-preservation/RESULTS.md) remains unchanged. No upstream action.
