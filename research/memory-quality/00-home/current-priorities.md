# Current priorities

As of 2026-12-23.

[Experiment 003](../experiments/003-retrieval-algorithms/PLAN.md) is complete for the frozen fixture. The three arms and the separate HNSW replay are verified. A matched old/new X-Ray benchmark remains a source-review follow-up, contingent on identifying the local runtime revision.

1. Experiment 001 originals have been imported. The fixture hashes, raw response counts, aggregates and adjusted Q13/Q16 subsets were independently checked. The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the limits of evidence and the build and reproduction checks.
2. The original planned matrix remains PARTIAL and the upstream contribution decision remains NO-GO.
3. [Experiment 002](../experiments/002-evidence-preservation/RESULTS.md) established the lost update and correction rollback. [002-B](../experiments/002b-guarded-evidence-enrichment/RESULTS.md) confirmed the narrow persisted fix. **OSS-024 and OSS-030 are paused. NO-GO for submitting 5a5057e.**
4. [OSS-028](https://github.com/dstekanov/x-ray/commit/e8a2ef0d01dddb6a11f9afa4aa00e11c30732297) [submitted as X-Ray PR #207](https://github.com/triageagent-dev/x-ray/pull/207). Two documentation rows only. OSS-018 and OSS-025 discovery started. An independent counterclaim linked via contradicts became stale after refutation in 3/3 Go store probes, versus 0/3 unlinked. Clarify relation semantics before adding a writer. No MCP or model run for OSS-018 / OSS-025. [Typed links and maintenance](../knowledge/patterns/typed-links-and-maintenance/README.md)

Only the OSS-028 PR was authorized. No paid calls. The dated log preserves historical decisions.
