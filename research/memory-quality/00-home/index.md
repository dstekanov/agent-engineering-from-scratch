# Memory quality — project index

Research question: How can an agent retrieve complete, condition-sensitive evidence and evolve native memory without discarding useful provenance or merging distinct knowledge?

- [Current priorities](current-priorities.md)
- [Typed links and maintenance](../knowledge/patterns/typed-links-and-maintenance/README.md) · OSS-018 and OSS-025 discovery
- [Experiment 001 — Native Memory Quality](../experiments/001-native-memory-quality/RESULTS.md) — original lexical baseline imported and independently verified, including the adjusted Q13/Q16 subsets. Matrix PARTIAL. Upstream contribution NO-GO. [Artifacts and verification](../experiments/001-native-memory-quality/ARTIFACTS.md) · [Reproduction](../experiments/001-native-memory-quality/REPRODUCE.md).
- [Experiment 002 — Evidence Preservation & Knowledge Evolution](../experiments/002-evidence-preservation/RESULTS.md) — COMPLETE. Native stale writes lost acknowledged evidence and overwrote a correction. Kubernetes rejected stale resource versions in the administrative control. OSS-024 is ready for design review. [Artifacts and verification](../experiments/002-evidence-preservation/ARTIFACTS.md) · [Reproduction](../experiments/002-evidence-preservation/REPRODUCE.md).
- [Experiment 002-B — guarded evidence enrichment](../experiments/002b-guarded-evidence-enrichment/RESULTS.md) — COMPLETE. Guarded storage preserved evidence and corrections. NO-GO for the current PR candidate due to mixed writers and ordinary read discrepancies. [Decision](../experiments/002b-guarded-evidence-enrichment/CONTRIBUTION-DECISION.md) · [Notebook](../experiments/002b-guarded-evidence-enrichment/notebooks/002b.ipynb).
- [Experiment 003 — Retrieval Algorithms Comparison](../experiments/003-retrieval-algorithms/RESULTS.md) — COMPLETE for the frozen fixture. BM25, exact cosine and HNSW verified. HNSW matched all nine exact neighbors. The commit-pinned X-Ray source review documents the move from HNSW to exact scans. [Artifacts and verification](../experiments/003-retrieval-algorithms/ARTIFACTS.md).
- [Decision 001 — no new PR](../knowledge/decisions/001-contribution-decision.md) · [Decision proposal 002 — conditional Native update](../knowledge/decisions/002-native-conditional-memory-update.md)
- [Patterns](../knowledge/patterns/evidence-completeness.md)
- [Debugging and measurement traps](../knowledge/debugging/measurement-boundaries.md)
- [Raw evidence inventory](../raw/README.md), [session 2026-12-20](../sessions/2026-12-20.md), [session 2026-12-21](../sessions/2026-12-21.md), [session 2026-12-22](../sessions/2026-12-22.md), [session 2026-12-23](../sessions/2026-12-23.md), [append-only log](../log.md)

Stay grounded in [research protocol](../../PROTOCOL.md). Do not equate a small fixture with production acceptance.
