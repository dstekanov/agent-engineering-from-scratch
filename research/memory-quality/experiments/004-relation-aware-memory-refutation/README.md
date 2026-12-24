# 004 · Relation-Aware Memory Refutation

**Complete on the frozen suite · OSS-018 / OSS-025 · 24 December 2026 UTC**

A fictional scheduler ran every 30 minutes. Its verified schedule backed a correction that contradicted an old hourly claim. Refuting the old claim made **both claims stale**. The schedule itself stayed active. Native search dropped the correction, while fetch by ID could still recover its history.

This follows X-Ray v2.22.2's documented one-hop rule. The larger experiment found the opposite risk too. A true dependency several hops away can stay active after its only warrant disappears. The best fully automatic simulation improved both totals but introduced 15 new unsupported exposures. **Recommend a worked documentation example and characterization tests. No change to the default cascade.**

[Measured results](RESULTS.md) · [Executed notebook](notebooks/004.ipynb) · [Policy comparison](POLICY-COMPARISON.md) · [Counterexamples](COUNTEREXAMPLES.md) · [Decision](CONTRIBUTION-DECISION.md)

- [Protocol](PLAN.md), [questions](RESEARCH-QUESTIONS.md), [predictions](HYPOTHESES.md), [prior art](PRIOR-ART.md), [source and issue review](ARCHITECTURE.md)
- [Scenarios](SCENARIOS.md), [data](DATASET.md), [scoring](ACCEPTANCE-CRITERIA.md), [environment](ENVIRONMENT.md)
- [Interpretation](ANALYSIS.md), [limits](LIMITATIONS.md), [evidence inventory](ARTIFACTS.md), [reproduction](REPRODUCE.md), [independent check](verification/receipt.json)
