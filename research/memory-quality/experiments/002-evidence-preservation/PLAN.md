# Experiment 002 — Evidence Preservation & Knowledge Evolution

Status: PROPOSED, not executed. Execution is gated on Experiment 001 artifact recovery and verification.

## Why
A memory system may replace previous evidence refs when an equivalent claim is written. It is not necessarily a defect: the incoming claim may intentionally supersede the old one. The real question is whether supported Native operations and host policy can retain independently applicable evidence while avoiding false attribution and destructive merging.

## Comparison
Use isolated fictional claims, an independently labeled fixed fixture, unmodified pinned upstream and official Native API. Compare write dedup on/off and supported explicit lifecycle operations. Exercise independent confirmation E1/E2, equivalent restatement, enrichment, same-kind condition difference, contradiction, supersession, refutation, and restart; include negative controls. Record exact IDs, content, conditions, refs, links, supersedes, active/reachable evidence and visibility before/after. Identify which behavior comes from the store versus calling policy. Determine support retention and incorrect merge/attribution per scenario; independently verify source semantics and raw readbacks. Freeze exact acceptance, data, pins, and run config before execution.

## What decision changes
If current APIs already support correct preservation, document and use them rather than proposing an extension. A reproducible unmet need may warrant evidence-safe lifecycle docs/tests or a maintainer-aligned opt-in enhancement. Never blindly union refs across materially changed claims. No new issue/PR, configuration change, experiment execution or paid calls are approved by this plan.


## 2026-12-22 — Contribution-first execution amendment (OSS-024)

Experiment 001 artifact recovery gate is satisfied: 480 archived requests and eight metric groups verified; no fresh live rerun. Experiment 001 remains PARTIAL / NO-GO for a distinct PR. Experiment 002 is ready for fixture/preflight and local execution, not yet measured. Primary candidate: OSS-024, independent corroboration versus replacement; do not broaden to general semantic consolidation or change default dedup semantics.

