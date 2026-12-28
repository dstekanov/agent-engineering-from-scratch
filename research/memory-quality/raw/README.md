# Raw evidence

The reviewed Experiment 001 originals live beside the [frozen dataset](../experiments/001-native-memory-quality/datasets/) and [result records](../experiments/001-native-memory-quality/results/). The [artifact inventory](../experiments/001-native-memory-quality/ARTIFACTS.md) records the byte hashes, excluded metadata and independent checks. Keep evidence with its experiment, preserve the original byte hashes and use immutable run IDs. Larger reviewed evidence may use content-hashed public artifact links.

- [Experiment 002](../experiments/002-evidence-preservation/ARTIFACTS.md) preserves the original Native MCP traces and Kubernetes readbacks from 51 baseline stores and three separate admin controls, with fixture hashes and an independent verification receipt.

- [Experiment 002-B](../experiments/002b-guarded-evidence-enrichment/ARTIFACTS.md) includes matched A/B traces, guarded and mixed-writer schedules, reporting-service replication and preserved incomplete batches.

- [Experiment 004](../experiments/004-relation-aware-memory-refutation/ARTIFACTS.md) preserves three Go and three Native passes, including raw SDK transport bodies, persisted lifecycle snapshots, simulated decisions and a separate [verification receipt](../experiments/004-relation-aware-memory-refutation/verification/receipt.json).

- [Experiment 005](../experiments/005-ego-online-evaluation/ARTIFACTS.md) preserves synthetic OTLP batches, exact local Jev request bodies, decoded API observations and selected online rows for three matrices and one clean replay. Credentials and databases were excluded at collection.

- [005-S2b](../experiments/005-s2b-ego-budget-restoration/ARTIFACTS.md) preserves three matched restart pairs for the separate [005-S2 candidate](../experiments/005-s2b-ego-budget-restoration/README.md). No runtime archives are committed.
- [006](../experiments/006-ego-golden-case-provenance/ARTIFACTS.md) preserves 200 schedule records, four additional REST context checks and filtered stock test outcomes. Exact decision bytes, review responses, read-only case observations and independent fixture labels are retained separately.
- [007](../experiments/007-ego-budget-accounting/ARTIFACTS.md) preserves external evaluator observations, held reservations, read-only cost rows, historical result identities, skip reasons, three initial timeouts, a joined ledger and independent checks. Only synthetic archives were used. No databases or credentials retained.
- [007 standalone evidence](../experiments/007-ego-budget-accounting/mre/ARTIFACTS.md) contains five reviewed JSON reports and their console, timing and exit records. The [receipt](../experiments/007-ego-budget-accounting/mre/receipt.json) separates three primary trials and two optional comparisons from the earlier 277 archives.
- [EGO-008](../experiments/008-ego-utc-midnight/ARTIFACTS.md) includes reviewed binary readings, calendar and compatibility results, manifests, test excerpts and independent checks. Original local logs, executables and synthetic SQLite databases stay outside Git.
