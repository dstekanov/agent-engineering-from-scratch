# Schedule

Each entry inherits its assertion class from [expected.json](fixtures/expected.json). Repeat deterministic cases in three fresh stores, ten for lost updates and corrections. S01 and S15 share observations. No random sampling.

| ID | Controlled action |
|---|---|
| S01 | Replay stock E07, all E08, E10 including same-second and restart checks |
| S02 | A/B E07, D admin, C independent reads, persist e2, stale e3, reread, verify meaning, retry |
| S03 | C only. Each count and mode gets 30 reset targets. All sessions read before release. One attempt vs bounded retry with serialized fresh checks after the competitive first wave. Record final set and cache convergence |
| S04 | A/B E08-correct. C stale e3 after durable 19 ms + ec. Reread and withhold retry |
| S05 | Supersede, inspect both IDs and lineage, try old and fresh original |
| S06 | Refute and expire separately. Check stale and current inactive revisions |
| S07 | Empty, whitespace, duplicates, repeated successful request including prior token, overlap, unchanged timestamp and version on no-op |
| S08 | Missing, similar ID, admin delete and same ID recreated, try old revision |
| S09 | Full-write positive, private, human, observed, verified, managed kind and other namespace. Exercise read and write with member and read-only scope fixtures |
| S10 | Stop immediately on successful SDK return. Same store restart, inspect ordinary and persisted fetch, retry original token |
| S11 | Independent processes sharing one store with leader election, race and retry across replicas, poll both mirrors |
| S12 | Real reconciler with local vector fixture. Induce repeated reindex, compare pre/post revisions, check recovery and interference |
| S13 | Legacy before/after guarded, delayed async payload before version selection and/or held PUT, lifecycle and watch/index interference. Inspect actual persistence order |
| S14 | Isolate unavailable read, rejected update, cancellation, timeout and lost response. Read authoritative state after uncertainty |
| S15 | Replay all 17 original cases in A/B, compare schemas, SDK results, persisted and ordinary state |
| S16 | Valid, missing, duplicate, wet-mode and obsolete evidence under a fresh token |
| S17 | Same initial sizes. Legacy union and guarded addition, rejected stale attempt and full fresh retry. Warm up separately. Target 1000 measured samples per size/path. Record MCP times, backing requests, throughput, retries, convergence and resource cost where feasible |

[Reporting-service supplement](REPORTING-PROTOCOL.md) · separate request numbering, hypotheses, schedule and scoring frozen before the additional runs.
