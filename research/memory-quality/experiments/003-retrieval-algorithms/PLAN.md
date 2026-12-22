# Experiment 003 — Retrieval Algorithms Comparison

**Status: COMPLETE for the frozen fixture.** All three arms met the [acceptance checks](RESULTS.md).

## Question and decision

How do lexical retrieval, exact semantic retrieval and approximate nearest-neighbor retrieval behave on the same small title corpus, independently of X-Ray? Decide which mechanisms merit further controlled evaluation, not which one should replace production retrieval.

This is a separate first-principles exercise from [Experiment 001](../001-native-memory-quality/RESULTS.md), which examined native X-Ray behavior. It does not reproduce X-Ray or supersede Experiment 002.

## Hypotheses

- H01: BM25 ranks the exact keyword match (Q01) first.
- H02: BM25 misses the relevant paraphrase (Q02) from its top three.
- H03: BM25 scores all titles equally when query tokens have no matches (Q03).
- H04: Exact semantic retrieval improves Recall@3 on Q02 and higher-labeled-recall Q03 compared with BM25.
- H05: HNSW returns the same top-three set as exact cosine on this small corpus with identical vectors and distance metric.

H01–H03 were stated in the interactive session before the respective searches; this written plan is retrospective for BM25. H04 and H05 were set before the semantic and ANN runs. A failed hypothesis is a valid result.

## Fixtures and controls

Ten independently authored, fictional LinkedIn UI test titles (not internal LinkedIn or employer tests); three manually assigned query relevance sets frozen before BM25 execution. Q01 = TC02; Q02 = TC06; Q03 = TC08 and TC09 (the location condition is absent from Q03, so TC09's relevance is ambiguous). Preserve labels for this run; any revision must be versioned and separately evaluated.

- BM25: rank-bm25 0.2.2, BM25Okapi, k1=1.5, b=0.75, epsilon=0.25, lowercase regex word tokens; no stemming, stop-word removal or synonyms.
- Exact cosine: local `nomic-ai/nomic-embed-text-v1.5` on CPU. It encodes the entire title with `search_document:` and the entire query with `search_query:`. The original run stores one normalized 768-dimensional vector per input and records the model revision, loaded code revision and dependency versions. [Artifact inventory](ARTIFACTS.md).
- HNSW used the stored query and document embeddings in fixture order with hnswlib 0.8.0, cosine distance, M=4, efConstruction=40, efSearch=10, seed 42 and one thread. The corpus size was ten.
- K=3; rank full score precision, breaking ties by ascending document ID where the algorithm exposes candidates. Report zero-score tie behavior and positive-score BM25 results separately. HNSW candidate availability and ties must be documented.
- Track SHA-256 of both fixture files; stop if changes are unexplained.

## Metrics and acceptance

For each query retain ranking, raw scores, Recall@3 (relevant hits / number labeled relevant), Precision@3 (hits / 3), reciprocal rank of first relevant result; macro-average across three queries. Also report HNSW top-three overlap / 3 against exact cosine and distinguish ANN recall from label-based recall. Scores across different algorithms are not directly comparable. For BM25 also report positive-score-only reciprocal rank (zero if no positive relevant hit); retain original metric.

Accept the exercise once all three arms complete or failure/stop is documented, input hashes match, full run configuration and evidence are retained, and deterministic metrics are independently checked. Stop on data integrity violations, missing evidence, incompatible vectors/configurations or a requirement for unauthorized paid calls. Latency may be recorded with clear boundaries; a larger public-safe corpus and repeated timings are required for a meaningful performance study.

## Execution and publication

Each arm ran in a local Jupyter notebook. The [inventory](ARTIFACTS.md) records the original outputs, publication review and reproducible verification. The [verification receipt](verification/2026-12-22.json) confirms the input hashes, all three rankings and metrics, and the separate HNSW replay. H01–H05 are supported on this fixture. The limited corpus and Q03 label ambiguity constrain the conclusion.
