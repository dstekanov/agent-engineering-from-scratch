# Current priorities

As of 2026-12-28 UTC.

**OSS-018C** · Owner review of the [five alignment questions](../knowledge/patterns/typed-links-and-maintenance/oss-018c-design-review.md#questions-to-resolve-before-any-prototype) is next. [#208](https://github.com/triageagent-dev/x-ray/issues/208#issuecomment-8075001322) already covers this scope. Keep the current cascade. A separate create-only Native writer is conditional on agreement and owner authorization. Defer impact preview. OSS-025 cognitive benefits remain unmeasured.

## EGO evaluation roadmap

The [ten follow-up commits through c271748](https://github.com/dstekanov/agent-engineering-from-scratch/commit/c27174810a2a2061be254ddc639ef7c92246ee38) published 006 and the [005-S2b control](../experiments/005-s2b-ego-budget-restoration/README.md) after [005](../experiments/005-ego-online-evaluation/README.md). [007 was published](https://github.com/dstekanov/agent-engineering-from-scratch/commit/b0032457346c51485359303a204c378372d1a364). [Three follow-ups through bfbd747](https://github.com/dstekanov/agent-engineering-from-scratch/commit/bfbd747a4b2ecd5a4387753eb144361e5f75df47) published the standalone evidence and original candidate 008. Local-status notes in those records describe earlier checkpoints. No upstream implementation or outreach authorized.

### EGO contribution register

|Independent candidate|Decision and next step|
|---|---|
|[008 · UTC midnight restoration](../knowledge/decisions/008-ego-utc-midnight.md)|[CONDITIONAL GO](../experiments/008-ego-utc-midnight/RESULTS.md). [Fork branch](https://github.com/dstekanov/ego/tree/fix/utc-budget-restoration) verified at 472011f. B matched 96/96 readings. Confirm Docker and dependency CI for B, then review the [reporting route](../knowledge/decisions/008-contributing.md) with the owner. Research commit local only.|
|[007 · Same-day budget restoration](../experiments/007-ego-budget-accounting/DECISION.md)|GO for owner review of [same-day regression criteria](../experiments/007-ego-budget-accounting/mre/ACCOUNTING.md). [Offline verification](../experiments/007-ego-budget-accounting/mre/RESULTS.md) confirmed 3/3 enforcement differences and 3/3 split controls. Review cost-column compatibility and original sender attribution before implementation. Keep 008 separate.|
|[006 · Golden case provenance](../experiments/006-ego-golden-case-provenance/DECISION.md)|CONDITIONAL GO for a documentation and test discussion on P01/P02. Clarify saturation and partial replay separately.|
|[005 · Score freshness](../experiments/005-ego-online-evaluation/DECISION.md)|CONDITIONAL GO for clarification. Keep the growth policy, deterministic verification of writes and independent evidence checks.|

## December 25 checkpoint

[Experiment 004](../experiments/004-relation-aware-memory-refutation/RESULTS.md) completes the OSS-018 and OSS-025 refutation study on the frozen suite. OSS-018 / OSS-025 [fork review](../knowledge/patterns/typed-links-and-maintenance/fork-review.md). Go probe repeated three times. Prioritize explicit typed linking, defer refutation preview. No model inference or upstream submission. [OSS-028 PR #207](https://github.com/triageagent-dev/x-ray/pull/207) merged.

## Other priorities

[Experiment 003](../experiments/003-retrieval-algorithms/PLAN.md) is complete for the frozen fixture. The three arms and the separate HNSW replay are verified. A matched old/new X-Ray benchmark remains a source-review follow-up, contingent on identifying the local runtime revision.

1. Experiment 001 originals have been imported. The fixture hashes, raw response counts, aggregates and adjusted Q13/Q16 subsets were independently checked. The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the limits of evidence and the build and reproduction checks.
2. The original planned matrix remains PARTIAL and the upstream contribution decision remains NO-GO.
3. [Experiment 002](../experiments/002-evidence-preservation/RESULTS.md) established the lost update and correction rollback. [002-B](../experiments/002b-guarded-evidence-enrichment/RESULTS.md) confirmed the narrow persisted fix. **OSS-024 and OSS-030 are paused. NO-GO for submitting 5a5057e.**
4. [OSS-028](https://github.com/dstekanov/x-ray/commit/e8a2ef0d01dddb6a11f9afa4aa00e11c30732297) [merged as X-Ray PR #207](https://github.com/triageagent-dev/x-ray/pull/207). Two documentation rows only. At discovery, an independent counterclaim linked via contradicts became stale after refutation in 3/3 Go store probes, versus 0/3 unlinked. Clarify relation semantics before adding a writer. The original discovery was Go-only. Experiment 004 adds Native MCP, without a model. [Typed links and maintenance](../knowledge/patterns/typed-links-and-maintenance/README.md)

The [dated log](../log.md) preserves the OSS-028 submission and OSS-018 issue history. No further upstream action, implementation or paid calls authorized.
