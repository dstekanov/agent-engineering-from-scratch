# Experiment 003 — Retrieval Algorithms Comparison

**Status: COMPLETE for the frozen fixture.** All three arms ran locally. Frozen input and embedding hashes match, original outputs are preserved, and rankings and metrics were checked independently. [Artifacts and reproduction](ARTIFACTS.md) · [Verification receipt](verification/2026-12-22.json)

| Metric | BM25 | Exact cosine | HNSW |
| --- | ---: | ---: | ---: |
| Macro Recall@3 | 0.333333 | 1.000000 | 1.000000 |
| Macro Precision@3 | 0.111111 | 0.444444 | 0.444444 |
| MRR@3 | 0.333333 | 1.000000 | 1.000000 |
| ANN Recall@3 against exact cosine | N/A | Reference | 1.000000 |
| Relevant hits in top three | 1/4 | 4/4 | 4/4 |

BM25 full-ranking MRR is **0.430556**. The separate positive-score-only BM25 MRR is **0.333333**. All label-based averages weight the three queries equally. HNSW ANN recall measures overlap with the exact neighbor sets.

The comparison uses ten fictional titles and three selected queries. Labels were manually frozen, and TC09 remains ambiguous for Q03 because the query lacks a location condition. The experiment supports qualitative conclusions on this fixture. It yields no production performance or architecture conclusion.

## 2026-12-21 — BM25 baseline (run 003-bm25-001)

Run ID assigned retrospectively to the first reported local run. Source: operator-provided Jupyter cell outputs and interactive experiment instructions. The baseline was initially checked from disclosed titles and queries. Its published notebook and raw JSON were later verified, then rechecked during finalization. See [ARTIFACTS.md](ARTIFACTS.md).

### Configuration and observations

The notebook records Python 3.12.4, rank-bm25 0.2.2 and NumPy 1.26.4. The operator reported JupyterLab 4.0.11. The BM25 session did not record a pandas version. BM25Okapi k1=1.5, b=0.75, epsilon=0.25; regex word extraction after lowercase; no stemming or stop-word removal. Ten fictional test titles, 45 distinct tokens, mean length 7.1 tokens.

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

The reported full-ranking MRR of 0.4305555555555556 equals (1 + 1/6 + 1/8)/3. Q02 and Q03 receive nonzero reciprocal ranks solely due to arbitrary zero-score ordering. The additional BM25 diagnostic counts no positive-score relevant hit as RR=0; it does not replace the original metric. Macro recall and pooled hit fraction are different denominators.

### Independent check

A separate direct calculation using the ten disclosed titles, regex tokenization, Robertson IDF log((N-df+0.5)/(df+0.5)), the stated epsilon treatment and BM25 term weights matched the reported document statistics and all rounded nonzero scores (4.3207626693; 1.3154891089 twice; 1.9841588952). The final verifier matched all 30 scores in the original JSON within 2.23 × 10⁻¹⁶ and reproduced the full rankings, recall, precision and both MRR cutoffs.

### Interpretation and decision

H01–H03 supported on these selected examples. BM25 baseline demonstrates exact matching, misleading overlap and absence of ranking signal; this does not establish that all lexical systems fail on paraphrases. No synonym expansion or alternative analyzer was tested. Only three intentionally selected queries, manually labeled without an independent relevance reviewer; Q03's TC09 label is ambiguous. No timing comparison, representative production sample, native X-Ray execution or generalizable effect size.

## 2026-12-22 — Published baseline verification and semantic arm preparation

GitHub commit `17800629d624dcbae00081cc7b70cd9f7fab9485` preserves the original dataset, queries, BM25 notebook and raw JSON. Verified the two fixture SHA-256 values against the raw report and recorded notebook/raw SHA-256 in [ARTIFACTS.md](ARTIFACTS.md). Notebook cells and recorded outputs inspected; Python metadata 3.12.4. No notebook replay, no new measurement, no change to BM25 metrics. The original 2026-12-21 evidence limitations remain historical, superseded only for artifact availability and readback.

## 2026-12-22 — Exact cosine (003-cosine-001)

Preflight fixture SHA-256 matched the BM25 originals. Python 3.12.4, NumPy 1.26.4, Torch 2.4.1, Transformers 4.57.6, Sentence Transformers 4.1.0. First loading attempt failed on missing `einops`; operator installed it and successfully retried. The final environment used einops 0.8.2. Both module names record the external code revision `7710840340a098cfb869c4f65e87cf2b1b70caca`, verified against the pinned source. Jupyter widget warnings did not prevent the successful run. Model `nomic-ai/nomic-embed-text-v1.5`, revision `e9b6763023c676ca8431644204f50c2b100d9aab`, CPU, document/query retrieval prefixes, L2-normalized vectors (reported TC01 norm 1.0). Shapes: 10x768 and 3x768. The original NPZ stores the 13 normalized float32 vectors, and the raw JSON stores all 30 scores.

