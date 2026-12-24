# Evidence inventory

|Artifact|Identity and role|
|---|---|
|[Frozen manifest](protocol.sha256)|13 entries at cfffad0ca4d3364b48f850c000806b9152e56655. [Graphs and queries](fixtures/graphs.json), [design strata](fixtures/design.json), [adjudication](fixtures/oracle.json), [generator](scripts/design.py) and preregistration.|
|[Driver](harness/main.go) · [runner](scripts/run.sh)|ac6bd0c611b851ec6587039f57e0f51dc1826afc, external Go executable. [Toolchain](ENVIRONMENT.md) and [pins](sources.txt).|
|[Observation manifest](raw.sha256)|Run01. [Raw directory](raw/) holds three Go and three Native gzip streams, resource counts and [attempt log](raw/README.md). No private cluster state included.|
|[Simulation](policies/decide.py) · [scorer](scripts/score.py)|Primary decisions, metrics, incoming-only subset, runtime agreement and three retrieval aggregates under [result manifest](results.sha256).|
|[Verifier](verification/check.py) · [receipt](verification/receipt.json)|Independent decode and count check. No dependence on notebook or policy modules.|
|[Notebook](notebooks/004.ipynb)|Executed on preserved data. Ten inline PNG figures. [Render code](scripts/render.py) and [reproduction](REPRODUCE.md).|
|[Complete file manifest](files.sha256)|All tracked experiment files except this checksum list itself. The dated session records publication checks.|

[Metrics](results/metrics.json) maps all, first_per_family and field=value slices to graph counts, measured agreement and latency, measured and simulated layers, and Native retrieval. Ratio arrays are numerator then denominator. A zero denominator means unavailable. Matrices are expected rows × decisions in keep, retire, review order. Graph-level origin is B's origin. A graph with mixed edges uses its design stratum. The incoming-only table instead filters actual B links to A without a cell citation. The contradiction stratum includes S16 successors. S03 isolates the five independently supported counterclaims.
