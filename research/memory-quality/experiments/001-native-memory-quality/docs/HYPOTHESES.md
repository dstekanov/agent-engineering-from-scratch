# Frozen hypotheses

Frozen 2026-12-17 before the first measured MCP query. Corpus and labels are independently authored synthetic controls. Scope is limited by supported local arms.

| ID | Hypothesis | Measurable acceptance / caveat |
|---|---|---|
| H1 | Lexical search reliably retrieves exact identifiers and exact operational terms. | Q01, Q11, Q15; report Hit@K and MRR. |
| H2 | Hybrid embeddings improve relevant evidence retrieval for paraphrased queries over lexical-only search. | Q02; requires safe, independent local embedding runtime. Unsupported if unavailable. |
| H3 | Semantically similar facts with different applicability conditions can compete for top ranks. | Q03, Q04, Q16; measure correct-condition top rank and misleading exposure. |
| H4 | Queries about current and historical knowledge need temporal interpretation. | Q05, Q07, Q13, Q20; label asked time/scope explicitly. |
| H5 | ThoughtLink expansion improves indirect evidence retrieval when configured. | Q10; MCP server flag/config support must be verified before comparison. |
| H6 | Recall shaping and near-duplicate collapse can help duplicate-heavy retrieval but may hide distinct conditional facts. | Paired shaping on/off on the same frozen store; lifecycle write dedup is separate. |
| H7 | Write deduplication or lifecycle consolidation can alter cell identity, conditions, or evidence lineage. | Disposable stores; use exact fetch after each lifecycle operation and inspect actual persisted refs. |
| H8 | Higher retrieval relevance alone does not establish better agent reasoning. | No independent agent answer evaluation in the mandatory deterministic arm; no end-to-end utility claim. |

No success criteria will be revised after result inspection. Unsupported arms remain reported as unsupported. A failed query or transport error is not counted as a successful empty response.
