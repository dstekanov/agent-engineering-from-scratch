# Research log (append-only)

- **2026-12-20** — [Session record](sessions/2026-12-20.md): public-safe report of Experiment 001 archived, lexical comparison reported complete / planned matrix PARTIAL, NO-GO for new upstream contribution. Source review and limitations preserved. Original raw artifacts pending local import; Experiment 002 proposed only. Public portfolio established; no upstream action or QA deployment changes.

- **2026-12-21** — [Session record](sessions/2026-12-21.md): Experiment 003 registered; BM25 baseline reported on ten fictional LinkedIn UI titles and three frozen queries. Arithmetic cross-check agrees; original notebook/raw evidence pending import. Exact cosine and HNSW pending. No production decision or upstream action.

- **2026-12-22** — [Session record](sessions/2026-12-22.md): Experiment 003 BM25 original artifacts published and readback verified; baseline metrics unchanged. Full-title/full-query Nomic embeddings and exact cosine selected as next arm; HNSW to reuse vectors. No semantic run yet; no new contribution candidate.

- **2026-12-22** — Experiment 003 exact cosine reported: Nomic 768-dimensional normalized vectors, Recall@3 1.0, Precision@3 4/9, MRR 1.0 on fixed ten titles/three queries. Missing einops recovered; raw semantic artifacts pending. Next preserve vectors then HNSW; no generalization or upstream action. See [results](experiments/003-retrieval-algorithms/RESULTS.md).

- **2026-12-22** — Experiment 001 originals imported from the operator's local checkout. Independent verification matched all eight retrieval and latency groups and the adjusted Q13/Q16 subsets. The raw records show Q12 was empty on all 24 requests. The [artifact inventory](experiments/001-native-memory-quality/ARTIFACTS.md) records the correction and safety exclusions. Captured baseline verified, planned matrix PARTIAL, upstream contribution NO-GO. [Session record](sessions/2026-12-22.md).

- **2026-12-22** — Experiment 003 HNSW ANN Recall@3 1.0 reported (9/9 exact neighbors); all three arms measured, original semantic/ANN evidence pending. Source inspection: X-Ray v2.17–2.19 replaces HNSW with exact scans and normalized partition blocks; historical parameters recorded. No runtime change or new upstream issue. [Results](experiments/003-retrieval-algorithms/RESULTS.md).

- **2026-12-22** — Independent public readback at `ef7c6523`: all 176 numeric retrieval fields across eight groups match raw ranked IDs and frozen labels. Three distinct queries account for the all-required recall gain; Q10 remains incomplete in both arms, and misleading exposure at K=10 is higher with shaping off. [Dated result addendum](experiments/001-native-memory-quality/RESULTS.md#2026-12-22--captured-evidence-verified-addendum). No live rerun or upstream action; PARTIAL / NO-GO unchanged.

- **2026-12-22** — Experiment 003 COMPLETE for the frozen fixture. Imported the original semantic and HNSW records, checked frozen hashes and all three arms, and saved the separate HNSW replay. All nine approximate neighbors matched the exact top three. One personal path was removed from the public HNSW notebook's install output. The upstream source review remains pinned. [Verification and inventory](experiments/003-retrieval-algorithms/ARTIFACTS.md) · [Session](sessions/2026-12-22.md).

- **2026-12-22** — Experiment 002 contribution-first amendment: selected existing OSS-024 for focused investigation of unchanged-claim evidence enrichment and deterministic stale read/write controls. Current v2.19.3 source and targeted issue/PR searches reviewed; no confirmed new defect, no run or external action. [Plan](experiments/002-evidence-preservation/PLAN.md). Experiment 001 NO-GO unchanged.

- **2026-12-22** — Experiment 002 local baseline authorized. Re-resolved X-Ray main and v2.19.3 to the same commit and froze the 17-arm fixture and semantic oracle before live execution. [Execution protocol](experiments/002-evidence-preservation/PLAN.md#2026-12-22--runtime-execution-protocol).

- **2026-12-22** — Experiment 002 COMPLETE at X-Ray v2.19.3. All 51 Native baseline runs and three separate admin controls completed. Independent read-only verification confirms E07 lost an acknowledged ref in 3/3 runs, E08 restored stale content in 3/3 in-place corrections with zero revivals after retirement, and Kubernetes rejected three stale resource versions. E10 preserved claim state but lost fractional timestamp precision. OSS-024 GO to design review, with upstream scope open. [Results](experiments/002-evidence-preservation/RESULTS.md) · [Session](sessions/2026-12-22.md).

- **2026-12-22** — Joint review of Experiment 002: independently inspected 18 critical raw traces; E07/E08/E10 same-second and admin conflict observations agree. Proposed generic opt-in exact-ID CAS with a narrow evidence-only fallback; current async persistence/mirror and multi-replica paths require feasibility review. [Decision proposal 002](knowledge/decisions/002-native-conditional-memory-update.md). No implementation or upstream submission.

- **2026-12-23** — OSS-024 narrow evidence-only CAS prototype implemented in the owner's fork on X-Ray v2.22.2 (`cd5df3b`). [Verified single-commit branch](https://github.com/dstekanov/x-ray/commit/5a5057e05a40fc668aa3f39f95b26dc6b66476fd) includes MCP/SDK, proposed ADR 072, spec and regression tests. `make fmt`, `make lint`, `make test` passed; opt-in envtest ran three times against real Kubernetes API server and etcd with two independent handlers. Conditional append preserves refs, rejects stale correction/retirement and concurrent losers, and supports fresh-read retries. Restricted to exact-ID active public derived cells, full-write access, Kubernetes backend. No blanket protection against unguarded writers; indexing may invalidate token; no deployed multi-replica/restart/EGO qualification or stock v2.22.2 rerun. Narrow fallback chosen for review, not an accepted upstream design. Next: owner review and duplicate recheck, then request approval for upstream proposal. No upstream issue/PR created.

- **2026-12-23** — [002-B protocol](experiments/002b-guarded-evidence-enrichment/PLAN.md) frozen. Verified parent and current main coincide. Historical 002 offline verification passed. No new measurements yet.

- **2026-12-23** — 002-B first runtime checkpoint. A replay complete. Local TCP port exhaustion interrupted S03, some control and focused checks. S17 reset raced legacy status. Preserve failed attempts and repeat with connection reuse and conditional fixture reset.

- **2026-12-23** — 002-B checkpoint. All 300 guarded waves completed after connection reuse. Delayed mixed writers and ordinary mirror divergence reproduced. Rejected an S17 archive on CRC error despite a zero process exit. Repeat after synchronized trace close. [Session](sessions/2026-12-23.md).

2026-12-23 · Resumed 002-B. Inspected earlier originals including serial benchmark, verified the existing reader, confirmed remote main at cd5df3b and fork at 5a5057e. Freeze reporting supplement before new runtime.

- **2026-12-23** · 002-B reporting service scenarios except waves complete. Guarded persisted state passed stale correction and restart. Ordinary cache mismatch observed. Expanded compatibility audit found ancillary source-note inventory differences. See [session](sessions/2026-12-23.md).
