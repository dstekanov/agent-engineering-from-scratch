# Memory quality — project index

Research question: How can an agent retrieve complete, condition-sensitive evidence and evolve native memory without discarding useful provenance or merging distinct knowledge?

- [Current priorities](current-priorities.md)
- [Experiment 001 — Native Memory Quality](../experiments/001-native-memory-quality/RESULTS.md) — original lexical baseline imported and independently verified, including the adjusted Q13/Q16 subsets. Matrix PARTIAL. Upstream contribution NO-GO. [Artifacts and verification](../experiments/001-native-memory-quality/ARTIFACTS.md) · [Reproduction](../experiments/001-native-memory-quality/REPRODUCE.md).
- [Experiment 002 — Evidence Preservation & Knowledge Evolution](../experiments/002-evidence-preservation/PLAN.md) — contribution-first plan updated (OSS-024); not yet executed.
- [Experiment 003 — Retrieval Algorithms Comparison](../experiments/003-retrieval-algorithms/RESULTS.md) — COMPLETE for the frozen fixture. BM25, exact cosine and HNSW verified. HNSW matched all nine exact neighbors. The commit-pinned X-Ray source review documents the move from HNSW to exact scans. [Artifacts and verification](../experiments/003-retrieval-algorithms/ARTIFACTS.md).
- [Decisions](../knowledge/decisions/001-contribution-decision.md)
- [Patterns](../knowledge/patterns/evidence-completeness.md)
- [Debugging and measurement traps](../knowledge/debugging/measurement-boundaries.md)
- [Raw evidence inventory](../raw/README.md), [session 2026-12-20](../sessions/2026-12-20.md), [session 2026-12-21](../sessions/2026-12-21.md), [session 2026-12-22](../sessions/2026-12-22.md), [append-only log](../log.md)

Stay grounded in [research protocol](../../PROTOCOL.md). Do not equate a small fixture with production acceptance.
