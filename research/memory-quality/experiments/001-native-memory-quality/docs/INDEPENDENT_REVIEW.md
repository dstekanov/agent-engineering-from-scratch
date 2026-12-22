# Independent review

A separate reviewer inspected the frozen dataset, result files, pinned source state and metric implementation after execution.

## Confirmed

- Dataset files reproduce all declared SHA256 values; the pinned X-Ray checkout was clean.
- Each A/C raw retrieval file contains the expected 240 successful MCP calls, with 60 at each K, 3 repetitions, and no tool errors.
- Reviewer recalculation matched the core hit, recall, all-required, nDCG and latency aggregations from raw responses.
- Fixture-owner exact fetch verified all 50 cells. Unscoped fetch omitted the private control cell as intended.
- Both retrieval arms used the official Go X-Ray SDK over Native MCP; the server source remained unmodified.

## Label and interpretation corrections

- Q13 requests both current and historical region knowledge. Its refuted historical cell is relevant context, not misleading exposure; it is excluded from mismatch subsets.
- Q16 labels staging and production evidence as relevant and has no conflicting ID. It is not informative for condition-mismatch rates, so the final condition subset is Q03/Q04.
- IDs labeled both conflicting and relevant/supporting are not counted as misleading exposure. Final metric formulas and denominators are documented in `METRICS.md` and reflected in `results/verification.json`.
- Q03 contains two closely worded standard-configuration facts; they have distinct evidence roles/IDs but the reviewer notes their semantic overlap can make that label less discriminative.

## Interpretation and remaining limitations

The result supports a descriptive observation that recall shaping reduced recovery of labeled required evidence at moderate K on this particular fixture. It does not establish statistical significance, expected production benefit, or a general regression. Reviewer examined G/H evidence refs: write dedup retained the original identity while replacing refs with the incoming write; consolidation kept one duplicate and did not union refs. This matches the pinned source's incoming-field replacement behavior. No false merge was demonstrated by the lifecycle pair; same-kind conditional distinctions were not fully covered there, though main retrieval fixtures do include condition-sensitive records.

Reviewer recommended adding machine-readable run provenance and completing documentation; these are present in `results/experiment_manifest.json`, `results/verification.json`, `docs/RESULTS.md`, and `docs/CURRENT.md`. Metric subset adjustments were then applied and aggregates regenerated; the reviewer did not re-review those adjusted subset rates, which are mechanically calculated from the same inspected raw records and final documented labels.
