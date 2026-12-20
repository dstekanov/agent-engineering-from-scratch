# Experiment 001 — artifact inventory and reproduction status

The original executable experiment is on the operator's machine. The public report is a faithful summary of the supplied result, not a copy of uninspected raw data. Do not claim a complete reproducible package until these artifacts are imported and verified.

| Original relative path | Purpose | State |
| --- | --- | --- |
| `datasets/manifest.json` and frozen fixture | Corpus/query identities, labels, hashes | Reported locally; not reviewed/imported |
| `harness/verify_dataset.py` | Dataset integrity | Reported command, unexecuted here |
| `harness/calculate_metrics.py` | Deterministic aggregates | Reported command, unexecuted here |
| `results/experiment_manifest.json` | Source pins, environment, runtime settings | Not reviewed/imported |
| `results/metrics.csv` and raw MCP responses | Metrics and exact ordered results | Not reviewed/imported |
| `results/verification.json` | Review/hash/count receipt | Not reviewed/imported |
| `docs/REPRODUCE.md`, `docs/LIMITATIONS.md` | Reproduction and caveats | Not reviewed/imported |

Import procedure: preserve the original local checkout and commit identity; work from a fresh checkout of the public portfolio, copy only audited research-safe files into an isolated experiment directory, preserve byte hashes, fix relative-path packaging only if needed and record any differences. Prefer small reproducible fixtures and original raw responses; exclude tokens, logs with secrets, temporary envtest databases, binaries, nested Git directories, unrelated or non-public content. Re-run dataset verification and metric regeneration, have adjusted labels independently checked, then commit/pin exact artifact inventory and reproduction commands. Never force-push or overwrite the source checkout. Do not start another run during the import.

See [RESULTS.md](RESULTS.md) for reported findings.