| Query | Top 3 (score) | Recall@3 | Precision@3 | RR |
| --- | --- | ---: | ---: | ---: |
| Q01 | TC02 .7760; TC01 .6089; TC03 .5856 | 1 | 1/3 | 1 |
| Q02 | TC06 .6623; TC04 .5932; TC05 .5707 | 1 | 1/3 | 1 |
| Q03 | TC09 .5876; TC08 .5835; TC01 .4725 | 1 | 2/3 | 1 |

Independent float64 cosine for all 30 pairs matched the original ranking order, with a maximum score difference of 3.05 × 10⁻⁷. The float32 dot product in the verified environment matched every saved score exactly. All first relevant ranks equal 1. H04 supported on this small fixture. Q02 correct withdrawal outranks acceptance by approximately .0916; nevertheless both sending and acceptance remain in top three. Semantic similarity is not equivalence of actions or business conditions. Q03 TC09 location qualifier remains ambiguous, and the ranking gap .0041 is small. No production generalization or speed claim. No upstream proposal.

## 2026-12-22 — HNSW (003-hnsw-001)

hnswlib 0.8.0; 768 dimensions; 10 indexed documents and 3 query vectors reloaded from the verified cosine NPZ (SHA-256 `56ecd51d9e5d12eb4e96186d0bcfec80452641f2840199efe8bb811fac97b1dc`); cosine distance, M=4, ef_construction=40, efSearch=10, seed=42, single insertion/query thread, fixture insertion order. The notebook uses the stored vectors directly. Exact-cosine and HNSW top-three orders match for all queries; reported scores agree at four decimals.

| Query | HNSW Top 3 (distance) | ANN Recall@3 |
| --- | --- | ---: |
| Q01 | TC02 .2240; TC01 .3911; TC03 .4144 | 1 |
| Q02 | TC06 .3377; TC04 .4068; TC05 .4293 | 1 |
| Q03 | TC09 .4124; TC08 .4165; TC01 .5275 | 1 |

All nine archived HNSW similarities equal `1 - distance` and agree with independently computed cosine within 4.71 × 10⁻⁷. A separate replay reproduced the top-three IDs and all nine distances exactly on the checked environment. All nine IDs also match the exact-cosine order. Relevant hits are TC02 for Q01, TC06 for Q02, and TC09 and TC08 for Q03, yielding Recall@3 of 1, Precision@3 of 4/9 and MRR@3 of 1. Each query matches 3/3 exact neighbors.

H05 is supported for this fixture and configuration. efSearch=10 equals the corpus size. HNSW returned only three candidates per query. There was no timing comparison and no production decision.

## Upstream source inspection — 2026-12-22

At historical X-Ray commit `c7c2c7a54398e982fd47e1cdddf27e58759f574f`, [newGraph and search](https://github.com/triageagent-dev/x-ray/blob/c7c2c7a54398e982fd47e1cdddf27e58759f574f/pkg/memstore/index/memorycellstore.go#L103-L109) hardcoded M=16, M0=32, efConstruction=200 and [efSearch=50](https://github.com/triageagent-dev/x-ray/blob/c7c2c7a54398e982fd47e1cdddf27e58759f574f/pkg/memstore/index/memorycellstore.go#L194-L229), cosine, per-subject graph, fogfish/hnsw v0.0.5. Kind-filtered search uses an exact scan. This is not the same implementation as hnswlib. The earlier QA research pin is not proof of the currently running binary.

At inspected upstream commit `e4ebc41c3038546d8960fd8a810e82f60b12aaae`, [CHANGELOG](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/CHANGELOG.md) v2.17.0 removes the MemoryCell graph after repeated delete/edit rebuild costs (author reports 7.4 s at 12,500 x 256); v2.18.0 removes the code-graph vector graph and HNSW dependency; v2.19.0 stores normalized vectors in partition blocks. [ADR-023](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/docs/adr/023-hnsw-lock-free-rebuild.md) is superseded. [subjectIndex](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/pkg/memstore/index/memorycellstore.go#L61-L74) uses blocks, and [scanBlocks](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/pkg/memstore/index/block.go#L157-L190) normalizes the query and computes dot products of candidates within allowed blocks. Reported upstream timings are not our measurements. Hybrid recall shaping and score transformation still matter; exact vector scan is not identical to end-to-end native ranking. Source-only finding, no upgrade or live test. Next research: matched old/new native benchmark with controlled insert/edit/delete and recall, after local runtime revision is established. No new confirmed upstream issue; avoid re-proposing removed HNSW changes.
