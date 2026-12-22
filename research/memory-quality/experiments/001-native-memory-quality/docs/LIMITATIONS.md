# Limitations

- Fictional synthetic fixture, 50 cells and 20 queries; no production behavior claim or broad benchmark generalization.
- Small sample and no inferential statistics. Repeated searches are not independent ingestion samples.
- Primary search is lexical-only; no embedding model, hybrid comparison, model-generated answer, or paid judge was used.
- Isolated X-Ray process was backed by the official development envtest cluster. Existing services on other ports were left untouched. No claim about production cluster behavior.
- Query metrics measure returned evidence IDs, not answer factuality, agent reasoning, or user utility. No EGO trace ingestion or agent replay was run.
- ThoughtLink auto-expansion is implemented in source but no supported server CLI flag was found at the pinned revision. Explicit context was measured separately. The graph fixture was written through native MemoryCell APIs because SDK upsert lacks Links.
- Q03 includes semantically overlapping standard-config records. Condition-sensitive scoring uses only Q03/Q04 after Q16 label review; temporal scoring uses Q05/Q07 after excluding Q13's requested historical context. Rates are still based on six query/repetition observations per K.
- The lifecycle fixture did not fully test same-kind false merging across applicability conditions. Equivalent write merging, evidence-ref replacement, consolidation, supersede, refutation cascade, and visibility were observed as described in `RESULTS.md`.
- Warm latency is local MCP round trip only; excludes cold start, seeding, embeddings, model and network cost. With n=60, p95 is descriptive; p99 is not reported.
- The accessible lecture transcript's title/date metadata was not independently confirmed. Triage Core private implementation was not inspected; only its public specification was used.
- This run's post-review condition/temporal/misleading subsets were recalculated after the separate reviewer had completed the broad raw-data check; the reviewer did not separately sign off those adjusted subset rates.
