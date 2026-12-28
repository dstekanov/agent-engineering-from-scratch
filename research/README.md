# Research

Independent engineering investigations into how AI agents retrieve, learn, reason and maintain evidence. Research records are separate from course labs.

| Research area | Focus | Status |
| --- | --- | --- |
| [Memory quality](memory-quality/00-home/index.md) | Native retrieval, evidence preservation, lifecycle and linked context | Active. Experiment 001 partial, Experiment 002 complete and independently verified, [002-B](memory-quality/experiments/002b-guarded-evidence-enrichment/RESULTS.md) complete with a NO-GO on the current implementation, Experiment 003 complete on its frozen fixture, [004](memory-quality/experiments/004-relation-aware-memory-refutation/README.md) verified on the relation and evidence suite. [005](memory-quality/experiments/005-ego-online-evaluation/README.md) verified EGO evaluation coverage and late telemetry on synthetic traces. [006](memory-quality/experiments/006-ego-golden-case-provenance/README.md) completed 50 golden provenance schedules. [007](memory-quality/experiments/007-ego-budget-accounting/README.md) confirmed that restarting EGO can admit extra synthetic evaluator work after session growth. [Standalone evidence](memory-quality/experiments/007-ego-budget-accounting/mre/RESULTS.md) verified across three primary trials. [UTC cutoff review](memory-quality/knowledge/decisions/008-ego-utc-midnight.md) is a separate candidate. |

[How we conduct research](PROTOCOL.md). Each area has an index, priorities, evidence-backed knowledge, experiments, session records, artifact references and an append-only log. Published findings include negative and inconclusive results. Source/fixture integrity, run configuration and independent verification are required before claiming reproduction; only public-safe artifacts are included.
