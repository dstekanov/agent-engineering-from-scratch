# Experiment design

The frozen hypotheses and 50-cell/20-query fixture are described in `HYPOTHESES.md` and `DATASET_SPEC.md`. Arms A/C are lexical-only and differ only in recall-shaping configuration; both disable write dedup during primary fixture loading to preserve one-to-one fixture identities. Search uses K={1,3,5,10}, three randomized query-order repetitions, default server cap 10, with 210 ms pacing. G/H separately compare write-dedup on/off using fresh lifecycle stores. Hybrid retrieval and server-side ThoughtLink expansion were unsupported. Graph context was measured separately using the native Context tool.

Each retrieval arm completed. See `results/experiment_manifest.json` for exact commits, run IDs, environment, flags, endpoint and hashes. Results and interpretation are in `RESULTS.md`. The first default-dedup attempts were incomplete due dedup merge and rate limit; they motivated controlled arms and are summarized in `results/failed_runs.jsonl`.

The hypotheses were frozen before measured queries. After raw review identified label overlap (Q13 and Q16), the final predeclared-sensitive subsets were narrowed for scoring and this change is recorded transparently in `results/verification.json`. Raw labels and responses remain unchanged.
