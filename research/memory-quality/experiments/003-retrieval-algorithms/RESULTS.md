# Experiment 003 — Retrieval Algorithms Comparison

**Status: PARTIAL — BM25 published and verified; exact cosine reported and arithmetic checked; original cosine artifacts and HNSW pending.**

## 2026-12-21 — BM25 baseline (run 003-bm25-001)

Run ID assigned retrospectively to the first reported local run. Source: operator-provided Jupyter cell outputs and interactive experiment instructions. Independent arithmetic check performed from the disclosed titles and queries; the original notebook and raw JSON have not yet been inspected. See [ARTIFACTS.md](ARTIFACTS.md).

### Configuration and observations

Reported environment: Python 3.12 environment, JupyterLab 4.0.11, rank-bm25 0.2.2, NumPy 1.26.4. Exact Python patch version and pandas version are pending. BM25Okapi k1=1.5, b=0.75, epsilon=0.25; regex word extraction after lowercase; no stemming or stop-word removal. Ten fictional test titles, 45 distinct tokens, mean length 7.1 tokens.

| ID | Observation / interpretation |
| --- | --- |
| OBS-001 | Corpus statistics: 10 titles, 45 distinct tokens, mean length 7.1. |
| OBS-002 | IDF expresses statistical rarity, not semantic importance: incorrect and the each appear in one document and score 1.8458. |
| OBS-003 | BM25Okapi replaces negative IDFs with epsilon times mean original IDF: verify (10 documents) is 0.3856; connection (4) is 0.3677; a (5) is 0.0000. This is implementation-specific, not a monotonic rarity rule for every token. |
| OBS-004 | Q01 retrieves TC02 first (4.3208); TC01 and TC03 tie at 1.3155; all others zero. |
| OBS-005 | Q02 matches request in TC05 (1.9842), which tests accepting rather than withdrawing an invitation. Relevant TC06 has score zero; all remaining scores zero. |
| OBS-006 | Q03 has no shared tokens; all ten scores are zero, so rank order is not evidence of relevance. |

### Reported rankings and evaluation

Scores below are rounded to four decimals as reported. All unlisted scores are zero. The deterministic evaluation sorts descending unrounded score, then ascending ID.

| Query | Relevant IDs | Top 3 | Nonzero scores | Recall@3 | Precision@3 | RR |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Q01: login incorrect password | TC02 | TC02, TC01, TC03 | TC02 4.3208; TC01/TC03 1.3155 | 1 | 0.333333 | 1 |
| Q02: Cancel a friend request that has not been approved yet | TC06 | TC05, TC01, TC02 | TC05 1.9842 | 0 | 0 | 1/6 |
| Q03: Find employment opportunities and bookmark interesting vacancies | TC08, TC09 | TC01, TC02, TC03 | None | 0 | 0 | 1/8 |

| Metric | BM25 | Exact cosine | HNSW |
| --- | ---: | --- | --- |
| Macro Recall@3 | 0.333333 | Pending | Pending |
| Macro Precision@3 | 0.111111 | Pending | Pending |
| MRR (full ranking) | 0.430556 | Pending | Pending |
| Positive-score-only MRR (BM25 diagnostic) | 0.333333 | N/A | N/A |
| Relevant hits in top 3 | 1/4 | Pending | Pending |

The reported full-ranking MRR of 0.4305555555555556 equals (1 + 1/6 + 1/8)/3. Q02 and Q03 receive nonzero reciprocal ranks solely due to arbitrary zero-score ordering. The additional BM25 diagnostic counts no positive-score relevant hit as RR=0; it does not replace the original metric. Macro recall and pooled hit fraction are different denominators.

### Independent check

A separate direct calculation using the ten disclosed titles, regex tokenization, Robertson IDF log((N-df+0.5)/(df+0.5)), the stated epsilon treatment and BM25 term weights matched the reported document statistics and all rounded nonzero scores (4.3207626693; 1.3154891089 twice; 1.9841588952). Recomputed all top-three lists, recall, precision and MRR. This is an independent arithmetic check of the disclosed inputs, not a replay of the operator's notebook or validation of the local raw file or hashes.

