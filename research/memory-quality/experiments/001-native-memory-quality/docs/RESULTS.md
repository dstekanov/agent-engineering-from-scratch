# OSS Experiment 001 — Final Results

**Decision: NO-GO for a new upstream code contribution from this experiment.** The shaping-on/off difference is measurable on this small synthetic fixture, but it is not broad or independent evidence of a defect, and X-Ray already tracks the closely related coupled shaping switch in [issue #131](https://github.com/triageagent-dev/x-ray/issues/131). The experiment is complete as a reproducible research baseline.

## Summary

The 50-cell, 20-query synthetic operational-memory corpus ran through the pinned, unmodified X-Ray MCP server. Each retrieval arm completed 240 searches (20 queries × 3 repetitions × K={1,3,5,10}), with zero tool errors. Lexical shaping off improved all-required evidence recall at K=3/5/10 from 0.789 to 0.947, while top-1 hit stayed 1.0 in both arms. The absolute difference is 15.8 percentage points on 19 non-negative query observations per K; the fixture is too small and curated to generalize to real workloads.

## Retrieval results

| Arm | K | Hit@K | Recall@K | All required evidence | nDCG@K | Condition mismatch within K | Temporal mismatch | Misleading exposure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A shaping on | 1 | 1.000 | 0.504 | 0.632 | 0.965 | 0.000 | 0.000 | 0.000 |
| C shaping off | 1 | 1.000 | 0.504 | 0.632 | 0.965 | 0.000 | 0.000 | 0.000 |
| A shaping on | 3 | 1.000 | 0.746 | 0.789 | 0.822 | 0.500 | 0.000 | 0.200 |
| C shaping off | 3 | 1.000 | 0.868 | 0.947 | 0.908 | 0.500 | 0.000 | 0.150 |
| A shaping on | 5 | 1.000 | 0.789 | 0.789 | 0.836 | 1.000 | 0.500 | 0.300 |
| C shaping off | 5 | 1.000 | 0.939 | 0.947 | 0.932 | 1.000 | 0.500 | 0.300 |
| A shaping on | 10 | 1.000 | 0.789 | 0.789 | 0.836 | 1.000 | 0.500 | 0.300 |
| C shaping off | 10 | 1.000 | 0.939 | 0.947 | 0.932 | 1.000 | 1.000 | 0.350 |

All metrics are deterministic descriptive rates from the frozen labels. Condition metrics use Q03/Q04 only (6 observations per K); temporal metrics use Q05/Q07 (6 per K); misleading exposure excludes IDs also labeled relevant/supporting. The observed condition mismatch is generally lower-ranked evidence: rank-1 mismatch was zero in both arms at every K. Q13 asks for both current and historical regional knowledge, so its refuted historical cell is relevant context and excluded from temporal-mismatch penalties. The negative query Q12 returned results; this is reported through labels/rates rather than treating every nonempty result as an error.

## Latency

Warm local MCP round-trip medians ranged from 3.63 to 4.08 ms across arms and K. Each arm/K has 60 observations; the 60-sample p95 is reported in `results/latency.csv` as descriptive only. No p99 is reported. These figures exclude server cold start, writes, embeddings, network, and model calls. There were no paid-model calls.

## Lifecycle and lineage

The separate lifecycle runs used clean disposable stores. With write dedup enabled, a semantically equivalent timeout fact merged into the first cell identity; the persisted cell retained the incoming write's evidence ref E2, while source cells E1 and E2 remained. With dedup disabled, both facts existed until consolidation selected one keeper and marked the duplicate superseded; the survivor's evidence refs were not unioned. The pinned source describes incoming fields replacing existing values, so this behavior is consistent with implementation intent rather than a confirmed defect. Supersede retained lineage on both old/new cells; refuting a bad region fact marked its dependent pattern stale through the refutation cascade. The private sentinel was returned to its owner and absent from unscoped search results. Public unrelated search hits in that query are not described as a scope leak.

## Graph traversal

Three graph repetitions compared lexical search with explicit `get_memory_context`. Direct search returned two of the three linked chain cells and omitted the pattern node each time. Context from the pattern anchor returned all three linked public cells and excluded the unrelated cell and private linked sentinel. This shows the explicit context API can provide the fixture's linked neighborhood; it does not measure automatic ThoughtLink expansion, which is not exposed as a supported server flag in the pinned version. The graph fixture was seeded through X-Ray's native MemoryCell operator interface because the official SDK upsert contract does not accept Links.

## Upstream coverage and contribution decision

X-Ray already has golden search tests, lexical/hybrid unit tests, near-duplicate cases, lifecycle/provenance tests, visibility checks, and ThoughtLink traversal tests. This experiment adds an independent Native MCP acceptance harness for condition-sensitive operational retrieval and readback, plus reproducible raw responses and deterministic scoring. It does not confirm a production defect. The shaping-on/off effect overlaps the topic of existing [issue #131](https://github.com/triageagent-dev/x-ray/issues/131); do not open a duplicate from this evidence. No new issue or PR was created. Evidence-ref replacement is explicit in source-level merge behavior, so documentation-only contribution is not sufficiently compelling here.

## Reproduction and files

Start at [REPRODUCE.md](REPRODUCE.md). Machine-readable run identity, commits, configs and artifact checksums are in [`results/experiment_manifest.json`](../results/experiment_manifest.json); integrity and row-count checks are in [`results/verification.json`](../results/verification.json). Raw MCP items and timing are retained per arm under `results/arms/`; lifecycle, graph and failed-attempt evidence are in their corresponding result files. Metrics can be regenerated with `python3 harness/calculate_metrics.py`.

## Limitations

Synthetic corpus and labels, small n, no statistical significance test, no hybrid embedding arm, no agent-generated answers, no EGO trace ingestion, no automatic ThoughtLink expansion, and no production workload. The result measures retrieval evidence IDs, not answer correctness, agent reasoning, or user benefit. See [LIMITATIONS.md](LIMITATIONS.md).
