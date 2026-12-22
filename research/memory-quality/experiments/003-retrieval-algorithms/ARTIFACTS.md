# Experiment 003 — artifact inventory and verification

The operator supplied the original notebooks and raw outputs for all three arms. The checks below were performed on 2026-12-22. The BM25 originals were first published in [commit `17800629`](https://github.com/dstekanov/agent-engineering-from-scratch/commit/17800629d624dcbae00081cc7b70cd9f7fab9485). The BM25 notebook was renamed locally to match arm numbering and retains the same SHA-256.

| Public artifact | SHA-256 |
| --- | --- |
| [Frozen dataset](dataset.json) | `9380a32ee7d0604284bb1566fa505c94e0fec04fecb6a3953dbab364fc9bf5b7` |
| [Frozen queries and labels](queries.json) | `4c20fd830f1e2a9de3de703e5e89f56ea6e7100ef48bc37fb563f27c2d09b2f6` |
| [BM25 notebook](notebooks/01-retrieval-algorithms.ipynb) | `817b5599d6560f98ae64ba20a4e6e0721e50483310b93b7cbb1566b2fa0f8902` |
| [BM25 raw rankings](raw/bm25-results.json) | `469d030c8dde54318bc9d7196fba82c3c26f234fcba02af681df6401f14188d0` |
| [Exact cosine notebook](notebooks/02-semantic-search.ipynb) | `2d7d6672229ec165dcf938395c5ff1d31e3393885743f4496aa714cc160ff807` |
| [Original embeddings](raw/cosine-embeddings.npz) | `56ecd51d9e5d12eb4e96186d0bcfec80452641f2840199efe8bb811fac97b1dc` |
| [Exact cosine raw rankings](raw/cosine-results.json) | `23ba8ef99020fd57beb4191ea588be196ec717df5ea19113d8a56f5c34358215` |
| [HNSW notebook with install path redacted](notebooks/03-hnsw.ipynb) | `19e5bf89d31649facd28780bd2116f8a975c73a825206985376edac4eab5245c` |
| [HNSW raw rankings](raw/hnsw-results.json) | `51d0e53911a086dd60dd2ce4a4ab670c09a3e7ce181b77cf7e8ddfa8695043dd` |
| [Independent verifier](verification/verify.py) | `ca3e6fabf98397e93421b3fed0998fae5b72026a7f875d7e3faa0ca737925774` |
| [Verification receipt and separate HNSW replay](verification/2026-12-22.json) | `a98502711e93c61dc0b7fea0ee21db659cef3e2bcd6aa3b8ef43023b96a75c2f` |

The input hashes match both original ranking reports. The NPZ hash matches the original semantic notebook output and HNSW input record. The NPZ contains four arrays only: document IDs, query IDs, and the two `float32` matrices. It contains no pickled objects. The fixture and notebook output were reviewed for confidential material and personal identifiers, and a credential scan passed. The HNSW notebook's original SHA-256 is `7a849f82d4f9d2fc702cb4fe14357c50f7e0b67a1fd3835b89b6a8d9c3838ad0`. A private copy retains those bytes. The public version replaces only one personal package-cache path in the install output. Cell code, query results and every raw artifact retain their original contents.

## Model and environment provenance

The exact cosine notebook and original JSON record model `nomic-ai/nomic-embed-text-v1.5` at revision `e9b6763023c676ca8431644204f50c2b100d9aab`. Its pinned configuration refers to the external `nomic-ai/nomic-bert-2048` repository. The original model and config module names identify code revision `7710840340a098cfb869c4f65e87cf2b1b70caca`. Both revisions resolved publicly, and the cached model configuration and both external Python files matched the corresponding public pinned bytes. [Model snapshot](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5/tree/e9b6763023c676ca8431644204f50c2b100d9aab) · [External code revision](https://huggingface.co/api/models/nomic-ai/nomic-bert-2048/revision/7710840340a098cfb869c4f65e87cf2b1b70caca)

- **BM25** used rank-bm25 0.2.2, NumPy 1.26.4 and notebook Python 3.12.4. The operator reported JupyterLab 4.0.11. The local environment has pandas 2.2.2. The BM25 notebook did not record a pandas version.
- **Exact cosine** used CPU, PyTorch 2.4.1, Transformers 4.57.6, Sentence Transformers 4.1.0, NumPy 1.26.4 and einops 0.8.2 in Python 3.12.4. The package versions match the original report and the inspected local environment. The notebook passed the model revision at load time. The external code revision was recovered from the loaded module names after execution.
- **HNSW** used hnswlib 0.8.0 and NumPy 1.26.4. The original notebook and raw output agree on cosine distance, M=4, efConstruction=40, efSearch=10, seed 42, one thread for insertion and search, capacity 10, and k=3. Index labels 0–9 follow the original NPZ document order. Only three candidates were returned for each query and no top-three ties were observed.

The recorded versions cover the direct retrieval dependencies. A full transitive package lock and a model-weight checksum were not captured for the operator's run.

## Reproduce the verification

From this experiment directory, run the verifier with Python 3.12, NumPy 1.26.4 and hnswlib 0.8.0. It reads the frozen inputs, computes BM25 and exact cosine independently, and rebuilds the ten-vector HNSW index in memory. It does not load the embedding model. Redirect stdout to scratch space to save the separate check.

```sh
oss003_check=$(mktemp)
python verification/verify.py > "$oss003_check"
```

The recorded verification used Python 3.12.4 on macOS arm64. All 30 original cosine scores match a repeat of the original float32 dot product in that environment. The independent float64 cosine calculation uses explicit normalization and permits 5 × 10⁻⁷ absolute error for float32 comparisons. The receipt includes the observed maxima and all nine replayed HNSW distances. Keep notebook replays in scratch space because the original save cells create result files exclusively.
