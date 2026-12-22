# Experiment 003 — Evidence inventory

## Published BM25 originals — readback verified 2026-12-22

Run 003-bm25-001, reported 2026-12-21. Paths are relative to this experiment. Original artifacts were published in commit `17800629d624dcbae00081cc7b70cd9f7fab9485`. Codex reported byte equality with its local backup. Independent GitHub readback SHA-256 values are below; the notebook was inspected, not replayed.

| Artifact | Verified SHA-256 | Status |
| --- | --- | --- |
| `dataset.json` | `9380a32ee7d0604284bb1566fa505c94e0fec04fecb6a3953dbab364fc9bf5b7` | Matches operator-reported fixture hash |
| `queries.json` | `4c20fd830f1e2a9de3de703e5e89f56ea6e7100ef48bc37fb563f27c2d09b2f6` | Matches operator-reported fixture hash |
| `notebooks/retrieval-algorithms.ipynb` | `817b5599d6560f98ae64ba20a4e6e0721e50483310b93b7cbb1566b2fa0f8902` | Published; cells and recorded outputs inspected |
| `raw/bm25-results.json` | `469d030c8dde54318bc9d7196fba82c3c26f234fcba02af681df6401f14188d0` | Published; input hashes and rankings inspected |

Do not reconstruct these files and present them as originals. Preserve raw JSON and fixture bytes; record actual hashes on import. Semantic/HNSW results remain pending.

## Reproduction notes

Reported local approach: launch `jupyter lab` from the experiment directory, open `notebooks/retrieval-algorithms.ipynb` with the Python kernel, run `%pip install rank-bm25` (resolved 0.2.2), generate fixtures before search, tokenize with `re.findall(r"\\b\\w+\\b", text.lower())`, construct BM25Okapi, evaluate all three queries with descending raw scores and ascending IDs as tie-breaker, save the JSON report and input hashes. Notebook metadata records Python 3.12.4; pandas version and exact environment lock remain unavailable. The original notebook includes generic installation output; no additional original artifacts were altered.

Original fixture/report creation used exclusive file creation (`open("x")`), so rerunning those cells with existing files is expected to fail rather than overwrite evidence. A replay should load existing verified fixtures and write to a fresh run directory or new file, not overwrite the original. Capture exact package versions, notebook and raw file hashes, and any reproduction errors. Run timing was not recorded in the reported baseline.

From the experiment directory, verify originals before staging:

```bash
shasum -a 256 dataset.json queries.json notebooks/retrieval-algorithms.ipynb raw/bm25-results.json
```

Compare fixture hashes with the reported values above. Review notebook cell outputs and raw report for public safety. Do not commit unreviewed environment paths, credentials or employer data. See [RESULTS.md](RESULTS.md) for the arithmetic check and its boundaries.

## Exact cosine (003-cosine-001, reported; original artifacts pending)

Create `notebooks/02-semantic-search.ipynb`, load the frozen fixture bytes read-only, record the model ID, immutable revision, runtime versions and prefixes, and store the 13 normalized vectors with their IDs and full-precision rankings in new raw artifacts. HNSW must consume these exact stored vectors. Operator reported successful embedding and ranking output on 2026-12-22. Pending original import: `notebooks/02-semantic-search.ipynb`, `raw/cosine-embeddings.npz`, `raw/cosine-results.json`. Record model and external code revisions (as actually observed), package versions, full scores, fixture hashes and artifact SHA-256; do not regenerate and call them original.

## HNSW (003-hnsw-001, reported; original artifacts pending)

Operator reported hnswlib 0.8.0; input `raw/cosine-embeddings.npz` SHA-256 `56ecd51d9e5d12eb4e96186d0bcfec80452641f2840199efe8bb811fac97b1dc`. Pending original import: `notebooks/03-hnsw.ipynb` and `raw/hnsw-results.json` (full precision distances, IDs, config and ANN overlaps), along with all cosine originals. Verify fixture/vector hashes and independently recalculate metrics and score agreement. No replay or production validation yet.
