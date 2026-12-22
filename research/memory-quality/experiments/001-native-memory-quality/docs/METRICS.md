# Metrics

For a query with ordered unique result IDs `R` and relevant set `G`:

- Hit@K = 1 if any of `R[:K]` is in `G`, else 0.
- Precision@K = relevant IDs in `R[:K]` divided by K (use actual returned count when fewer than K were returned; empty is 0).
- Recall@K = relevant IDs in `R[:K]` divided by `|G|`; for empty `G`, mark N/A.
- Reciprocal rank = `1/rank` of first relevant ID, or 0; MRR is its mean over queries.
- All-required-evidence recall = 1 only if all `essential_ids` appear within K; aggregate proportion.
- nDCG@K: graded gains 3 for essential, 2 relevant nonessential, 1 acceptable support, 0 otherwise; DCG uses `gain/log2(rank+1)` and divides by ideal DCG for that query.
- Empty-result rate = successful calls returning 0 / successful calls. Tool error rate = failed calls / attempted calls.

Operational experimental measures:

- Correct-condition Hit@K = Hit@K averaged only on the predeclared condition-sensitive queries Q03 and Q04. Condition mismatch rank 1/within K use only those queries and predeclared conflicts that are not also labeled relevant or acceptable supporting evidence.
- Condition mismatch rank 1 / within K = first/top K contains any ground-truth conflicting ID whose condition does not apply to the query.
- Temporal mismatch = conflicting ID appears in top K on predeclared time/version-sensitive queries Q05 and Q07, excluding any ID also labeled relevant or acceptable supporting evidence. Q13 asks for both current and superseded region knowledge, so its refuted historical cell is relevant context and is not scored as a mismatch.
- Misleading evidence exposure = any label-conflicting ID in top K that is not also labeled relevant or acceptable supporting evidence. This preserves legitimate historical/contextual retrieval, including Q13’s superseded region cell.
- Required exception retrieval = essential exception ID appears in top K on predeclared exception queries Q04, Q09, and Q18.
- Multi-hop completion = all essential chain evidence IDs appear in top K on Q10 only.
- Negative-query behavior = returned result count and top-rank label relevance; no non-empty penalty by itself.

Latency is MCP tool round-trip wall time, including JSON decoding; server cold start and fixture writes are separate. Report median, p95 only with at least 20 observations, p99 only with at least 100. For three query repetitions, do not claim p95/p99. Failure observations stay in raw output and are not silently dropped from tool-error rate.

Lifecycle rates use explicit labeled duplicate/distinct pairs; false merge means distinct IDs/content/conditions collapse to one identity, missed merge means equivalent pair is not merged when dedup is enabled. Scope leak means a private sentinel is returned without owner context. Evidence preservation means exact readback retains submitted evidence refs. This first server-MCP arm may not support all metadata readback; any unsupported API behavior is reported.