**Upstream reference:** X-Ray main resolved to v2.19.3 commit `e4ebc41c3038546d8960fd8a810e82f60b12aaae` on 2026-12-22. Re-resolve at execution and record exact source/build digests. Inspected [Store.UpsertDedup](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/pkg/memstore/store.go#L443-L509) clones incoming refs, preserves identity/links/supersedes, unions tags; [MemoryStore.write](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/internal/xray/memory.go#L530-L589) replaces explicit refs, preserves them when omitted on exact-ID update; [consolidation](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/internal/xray/memory.go#L832-L889) preserves superseded IDs; [spec](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/docs/spec.md#L101-L123) specifies refutation and dedup. [SDK Write](https://github.com/triageagent-dev/x-ray/blob/e4ebc41c3038546d8960fd8a810e82f60b12aaae/pkg/xray/memory.go#L201-L255) supplies evidence refs, no exposed compare-and-set/append mode in reviewed schema. Contradictory near-duplicates intentionally can replace prior statements (neardup_test.go L181–196). #131 addresses read-side shaping, not this. Targeted issue/PR searches evidence, dedup, consolidation, optimistic and lost update found no matching evidence enrichment proposal; not exhaustive; inspect related ADR/API/CR resourceVersion alternatives and recheck immediately before submission.

**Research question:** Is there a reusable need for safe, explicit, idempotent evidence enrichment of an unchanged claim, which cannot be met by existing sanctioned API? Distinguish direct active support from reachable historical lineage and global deletion. A client can fetch a cell, verify the claim and explicitly write the union today. The narrower hypothesis is that two independent clients using that recipe can silently lose an acknowledgement, or reapply stale claim content after a correction, because a read followed by replacement is not a guarded operation. This is a proposed extension, not a confirmed upstream defect.

### Frozen scenario matrix and protocol

Before execution author a public-safe fixture of fictional entities, exact claims, evidence cells and expected applicability/support sets; no model required. Use one isolated persisted envtest store per arm/scenario, official Go SDK and Native HTTP MCP, explicit scope/subject/kind, no production data. Baseline stock v2.19.3 or its exact SHA; rerun minimal positive case on original Experiment 001 pin if practical, not as substitute for current. Controls: default dedup on/off, explicit ID update, supersede, consolidate report/apply. Wait for durable storage readback before restart; capture full raw requests/responses, IDs, source and binary SHA, flags, labels hash, persistence before/after, exact native readback, unauthorized negative controls. Three repetitions in fresh stores; repeats are not independent scenarios.

| Case | Action | Expected invariant / check |
|---|---|---|
| E01 | Equal claim independently confirmed by E1 then E2, new IDs, dedup on | Measure whether one keeper retains both refs; stock replacement may be intended. |
| E02 | Same exact ID, omitted refs then explicit union after fetch | Compare preservation and existing sequential workaround; verify retry idempotency. |
| E03 | Dedup off, report then apply consolidation | Report-only no mutation; retired refs accessible via supersedes? Separate active direct and reachable support. |
| E04 | Same wording with different version/environment/condition | No false attribution of prior evidence to new condition; test same-kind near-neighbor. |
| E05 | Contradiction and explicit supersede | Old evidence must not become support for opposite claim; preserve existing replacement behavior. |
| E06 | Refute named supporting cell | Check documented one-hop cascade; refs model derivation, not proof that another ref alone suffices. Do not change refute semantics. |
| E07 | Two clients fetch same E1 snapshot, one writes E1+E2, then the other writes stale E1+E3 | Deterministic stale read sequence, both writes acknowledged; measure final refs, check whether any supported guard/atomic operation avoids loss. |
| E08 | Client reads C1, other corrects/retire C1, stale client attempts enrichment | Stale operation must not silently revive or change updated claim in proposed semantics; compare stock behavior and existing safe route. |
| E09 | Retry same enrichment; wrong owner/subject, prohibited origin, missing/retired target | No duplicate refs, authorization bypass, resurrection or implicit cross-scope mutation. |
| E10 | Persisted restart after successive writes, including two writes in same second | Same IDs, exact support set, status and claim; check revision/precision if considering a CAS. |

Metrics: direct valid evidence retention = retained applicable expected refs / expected refs; false evidence attribution count; silent lost acknowledged refs; stable-claim mutation count; rejected stale/unauthorized ops with no mutation; reachable historical refs separately, status, identity, restart equality. Record per scenario and exact sets, not just an average. Validate the frozen label oracle independently. No paid LLM or EGO judge needed; engineering contract tests/native acceptance recorded separately; EGO trace availability reported honestly, no invented score.

### Contribution decision and candidate patch (only after stock evidence)

- NO-GO if stock Native API already supplies robust equivalent operation under the demonstrated deployment constraints, or support-only semantics do not fit evidence_refs. Document supported recipe instead; existing Kubernetes resourceVersion route may be viable for admins but not equivalent to shared Native SDK access.
- GO-to-maintainer-review if E07/E08 reproduce an unmet Native-client need and positive/negative controls substantiate it. Minimal candidate: exact-ID evidence enrichment operation guarded by current claim revision (or atomic add for verified unchanged claim if existing revision mechanism suffices), union/deduplicate only caller-verified refs; keep replacement, default dedup, refutation, scope and provenance semantics unchanged. Do not union merely due to fuzzy match. Compare alternatives: explicit guarded update vs dedicated append, existing CR route, single-writer host. Do not invent an API until existing paths reviewed. Single-process locking is not proof of replica/storage safety.
- Patch in local scratch/fork only after scope review; first write upstream-style failing test, then minimal implementation and SDK/MCP/docs only as required, existing tests + stock vs patch same fixture, fresh-store/restart and negative controls. Acceptance for supported positive cases: all expected refs retained, no duplicate refs, no silent stale-content overwrite, zero false attribution, zero unauthorized mutation; replacement/refute regression tests pass. Record remaining multi-replica limits explicitly.
- PR dossier: problem/user story, stock exact reproduction, expected/actual, why existing API insufficient, minimal diff alternatives, before/after table and commands, compatibility limits. Prepare draft text locally and stop before external outreach/issue/PR pending owner approval. No promise of merge. Only one active contribution selected for this research; OSS-026 remains fallback regression/test candidate, #131 complementary evidence only.

## 2026-12-22 — Runtime execution protocol

The operator authorized local baseline execution and publication of reviewed public-safe artifacts to the research repository. This session stops after baseline verification and documentation. The frozen [fixture](datasets/fixture.json), [labels](datasets/labels.json) and [hashes](datasets/SHA256SUMS) define 17 arms across E01–E10, three fresh stores per arm. No model or EGO runner participates. The original-pin live replay is optional and outside the current matrix.

Use v2.19.3 with a detached unmodified checkout, Go 1.27.5, the pinned Go SDK and Kubernetes envtest 1.34.0 as in Experiment 001. Capture Native HTTP body pairs via the SDK transport, exact fetches, and discrete Kubernetes readbacks at persistence gates. E07 performs both old-snapshot reads before either write, waits for persistence between writes, and adds a serialized fresh-read control after the loss observation. E08 tests correction, supersession and refutation in independent stores. E09 covers shared-secret ownership and a cluster-seeded human origin. It measures exact-ID create on a missing target separately from nonexistent evidence IDs. E10 records two distinct persisted writes, Native and CR revision fields, plus active and superseded cells on X-Ray process restart without restarting envtest.

Acceptance for execution requires complete traces for all arms, including valid negative responses, independent raw-artifact scoring, and verified research-remote readback. A failed semantic invariant is an experimental result. An initialization, transport or persistence barrier failure makes that attempt incomplete. Retain failed records and retry with a fresh store.

### 2026-12-22 — Supplemental Kubernetes control

The Native baseline is complete. No frozen dataset or expectation changes. Before scoring the administrative alternative, run E07 in three new envtest stores, then use the cluster-admin kubeconfig to compare two Kubernetes replacements based on one CR snapshot. A uses the current resourceVersion and changes refs to E1+E2. B uses the original resourceVersion to send E1+E3 and should receive a conflict. B then reads again and supplies E1+E2+E3 with the current resourceVersion. Measure the persisted CR only for the admin path, separately from Native results. This tests the documented Kubernetes mechanism and does not put Native clients on the Kubernetes API.

### 2026-12-22 — Execution disposition

**COMPLETE.** The frozen 17-arm matrix ran in 51 fresh stores. The supplemental admin control ran in three more. See [results](RESULTS.md) and [independent verification](results/verification.json). OSS-024 moves to joint design review based on E07 and E08. The upstream design decision remains open.
