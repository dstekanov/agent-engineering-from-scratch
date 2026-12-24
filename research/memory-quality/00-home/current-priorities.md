# Current priorities

As of 2026-12-23.

[Experiment 003](../experiments/003-retrieval-algorithms/PLAN.md) is complete for the frozen fixture. The three arms and the separate HNSW replay are verified. A matched old/new X-Ray benchmark remains a source-review follow-up, contingent on identifying the local runtime revision.

1. Experiment 001 originals have been imported. The fixture hashes, raw response counts, aggregates and adjusted Q13/Q16 subsets were independently checked. The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the limits of evidence and the build and reproduction checks.
2. The original planned matrix remains PARTIAL and the upstream contribution decision remains NO-GO.
3. [Experiment 002](../experiments/002-evidence-preservation/RESULTS.md) established the lost update and correction rollback. [002-B](../experiments/002b-guarded-evidence-enrichment/RESULTS.md) confirmed the narrow persisted fix. **OSS-024 and OSS-030 are paused. NO-GO for submitting 5a5057e.**
4. Owner paused OSS-024 / OSS-030 and async persistence follow-up. Experiment 002-B remains complete. No 002-C run or implementation PR planned. Return to the contribution register. OSS-025 (agent-directed memory maintenance) and OSS-026 (retrieval evaluation) are discovery candidates. OSS-028 is a small documentation candidate: [Kinds](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/spec.md#L75-L85) lists no expiry for hypothesis and unknown while Retention and [defaultTTLByKind](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L34-L47) specify one and seven days respectively. Source review only. No upstream submission.

No upstream activity or paid calls authorized. The dated log preserves historical decisions.
