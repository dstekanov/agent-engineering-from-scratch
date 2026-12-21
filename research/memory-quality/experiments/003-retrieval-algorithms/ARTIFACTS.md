# Experiment 003 — Evidence inventory

## Reported local originals — pending import and review

Run 003-bm25-001, reported 2026-12-21. Paths are relative to this experiment; no local machine paths are published.

| Artifact | Reported SHA-256 | Status |
| --- | --- | --- |
| `dataset.json` | `9380a32ee7d0604284bb1566fa505c94e0fec04fecb6a3953dbab364fc9bf5b7` | Operator-reported; not independently checked |
| `queries.json` | `4c20fd830f1e2a9de3de703e5e89f56ea6e7100ef48bc37fb563f27c2d09b2f6` | Operator-reported; not independently checked |
| `notebooks/01-lexical-search.ipynb` | Not yet provided | Pending local save, review and import |
| `raw/bm25-results.json` | Not yet provided | Reported saved; pending review and import |

Do not reconstruct these files and present them as originals. Preserve raw JSON and fixture bytes; record actual hashes on import. No semantic/HNSW artifacts exist in the disclosed evidence.

## Reproduction notes

Reported local approach: launch `jupyter lab` from the experiment directory, open `notebooks/01-lexical-search.ipynb` with the Python kernel, run `%pip install rank-bm25` (resolved 0.2.2), generate fixtures before search, tokenize with `re.findall(r"\\b\\w+\\b", text.lower())`, construct BM25Okapi, evaluate all three queries with descending raw scores and ascending IDs as tie-breaker, save the JSON report and input hashes. Exact notebook cells and dependencies to be inspected on import.

Original fixture/report creation used exclusive file creation (`open("x")`), so rerunning those cells with existing files is expected to fail rather than overwrite evidence. A replay should load existing verified fixtures and write to a fresh run directory or new file, not overwrite the original. Capture exact package versions, notebook and raw file hashes, and any reproduction errors. Run timing was not recorded in the reported baseline.

From the experiment directory, verify originals before staging:

```bash
shasum -a 256 dataset.json queries.json notebooks/01-lexical-search.ipynb raw/bm25-results.json
```

Compare fixture hashes with the reported values above. Review notebook cell outputs and raw report for public safety. Do not commit unreviewed environment paths, credentials or employer data. See [RESULTS.md](RESULTS.md) for the arithmetic check and its boundaries.
