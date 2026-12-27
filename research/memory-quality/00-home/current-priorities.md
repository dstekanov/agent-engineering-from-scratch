# Current priorities

As of 2026-12-27 UTC.

**OSS-018C** · Owner review of the [five alignment questions](../knowledge/patterns/typed-links-and-maintenance/oss-018c-design-review.md#questions-to-resolve-before-any-prototype) is next. [#208](https://github.com/triageagent-dev/x-ray/issues/208#issuecomment-8075001322) already covers this scope. Keep the current cascade. A separate create-only Native writer is conditional on agreement and owner authorization. Defer impact preview. OSS-025 cognitive benefits remain unmeasured.

## EGO evaluation roadmap

[Experiment 005](../experiments/005-ego-online-evaluation/README.md) is complete on EGO v0.11.0. [Conditional opportunity](../experiments/005-ego-online-evaluation/DECISION.md) for clarification of historical scores and golden promotion. Keep the existing session growth policy. Next research step is an independently labelled promotion study covering mixed metrics, missing evidence and clipped inputs. Review [restart accounting](../experiments/005-ego-online-evaluation/RESULTS.md#exploratory-results) separately. Maintain deterministic checks for autonomous writes. The existing OSS-018C decision and paused work remain unchanged. No upstream work authorized.

## December 25 checkpoint

[Experiment 004](../experiments/004-relation-aware-memory-refutation/RESULTS.md) completes the OSS-018 and OSS-025 refutation study on the frozen suite. OSS-018 / OSS-025 [fork review](../knowledge/patterns/typed-links-and-maintenance/fork-review.md). Go probe repeated three times. Prioritize explicit typed linking, defer refutation preview. No model inference or upstream submission. [OSS-028 PR #207](https://github.com/triageagent-dev/x-ray/pull/207) merged.

## Other priorities

[Experiment 003](../experiments/003-retrieval-algorithms/PLAN.md) is complete for the frozen fixture. The three arms and the separate HNSW replay are verified. A matched old/new X-Ray benchmark remains a source-review follow-up, contingent on identifying the local runtime revision.

1. Experiment 001 originals have been imported. The fixture hashes, raw response counts, aggregates and adjusted Q13/Q16 subsets were independently checked. The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the limits of evidence and the build and reproduction checks.
2. The original planned matrix remains PARTIAL and the upstream contribution decision remains NO-GO.
3. [Experiment 002](../experiments/002-evidence-preservation/RESULTS.md) established the lost update and correction rollback. [002-B](../experiments/002b-guarded-evidence-enrichment/RESULTS.md) confirmed the narrow persisted fix. **OSS-024 and OSS-030 are paused. NO-GO for submitting 5a5057e.**
4. [OSS-028](https://github.com/dstekanov/x-ray/commit/e8a2ef0d01dddb6a11f9afa4aa00e11c30732297) [merged as X-Ray PR #207](https://github.com/triageagent-dev/x-ray/pull/207). Two documentation rows only. At discovery, an independent counterclaim linked via contradicts became stale after refutation in 3/3 Go store probes, versus 0/3 unlinked. Clarify relation semantics before adding a writer. The original discovery was Go-only. Experiment 004 adds Native MCP, without a model. [Typed links and maintenance](../knowledge/patterns/typed-links-and-maintenance/README.md)

The [dated log](../log.md) preserves the OSS-028 submission and OSS-018 issue history. No further upstream action, implementation or paid calls authorized.
