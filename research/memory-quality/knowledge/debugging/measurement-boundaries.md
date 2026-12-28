# Measurement traps — distinguish mechanisms and missing evidence

Source: [Experiment 001](../../experiments/001-native-memory-quality/RESULTS.md) and linked public X-Ray source.

- In the reviewed X-Ray revision, shaping controls pool size, rerank and near-duplicate collapse together. Change one mechanism at a time for causal attribution; record candidate sets before/after each stage.
- A lexical-only run cannot evaluate hybrid retrieval. Explicit get_memory_context does not demonstrate automatic ThoughtLink expansion. No EGO trace/judge run means no answer-quality score.
- Repeated requests improve timing observations but are not independent new queries. Verify denominators; retain original and adjusted label versions; report unavailable raw data.
- Current-cell evidence ref replacement is not proof of deletion of the original evidence source. Examine readback, supersession lineage and reachability separately.

These are research constraints, not verified bugs.

## Reusing a recorded score

[006](../../experiments/006-ego-golden-case-provenance/RESULTS.md) separates the score-time conversion, effective input per metric, stored reference and replay. A late tool result can change the comparison without changing the final behavior. An excluded or duplicate result can change an export without changing the judge request. Compare actual selected inputs under the same rendering policy when available. Mark historical applicability unknown when the evidence is unavailable. Keep independently checked postconditions separate from both the recorded score and a reviewer's endorsement.

## A score snapshot cannot by itself establish daily usage

[007](../../experiments/007-ego-budget-accounting/RESULTS.md) separated admission estimates, held reservations, dispatches, responses, metric outcomes, settled units and restart inputs. For a repeated session with one then two requests, the latest cost was two and settled usage three. Two surviving results did not encode all three attempts. Retries could also exceed an estimate while restoring correctly. To test operational impact, match prehistory and the next input, observe the exact skip reason, and use a cap where a cold estimate fits the disputed allowance. Check the UTC date of the meter separately from the calendar date used by a startup query.

The [standalone comparison](../../experiments/007-ego-budget-accounting/mre/RESULTS.md) illustrates why the intervention matters. Both twins had three calls in their latest row and six settled before the probe. Only the restarted meter read three. Compare uninterrupted usage with cumulative dispatches and restored usage with both dispatches and surviving rows. [UTC boundary selection](../decisions/008-ego-utc-midnight.md) can independently change which rows qualify. The [008 recount](../decisions/008-utc-review.md) brackets startup between a recorded exit and status read. Check both the UTC date and the new process's calendar date across that interval before attributing a difference to timezone handling.
