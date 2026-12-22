# Experiment 003 — Retrieval Algorithms Comparison

**Status:** IN PROGRESS — lexical baseline published and readback verified; exact cosine and ANN reported; original semantic/ANN artifacts and independent numerical verification pending.

## Question and decision

How do lexical retrieval, exact semantic retrieval and approximate nearest-neighbor retrieval behave on the same small title corpus, independently of X-Ray? Decide which mechanisms merit further controlled evaluation, not which one should replace production retrieval.

This is a separate first-principles exercise from [Experiment 001](../001-native-memory-quality/RESULTS.md), which examined native X-Ray behavior. It does not reproduce X-Ray or supersede Experiment 002.

## Hypotheses

- H01: BM25 ranks the exact keyword match (Q01) first.
- H02: BM25 misses the relevant paraphrase (Q02) from its top three.
- H03: BM25 scores all titles equally when query tokens have no matches (Q03).
- H04: Exact semantic retrieval improves Recall@3 on Q02 and higher-labeled-recall Q03 compared with BM25.
- H05: HNSW returns the same top-three set as exact cosine on this small corpus with identical vectors and distance metric.

H01–H03 were stated in the interactive session before the respective searches; this written plan is retrospective for BM25. H04–H05 remain prospective. A failed hypothesis is a valid result.

## Fixtures and controls

Ten independently authored, fictional LinkedIn UI test titles (not internal LinkedIn or employer tests); three manually assigned query relevance sets frozen before BM25 execution. Q01 = TC02; Q02 = TC06; Q03 = TC08 and TC09 (the location condition is absent from Q03, so TC09's relevance is ambiguous). Preserve labels for this run; any revision must be versioned and separately evaluated.

- BM25: rank-bm25 0.2.2, BM25Okapi, k1=1.5, b=0.75, epsilon=0.25, lowercase regex word tokens; no stemming, stop-word removal or synonyms.
- Exact cosine: local `nomic-ai/nomic-embed-text-v1.5` candidate ([model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)); embed the entire title with `search_document:` and entire query with `search_query:`; retain one normalized vector per input, no token-level ranking; freeze actual model ID, immutable revision, preprocessing/prefixes, dimensions, normalization, environment and dependencies before execution.
- HNSW: reuse precisely the stored query/document embeddings, cosine distance, record library version, construction/query parameters, seed, insertion order and threads. Do not claim a speed advantage on ten titles.
- K=3; rank full score precision, breaking ties by ascending document ID where the algorithm exposes candidates. Report zero-score tie behavior and positive-score BM25 results separately. HNSW candidate availability and ties must be documented.
- Track SHA-256 of both fixture files; stop if changes are unexplained.

## Metrics and acceptance

For each query retain ranking, raw scores, Recall@3 (relevant hits / number labeled relevant), Precision@3 (hits / 3), reciprocal rank of first relevant result; macro-average across three queries. Also report HNSW top-three overlap / 3 against exact cosine and distinguish ANN recall from label-based recall. Scores across different algorithms are not directly comparable. For BM25 also report positive-score-only reciprocal rank (zero if no positive relevant hit); retain original metric.

Accept the exercise once all three arms complete or failure/stop is documented, input hashes match, full run configuration and evidence are retained, and deterministic metrics are independently checked. Stop on data integrity violations, missing evidence, incompatible vectors/configurations or a requirement for unauthorized paid calls. Latency may be recorded with clear boundaries; a larger public-safe corpus and repeated timings are required for a meaningful performance study.

## Execution and publication

Use local Jupyter notebooks, one per arm (`notebooks/02-semantic-search.ipynb` for exact cosine), and preserve immutable run outputs. Review notebooks and outputs for private paths or data before publication. No paid calls, upstream contribution or production architecture decision. See [artifact inventory](ARTIFACTS.md) and [results](RESULTS.md).
