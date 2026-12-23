# Artifact inventory

The [SHA-256 manifest](verification/SHA256SUMS) covers the published experiment except itself. [Reader receipt](verification/receipt.json) · [candidate checks](verification/checks.txt) · [reproduction](REPRODUCE.md). Originals are synthetic. All archive entries were read from local artifacts. The collection script allows only research records. Private runtime logs, generated kubeconfigs, tokens, relay paths and databases stay outside Git. ZIP members match source bytes. Container timestamps can differ on re-collection.

| Directory or archive under [raw](raw/) | Interpretation |
|---|---|
| [reporting](raw/reporting/) | Supplement S01–06 and S08. One manifest and one gzip JSONL per store. Example [S02 C](raw/reporting/S02-1-C.jsonl.gz). S03 IDs include store, round, size and retry flag. |
| [A](raw/A.zip), [B](raw/B.zip), [B2E07](raw/B2E07.zip), [B2E08-correct](raw/B2E08-correct.zip) | Original S01/S15, supplement S07. 65+65 completed, two incomplete B attempts retained. Manifests, MCP bodies, CR lists and E10 restart phases. |
| [D](raw/D.zip) | Ten separate administrative E07 controls. No inclusion in A/B pairs. |
| [initial](raw/initial/), [recovery](raw/recovery/) | 60 original stores, 56 complete. Six repeats of S05 and S09. Preserve both additional successful initial S05 observations. |
| [scaling](raw/scaling/), [waves](raw/waves/) | Three truncated attempts, then three complete stores with 300 rounds total. Do not infer whole rounds from prefixes. |
| [indexing](raw/indexing/), [boundary](raw/boundary/) | Three scheduled S12 stores. Ten independent handler/authorizer overlays on envtest for queued edits and elapsed deadlines. |
| [costs](raw/costs/), [benchmark](raw/benchmark/), [serial](raw/serial/) | Three batches of twelve. Exclude first two entirely. Original [bad CRC stream](raw/benchmark/S17-1-100-legacy-1000.jsonl.gz) is intentionally byte-preserved. Use only serial for timing comparison. |

Each gzip stream has an adjacent JSON run manifest with epoch seconds and driver exit. In the reporting series, read/send contain typed SDK data, point is the direct observer, storage is an application PUT response, mirror is the last ordinary read within the polling window, read with client −1 is an authoritative cross-check. The timestamp at is Unix nanoseconds. The original observations use fetch, append, state, race, measurement and other operation-specific rows. Success of the recording process does not imply a safety pass.

[Original reader](scripts/verify.py) reuses the frozen 002 wire decoder and separate scorer, compares normalized replies and spec maps, and inspects scheduled cases and samples. [Reporting reader](scripts/reporting.py) reconstructs fresh-read ordering, checks tokens against the stored UID and version, and measures outcomes from replies, PUTs and direct GETs. Neither consumes driver verdicts for correctness. [Original metrics](results/original.json) and [reporting metrics](results/reporting.json) are separate. See [limitations](LIMITATIONS.md) for failures and timing scope.