### Interpretation and decision

H01–H03 supported on these selected examples. BM25 baseline demonstrates exact matching, misleading overlap and absence of ranking signal; this does not establish that all lexical systems fail on paraphrases. No synonym expansion or alternative analyzer was tested. Only three intentionally selected queries, manually labeled without an independent relevance reviewer; Q03's TC09 label is ambiguous. No timing comparison, representative production sample, native X-Ray execution or generalizable effect size.

Continue with exact cosine, then HNSW using identical frozen embeddings. No production architecture decision or upstream proposal.

## 2026-12-22 — Published baseline verification and semantic arm preparation

GitHub commit `17800629d624dcbae00081cc7b70cd9f7fab9485` preserves the original dataset, queries, BM25 notebook and raw JSON. Verified the two fixture SHA-256 values against the raw report and recorded notebook/raw SHA-256 in [ARTIFACTS.md](ARTIFACTS.md). Notebook cells and recorded outputs inspected; Python metadata 3.12.4. No notebook replay, no new measurement, no change to BM25 metrics. The original 2026-12-21 evidence limitations remain historical, superseded only for artifact availability and readback.

Next: locally embed each full test title and each full query (10 document vectors, 3 query vectors), with Nomic retrieval-role prefixes. Exact cosine scores every query against all ten documents (30 comparisons). Preserve the vectors and rankings for HNSW. Specific model revision and actual runtime configuration must be recorded before execution. Test H04, especially whether Q02 ranks withdrawing a pending invitation above accepting it. No new OSS opportunity or production decision.

## 2026-12-22 — Exact cosine (003-cosine-001, operator-reported)

Preflight fixture SHA-256 matched the BM25 originals. Python 3.12.4, NumPy 1.26.4, Torch 2.4.1, Transformers 4.57.6, Sentence Transformers 4.1.0. First loading attempt failed on missing `einops`; operator installed it and successfully retried. The externally referenced `nomic-bert-2048` code revision and final einops version remain to be retrieved from the runtime. Jupyter widget warnings did not prevent the successful run. Model `nomic-ai/nomic-embed-text-v1.5`, revision `e9b6763023c676ca8431644204f50c2b100d9aab`, CPU, document/query retrieval prefixes, L2-normalized vectors (reported TC01 norm 1.0). Shapes: 10x768 and 3x768. All 30 dot products reported; exact underlying floats and vectors pending import.

| Query | Top 3 (score) | Recall@3 | Precision@3 | RR |
| --- | --- | ---: | ---: | ---: |
| Q01 | TC02 .7760; TC01 .6089; TC03 .5856 | 1 | 1/3 | 1 |
| Q02 | TC06 .6623; TC04 .5932; TC05 .5707 | 1 | 1/3 | 1 |
| Q03 | TC09 .5876; TC08 .5835; TC01 .4725 | 1 | 2/3 | 1 |

| Metric | BM25 | Exact cosine | HNSW |
| --- | ---: | ---: | --- |
| Macro Recall@3 | 0.333333 | 1.000000 | Pending |
| Macro Precision@3 | 0.111111 | 0.444444 | Pending |
| MRR | 0.430556 | 1.000000 | Pending |
| Relevant hits | 1/4 | 4/4 | Pending |

Independent arithmetic from operator-reported rankings: (1+1+1)/3 = 1 recall; (1+1+2)/9 = 4/9 precision; all first relevant ranks equal 1. H04 supported on this small fixture. Q02 correct withdrawal outranks acceptance by approximately .0916; nevertheless both sending and acceptance remain in top three. Semantic similarity is not equivalence of actions or business conditions. Q03 TC09 location qualifier remains ambiguous, and the ranking gap .0041 is small. No production generalization or speed claim. No upstream proposal.

Next: save original notebook, full-precision normalized embeddings and cosine ranking report, verify hashes, then HNSW using those same vectors without re-encoding. Independent numerical replay and HNSW remain pending.
