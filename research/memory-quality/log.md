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
