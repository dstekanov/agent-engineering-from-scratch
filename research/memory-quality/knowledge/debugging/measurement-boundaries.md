# Measurement traps — distinguish mechanisms and missing evidence

Source: [Experiment 001](../../experiments/001-native-memory-quality/RESULTS.md) and linked public X-Ray source.

- In the reviewed X-Ray revision, shaping controls pool size, rerank and near-duplicate collapse together. Change one mechanism at a time for causal attribution; record candidate sets before/after each stage.
- A lexical-only run cannot evaluate hybrid retrieval. Explicit get_memory_context does not demonstrate automatic ThoughtLink expansion. No EGO trace/judge run means no answer-quality score.
- Repeated requests improve timing observations but are not independent new queries. Verify denominators; retain original and adjusted label versions; report unavailable raw data.
- Current-cell evidence ref replacement is not proof of deletion of the original evidence source. Examine readback, supersession lineage and reachability separately.

These are research constraints, not verified bugs.

## Reusing a recorded score

[006](../../experiments/006-ego-golden-case-provenance/RESULTS.md) separates the score-time conversion, effective input per metric, stored reference and replay. A late tool result can change the comparison without changing the final behavior. An excluded or duplicate result can change an export without changing the judge request. Compare actual selected inputs under the same rendering policy when available. Mark historical applicability unknown when the evidence is unavailable. Keep independently checked postconditions separate from both the recorded score and a reviewer's endorsement.
