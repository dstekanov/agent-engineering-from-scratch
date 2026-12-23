# Current priorities

As of 2026-12-22.

[Experiment 003](../experiments/003-retrieval-algorithms/PLAN.md) is complete for the frozen fixture. The three arms and the separate HNSW replay are verified. A matched old/new X-Ray benchmark remains a source-review follow-up, contingent on identifying the local runtime revision.

1. Experiment 001 originals have been imported. The fixture hashes, raw response counts, aggregates and adjusted Q13/Q16 subsets were independently checked. The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the limits of evidence and the build and reproduction checks.
2. The original planned matrix remains PARTIAL and the upstream contribution decision remains NO-GO.
3. [Experiment 002](../experiments/002-evidence-preservation/RESULTS.md) is COMPLETE. Compare a narrow evidence-only guard with generic conditional exact-ID update for OSS-024. The stock Native test lost an acknowledged ref in 3/3 runs and restored stale content after an in-place correction in 3/3. The separately authorized Kubernetes control rejected stale resource versions in 3/3. The next decision is design scope after reviewing the baseline with the operator.

No upstream publication or paid calls authorized. No assumption that a larger corpus alone solves confounding. This file owns current research priorities; the dated log preserves historical decisions.

4. OSS-024: [design proposal for opt-in conditional exact-ID update](../knowledge/decisions/002-native-conditional-memory-update.md). Raw critical trace readback agrees with Experiment 002; prefer generic guard as interface direction, feasibility remains open (durable acknowledgement, async writes and multi-replica paths), related OSS-030. No upstream action pending owner review.
5. Validate OSS-024 on matched v2.22.2 with [002-B](../experiments/002b-guarded-evidence-enrichment/PLAN.md).
