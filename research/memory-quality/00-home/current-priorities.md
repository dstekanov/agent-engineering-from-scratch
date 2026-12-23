# Current priorities

As of 2026-12-23.

[Experiment 003](../experiments/003-retrieval-algorithms/PLAN.md) is complete for the frozen fixture. The three arms and the separate HNSW replay are verified. A matched old/new X-Ray benchmark remains a source-review follow-up, contingent on identifying the local runtime revision.

1. Experiment 001 originals have been imported. The fixture hashes, raw response counts, aggregates and adjusted Q13/Q16 subsets were independently checked. The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the limits of evidence and the build and reproduction checks.
2. The original planned matrix remains PARTIAL and the upstream contribution decision remains NO-GO.
3. [Experiment 002](../experiments/002-evidence-preservation/RESULTS.md) established the lost update and correction rollback. [002-B](../experiments/002b-guarded-evidence-enrichment/RESULTS.md) confirmed the narrow persisted fix. **OSS-024 and OSS-030 remain open. NO-GO for submitting 5a5057e.**
4. Prioritize SDK-created target visibility, pending legacy write ordering, deadline semantics, ancillary note persistence and the ADR-071 storage contract. Compare the narrow API with [generic conditional update](../knowledge/decisions/002-native-conditional-memory-update.md) after settling these boundaries. [Review criteria and future studies](../experiments/002b-guarded-evidence-enrichment/CONTRIBUTION-DECISION.md).

No upstream activity or paid calls authorized. The dated log preserves historical decisions.
