# Experiment 001 — Native Memory Quality

## 2026-12-22 — Captured evidence verified (addendum)

The original report below is preserved as a historical snapshot. [Artifact import and corrections](ARTIFACTS.md) and [reproduction instructions](REPRODUCE.md) were published at [ef7c6523](https://github.com/dstekanov/agent-engineering-from-scratch/commit/ef7c65239ffe103eeede88a5fd2832ed60a88493). The manifest identifies the original run date (2026-12-17) and X-Ray pin `669eddbb8cbec7dfd10c4ca0596bfac861f2f586`. An independent GitHub readback of both raw retrieval JSONL files and frozen labels recalculated 176 numeric fields across all eight saved retrieval metric rows: all matched within 1e-12. All 24 Q12 calls returned no results. A fresh live MCP collection was not performed.

At K=3/5/10 the paired comparison is:

| All-required evidence coverage | Shaping on | Shaping off |
| --- | ---: | ---: |
| Completed repeated requests | 45/57 | 54/57 |
| Completed distinct positive queries (all 3 repeats) | 15/19 | 18/19 |
| Incomplete query IDs | Q10, Q11, Q16, Q19 | Q10 |

The +15.79 percentage-point difference corresponds to three distinct query scenarios, not nine independent scenarios. Both arms miss required Q10 evidence even at K=10. This supports investigating grounded multi-step retrieval rather than merely increasing K. Q10's missing evidence does not prove that explicit graph context fixes that specific query; the separate graph fixture has different inputs. At K=10 misleading exposure rises from 18/60 to 21/60 when shaping is off, so completeness is not the only objective. A created 50 cells, C updated them after restart: a matched fresh-store or counterbalanced run would be needed for a stronger causal/configuration claim. No recommendation to disable shaping.

**Status:** captured lexical baseline independently checked; original matrix PARTIAL; fresh live reproduction unverified; upstream NO-GO unchanged. Experiment 002 is still proposed. Current research priorities remain in the area index; no new run authorized.

---

Archived 2026-12-20 from the implementation agent's supplied final report. This is an independent engineering research record, not an upstream defect report. Original run date and exact runtime pins are pending the local manifest import.

- **Execution:** reported complete for the lexical subset; original matrix PARTIAL.
- **Decision:** NO-GO for a new upstream issue or PR from this run.
- **Evidence:** runtime numbers are implementation-agent-reported; documenting agent did not rerun the experiment or inspect raw artifacts. A separate source review is identified below.
- **Data:** fictional engineering fixture. No employer or production data disclosed.
- **Related upstream:** [X-Ray issue #131](https://github.com/triageagent-dev/x-ray/issues/131).

## 1. Why and expected gain

Test whether a Native MemoryCell search returns every essential piece of evidence when wording, applicability conditions, history or competing claims overlap; test whether memory lifecycle and explicit links preserve usable knowledge. Goal: identify a justified upstream contribution or a concrete improvement to agent evaluation, not build a competing memory store or benchmark for its own sake. The reusable isolated harness and frozen labels support future controlled comparisons even if no new contribution is justified.

## 2. Codex-reported experiment (preserved results)

### Upstream capability coverage and architecture
Pinned X-Ray already includes search, near-duplicate, lifecycle, provenance, visibility and ThoughtLink tests plus a deterministic golden search corpus. Reuse rather than duplicate. The run used unmodified pinned X-Ray, official Go SDK, streamable HTTP Native MCP, isolated Kubernetes envtest. Seeded cells were exact-fetched before ordered search results and timings were recorded. Runtime artifacts were outside Git.

### Environment and dataset
macOS arm64; Go 1.23.5 automatically downloaded 1.27.5 to satisfy module requirements; Docker 27.4.0, Node 20.15.0, Python 3.12.4, Git 2.54.0, Kubernetes envtest 1.34.0. Lexical only; no embedding model. Frozen corpus: 50 fictional MemoryCells, 20 queries, relevant/essential/supporting/conflicting evidence labels. No employer or production data; the fixture is fictional. Exact X-Ray, AlwaysOn, EGO and Spot revisions and settings reportedly in the run manifest; not independently available here.

### Retrieval and timing

| Arm | All-required recall K=3 | K=5 | K=10 | nDCG K=3 | nDCG K=5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shaping on | 0.789 | 0.789 | 0.789 | 0.822 | 0.836 |
| Shaping off | 0.947 | 0.947 | 0.947 | 0.908 | 0.932 |

240 requests per arm, 480 total; zero tool errors. Hit@K = 1.0 both arms at every K. All-required recall improved by 15.8 percentage points at K=3/5/10; this is not a production effect estimate. 60 observations per arm/K were reported for latency; repeated requests across 20 unique queries are not independent new test scenarios. Warm local MCP medians: 3.63–4.08 ms; p95 descriptive; p99 omitted. Timing excludes startup, seeding, embeddings, model calls and network costs.

Rank-one condition mismatch was zero in both arms, while mismatched evidence occurred lower in results. Condition subset Q03/Q04; temporal subset Q05/Q07. Q16 has no conflicting label; Q13 asks for historical context. Subsets were narrowed after label review. Preserve original scores and adjusted subsets with separate provenance. Exact metric denominators must be read from raw data; no inference from rounded fractions.

### Lifecycle and graph context
- Write dedup enabled: equivalent write kept first cell identity but replaced its evidence refs with incoming refs.
- Write dedup disabled: consolidation kept one duplicate and superseded the other without merging refs. Supersede/refutation cascade reportedly behaved as expected; owner-scoped private sentinel appeared for its owner, not unscoped search. No lifecycle defect established.
- Three repetitions: direct search found two of three linked chain cells; explicit `get_memory_context` returned three of three, excluding unrelated and private linked cells. This does not test automatic link expansion; the latter was unavailable through supported server configuration at the run pin.
- No EGO trace ingestion, agent replay or judge evaluation. Returned IDs/timing do not establish reasoning, answer factuality or learning.

### Independent verification
A separate reviewer reportedly confirmed dataset integrity, clean pinned X-Ray checkout, complete A/C counts and recalculated core metrics. Reviewer flagged Q13/Q16 label overlap; adjusted subset rates were not separately reviewed. Verification artifacts are local. Exact artifact hashes and denominator reconciliation are pending remote access/verification.

### Hypotheses

| ID | Outcome reported |
| --- | --- |
| H1 | Supported for exact lexical retrieval |
| H2 | Inconclusive: hybrid unavailable in run |
| H3/H4 | Partially supported: lower-ranked conflicting evidence, no top-rank mismatch in condition subset |
| H5 | Inconclusive for automatic expansion; explicit context completed chain |
| H6 | Supported on fixture: shaping off increased all-required recall |
| H7 | Partial: lifecycle identity/evidence transitions consistent with source contract |
| H8 | Boundary: retrieval alone cannot prove reasoning quality |

### Artifacts and reproduction
The implementation agent reports these paths relative to the original research checkout (not available in this repository yet): `README.md`, `docs/REPRODUCE.md`, `docs/LIMITATIONS.md`, `datasets/manifest.json`, `results/experiment_manifest.json`, `results/metrics.csv`, `results/verification.json`. After artifact safety review and import, append a commit-pinned link and verify checksums and raw counts. Reported commands from research repo root:

```sh
python3 harness/verify_dataset.py
python3 harness/calculate_metrics.py
```

These commands have not been run in this documentation session. Upstream checkouts reportedly separate and clean; no upstream issue, PR or publication made. No local paths are represented as remotely accessible files.

### Limitations and upstream decision
Small, synthetic, lexical-only workload; no inferential analysis, hybrid embedding comparison, EGO or agent answer evaluation, automatic expansion, or complete same-kind false-merge tests across applicability conditions. Evidence-ref replacement matches source incoming-field semantics. Related shaping issue exists. Codex recommends NO-GO for a distinct upstream contribution; reusable research fixture remains useful.

## 3. Independent source review and interpretation

A separate source review inspected X-Ray v2.16.0 commit `669eddbb8cbec7dfd10c4ca0596bfac861f2f586`, not independently verified as the experiment runtime pin. See [searcher.go](https://github.com/triageagent-dev/x-ray/blob/669eddbb8cbec7dfd10c4ca0596bfac861f2f586/pkg/memstore/searcher.go), [store.go](https://github.com/triageagent-dev/x-ray/blob/669eddbb8cbec7dfd10c4ca0596bfac861f2f586/pkg/memstore/store.go) and [#131](https://github.com/triageagent-dev/x-ray/issues/131).

- Shaping switch controls candidate pool size, rerank and read-side near-duplicate collapse together. Default no-source-relation pool is K without shaping vs max(K, min(4K, 60)) with shaping. The observed arm difference does not isolate the causal stage. #131 already describes this coupling and a separate comparison across 120 questions/1,514 sections/67 policies with candidate pool held at 40. Do not claim a confirmed ranking defect or compare different metrics/corpora as equivalent; any complementary evidence should be reviewed independently before maintainer discussion with owner approval on the existing issue.
- `UpsertDedup` preserves existing ID, CreatedAt, Links, Supersedes, CellOriginated, unions tags, and uses incoming fields except stated special handling. Evidence ref replacement is therefore consistent with current semantics. Read-time collapse, write dedup and consolidation are distinct mechanisms. A missing ref in the current cell is not proof that original external evidence was globally deleted. Consolidation records superseded IDs; whether original support remains accessible to a reasoning agent must be tested.
- True equivalence may warrant independent evidence accumulation, but blindly unioning refs from contradictory or conditionally distinct claims may misattribute support. Native explicit operations and host verification may already meet the need; test before suggesting an extension.

## 4. Transferable lessons and next step

Evaluate all required evidence, not merely a first relevant hit; separate search result quality from grounded agent answers. Test explicit linked-context traversal when the task requires multiple related pieces of evidence. Distinguish true equivalent confirmations from changed or conditional claims before accumulating evidence. Compare configurations one mechanism at a time and protect original source references.

The next candidate, [Experiment 002 — Evidence Preservation & Knowledge Evolution](../002-evidence-preservation/PLAN.md), is proposed, not executed. First recover and independently verify the original Experiment 001 artifacts; do not treat this report as reproduced results or a production recommendation.

**Final decision:** NO-GO for a new upstream issue/PR from this run. A negative decision does not invalidate the engineering baseline or the research questions.
