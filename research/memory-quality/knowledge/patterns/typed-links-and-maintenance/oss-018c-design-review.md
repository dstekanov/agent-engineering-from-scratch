# OSS-018C · ThoughtLink semantics and Native link authoring

**Retrospective design review · 27 December 2026 UTC · OSS-018 / OSS-025**

## Executive decision

**Research recommendation — CONDITIONAL GO for a future `link_memory` prototype. NO-GO for changing default `refute_memory` behavior.** A Native caller can follow an existing link from an observation to a known pattern but cannot record that association directly. Adding a link changes which cells a later full-access refutation can retire. Resolve that consequence with maintainers and obtain separate owner authorization before prototyping.

|Evidence or decision|Scope|
|---|---|
|Measured results|Experiment 004 recorded stock policy A on Go and Native MCP, with persisted state checked separately. The exploratory Go probes are separate observations.|
|Retrospective simulations|Policies B–E and the additional relation exclusions use frozen graphs and labels. Their scores describe offline decisions only.|
|Design proposals|The single-edge MCP and SDK contract, guardrails, acceptance tests and OSS-025 evaluation remain unimplemented and untested.|
|Maintainer decisions|The [reply on #208](https://github.com/triageagent-dev/x-ray/issues/208#issuecomment-8075001322) confirmed the missing integration and requested alignment. As of this review, the public thread recorded no approval for a prototype or a change to refutation. Both recommendations above belong to this research review.|

The strongest case for a narrower rule is correlation. Ignoring that relation alone would spare 55 supported claims in the frozen suite. Every affected claim was independently supported by construction. The suite lacks the opposing case needed to establish safety. Broadening the exemption to include contradiction can instead keep a guess active. Preserve the [004 NO-GO](../../../experiments/004-relation-aware-memory-refutation/CONTRIBUTION-DECISION.md).

**Question.** Can X-Ray let an authorized agent add one directed association between existing cells without conflating navigation with proof, overwriting host data or making unearned promises about persistence? This is a retrospective of recorded decisions and public source. All new calculations are offline. No new experiment, model, implementation or upstream submission.

[Evidence](#evidence-and-reconstruction) · [Architecture](#existing-architecture) · [Semantics](#relation-matrix) · [Direction](#direction-and-history) · [Policies](#policy-retrospective) · [Design choices](#design-choices) · [Proposed contract](#proposed-contract) · [Acceptance](#future-acceptance) · [Agent use](#agent-use) · [Alignment brief](#internal-alignment-brief)

## Evidence and reconstruction

### Pins and discussion

|Snapshot|What was checked|
|---|---|
|M · [cd5df3b178e24072ab28e3f93d65213ed31087e4](https://github.com/triageagent-dev/x-ray/commit/cd5df3b178e24072ab28e3f93d65213ed31087e4)|Measured 004. Annotated tag v2.22.2, object `28e493bea128cfaa4cbc754aaa537c298c9a2c15`, peels to M. [Original pins and build identities](../../../experiments/004-relation-aware-memory-refutation/sources.txt).|
|F · [9f33dc2262a1eccae8ca44a32b989e6b5886d95f](https://github.com/triageagent-dev/x-ray/commit/9f33dc2262a1eccae8ca44a32b989e6b5886d95f)|[Fork review](fork-review.md). Only two expiry rows in [Kinds](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/docs/spec.md#L75-L85) changed from M. Same [link writer](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/memstore/store.go#L675-L752), [enum and cap](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/memstore/store.go#L1457-L1481), [cascade](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/memstore/store.go#L873-L939), [MCP](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/internal/xray/mcpserver.go#L308-L335) and [SDK](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/xray/memory.go#L199-L229).|
|U · [e09f98322d58ca623aba4325fd95ffb405d926c8](https://github.com/triageagent-dev/x-ray/commit/e09f98322d58ca623aba4325fd95ffb405d926c8)|Read-only main snapshot on review date. No M→U diff in `api/v1`, `config/crd`, `internal/xray`, `pkg/memstore` or `pkg/xray`. [AddLink](https://github.com/triageagent-dev/x-ray/blob/e09f98322d58ca623aba4325fd95ffb405d926c8/pkg/memstore/store.go#L698-L753), [refute dispatch](https://github.com/triageagent-dev/x-ray/blob/e09f98322d58ca623aba4325fd95ffb405d926c8/internal/xray/mcpserver.go#L427-L467) and [SDK Write](https://github.com/triageagent-dev/x-ray/blob/e09f98322d58ca623aba4325fd95ffb405d926c8/pkg/xray/memory.go#L199-L234) still match. [ADR-073](https://github.com/triageagent-dev/x-ray/blob/e09f98322d58ca623aba4325fd95ffb405d926c8/docs/adr/073-shards-primaries-and-read-replicas.md#L1-L16) concerns the snapshot server. No runtime extrapolation.|

Unless marked otherwise, source links below pin M. The earlier [discovery probe](oss018_test.go) and [24 observations](link-results.log) are separate from 004. At F the [probe](link25_test.go) and [three archived passes](link25.log) show one edge after two writes, one forward neighbor, zero in reverse and a cascade to the observation. Separate low-level calls accepted an absent target, expired target and weight 1.2 each time. These checks neither exercised MCP writes nor proved that identical requests leave timestamps unchanged.

[Issue #208](https://github.com/triageagent-dev/x-ray/issues/208) asks whether this should stay host-only. The [only reply returned across all pages](https://github.com/triageagent-dev/x-ray/issues/208#issuecomment-8075001322) on inspection, by den-vasyliev on December 25, confirms the missing wiring and says “Before prototyping, two things we should align on”. The wording “we likely shouldn't cascade refutations over associative relations” is tentative. The reply distinguishes correlation from derivation, highlights outgoing direction, requests endpoint existence, visibility, scope, weight and host-link protection at capacity, and invites another view. No agreed relation partition, API or implementation approval was visible.

### Inventory and method

|Evidence|Independent readback|
|---|---|
|[Plan](../../../experiments/004-relation-aware-memory-refutation/PLAN.md), [protocol hashes](../../../experiments/004-relation-aware-memory-refutation/protocol.sha256), [design](../../../experiments/004-relation-aware-memory-refutation/fixtures/design.json), [graphs](../../../experiments/004-relation-aware-memory-refutation/fixtures/graphs.json), [oracle](../../../experiments/004-relation-aware-memory-refutation/fixtures/oracle.json)|Frozen at `cfffad0`. SHA-256 for graphs `4451119c0b212b976719cf32db7b16d8593e8219c3cf2b7139ace80218513618`. All three input digests matched. [Scenarios](../../../experiments/004-relation-aware-memory-refutation/SCENARIOS.md) S01–17 supply graphs. S18 measures reads on them.|
|[Driver](../../../experiments/004-relation-aware-memory-refutation/harness/main.go), [environment](../../../experiments/004-relation-aware-memory-refutation/ENVIRONMENT.md), [raw manifest](../../../experiments/004-relation-aware-memory-refutation/raw.sha256), [six streams and attempt notes](../../../experiments/004-relation-aware-memory-refutation/raw/README.md), [resources](../../../experiments/004-relation-aware-memory-refutation/raw/resources.json)|Driver at `ac6bd0c`, Run01 at `781cd13`. Decoded all Go snapshots, Native SDK and HTTP records and Kubernetes custom resource (CR) specs. Checked phases, IDs, refs, edges, statuses, audit and response cascade sets.|
|[Result hashes](../../../experiments/004-relation-aware-memory-refutation/results.sha256), [runtime pairs](../../../experiments/004-relation-aware-memory-refutation/results/runtime.json), [retrieval](../../../experiments/004-relation-aware-memory-refutation/results/retrieval_resets.json), [incoming subset](../../../experiments/004-relation-aware-memory-refutation/results/incoming_only.json)|Matched per-reset runtime rows against raw calls and state. Compared retrieval summaries and inspected ranked and context IDs. [Archived test stdout](../../../experiments/004-relation-aware-memory-refutation/verification/contract-tests.txt) is historical only.|
|[Policy inputs and rules](../../../experiments/004-relation-aware-memory-refutation/policies/decide.py), [scorer](../../../experiments/004-relation-aware-memory-refutation/scripts/score.py), [decisions](../../../experiments/004-relation-aware-memory-refutation/results/decisions.json), [metrics](../../../experiments/004-relation-aware-memory-refutation/results/metrics.json)|Joined graph ID and local node key. Recounted all 94 groups for Go, Native, CR and B–E, checking matrices, precision, recall, coverage and unresolved counts. No changes to labels.|
|[Full manifest](../../../experiments/004-relation-aware-memory-refutation/files.sha256), [independent reader](../../../experiments/004-relation-aware-memory-refutation/verification/check.py), [receipt](../../../experiments/004-relation-aware-memory-refutation/verification/receipt.json), [session](../../../sessions/2026-12-27.md)|50/50 checks passed. Protocol 13/13, raw 8/8 and results 5/5 overlap that inventory. Reader output matched byte for byte. A separate temporary calculation checked SDK snapshots against the CR and Go views.|

**Units.** Five fictional domains × 24 distinct (domain, facts) pairs give 120 fact families. Each domain supplies 53 variants, hence 265 graphs. The same templates recur across domains. Three resets per layer give 795 **pairs** of Go and Native interventions, or 1,590 primary refutations. Five cycle graphs repeated once per reset add 15 pairs or 30 calls, for 1,620 total. CR readback is a third view of Native state. It adds no intervention. None of these repeat counts measures independent semantic diversity.

Go used fresh stores with `AddLink`. Native used three isolated envtest passes with disjoint subjects and administratively seeded CRs within each pass. S16 separately expired and superseded cells. The driver polled CR status for acknowledged changes before its post-read. All 795 primary pairs matched on cascade IDs and state across Go, SDK and persisted specs, including the expected one-hop rule. Cycle repeats added zero transitions. Historical evidence supports a point check after waiting. It cannot establish synchronous durability.

Scoring uses only the first reset of each graph and the oracle roles `claim` and `successor`, excluding targets, source records and retired history. This yields 415 initially active claims, 245 supported (K), 155 without sufficient warrant (T) and 15 unresolved (U). [Adjudication](../../../experiments/004-relation-aware-memory-refutation/DATASET.md) concerns active trust after withdrawal. The same investigator wrote labels and scenarios. The reviewed records were complete and the counts matched. The original executable and control-plane binaries were identified by archived hashes only. No independent rebuild, new adjudication or live replication.

## Existing architecture

`-->` denotes an existing path. The dotted path is the proposed single-edge operation only. Native reads use the served copy. A stored link can affect later lifecycle operations without being traversed first.

```mermaid
flowchart TD
  A[Agent] --> S[Go SDK or MCP client]
  S --> M[Native MCP scope and handler]
  M --> V[MemoryStore adapter]
  M -. proposed link_memory .-> W[Proposed full-write checks]
  W -. guarded mutation .-> V
  V --> G[Shared memstore engine]
  H[Go host AddLink or ingest] --> G
  G --> L[Source cell with outgoing ThoughtLinks]
  V --> P[CellSyncer asynchronous persist]
  P --> K[MemoryCell CR]
  D[Administrative seed] --> K
  K --> R[Seed and reconcile]
  R --> G
  L --> C[Context traversal or optional expansion]
  C --> A
  A --> O[Refute expire or supersede via MCP]
  O --> M
  L --> I[Incoming citation scan on full refute]
  I --> G
```

### Authoring and access

1. [ADR-020](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/020-associative-memory-architecture.md#L7-L10) leaves model work with callers. [ADR-051](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/051-mcp-tools-general-agentic-memory.md#L79-L94) favors distinct primitives and composed workflows. [ADR-062](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/062-memory-engine-as-a-library.md#L20-L42) puts shared semantics in one engine with a server adapter. None grants a remote write right.
2. [Schema](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/api/v1/memorycell_types.go#L7-L64) stores the edge in the source's `Links` slice. [CRD](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/config/crd/xray.triageagent.dev_memorycells.yaml#L109-L139) describes relation and range without enforcing that enum or numeric bounds there. [Item.LinksSet](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/item.go#L29-L40) marks an authoritative whole set, even empty, for a write. [Upsert](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L347-L390) otherwise preserves previous edges when no replacement is supplied. [SetLinks](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L672-L681) internally replaces the slice for ingestion. Direct CR loading and host writes are separate trust paths.
3. [ThoughtLinkRejection and AddLink](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L675-L753) reject an empty destination, unknown relation, self-link and missing source. Under lock the store clones the slice, replaces the first matching (destination, relation) regardless of weight or appends a new pair. At **12 or more total entries**, a new pair must strictly outweigh the weakest. Ties among victims favor the largest destination ID for eviction. Replacement bypasses the cap. Success stamps the source and signals change. There is no host flag, target lookup, effective activity check, weight range check, per-caller check or durable receipt here. [Pruning](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L755-L775) deliberately permits targets held outside this map. Stronger Native checks must leave that host use intact.
4. [MCP upsert](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L308-L354) and [SDK Write](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L199-L234) take cell evidence. [SDK Item and Link](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L40-L76) expose edge evidence on reads. [Fetch/Get](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L138-L165) and [maintenance methods](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L264-L374) do not add a setter. No `link_memory` registration or SDK wrapper found at any pin. Sending a raw tool call cannot supply an absent server operation.
5. [Write maps](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L23-L41) and [dispatch](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L650-L717) distinguish full write, read and member write-own. Unlisted tools default to read scope. [ADR-067](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/067-mcp-member-access.md#L19-L47) binds members to the authenticated owner. [Private ownership](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/private.go#L13-L43) uses a `user:` tag, while stored subject describes the instance. The [adapter](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memview.go#L98-L110) presents the owner as subject on private reads. [Fetch](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L153-L184) skips inaccessible IDs. [Existing writes](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L514-L546) check ownership and exclude configuration. Visibility of a target alone gives no right to change the source.

### Reads, lifecycle and persistence

- **Context.** [Native handler](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L568-L588) → [anchor resolution and traversal](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L1048-L1178) → [SDK ContextItem](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L350-L374). Public active anchors resolve by case-insensitive ID, subject, then substring. Outgoing steps multiply activation by 0.6 × weight, depth 3 by default, maximum 8. The traversal retains a higher score on revisit and orders score ties by ID. SDK context rows give anchors and scores, without an edge-by-edge proof. Use exact fetch for links and evidence. The queue expands before the final active/public result filter. [Private result tests](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpmember_test.go#L378-L402) do not establish exclusion of every path through an ineligible intermediate. Treat that as an untested boundary.
- **Search.** [Expansion defaults off](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L246-L248). [Optional expansion](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/searcher.go#L646-L728) appends outbound neighbors only within remaining space and at most half the limit. First encountered target wins deduplication, then source rank and descending weight order the candidates. Activity and partition checks apply. [Source collapse](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/searcher.go#L523-L549) is a separate configurable relation-based substitution. Neither makes every edge searchable. S14 varied weight from 0.1 to 1.0, changing direct activation from approximately 0.06 to 0.60. All 20 B cells still retired.
- **Full refutation.** [Specification](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/spec.md#L95-L107), [ADR-053](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/053-graduate-to-v1-and-align-with-core.md#L31-L46), [engine](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L846-L939) and [handler](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L427-L467) agree. Record reason, evidence and time in the root's `data.refuted`. Retire the root and each other [active](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/item.go#L76-L84) derived cell with a bare or `cell:`-prefixed cell citation or an outgoing link to the root. No relation, weight, link evidence or other warrant veto. No recursion. Protected origins are exempt as neighbors, without blanket immunity as named targets. The engine scans without a neighbor ownership predicate. Bound members use [RefuteOnly](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L794-L805) on their own private target. No cascade.
- **Other transitions.** [Expire](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L816-L837) marks stale and drops lexical eligibility. [Library Supersede](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L970-L1026) marks old history and records lineage. [Native Supersede](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L728-L765) writes a distinct successor without dedup then marks the old cell superseded. Neither runs the incoming refute scan nor automatically rewrites links to point to the successor. Exact [GetItem](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L917-L930) can still return history. [Server retention](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync.go#L111-L119) keeps retired cells subject to [deadline deletion](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync.go#L267-L299).
- **Persistence.** [Adapter](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L768-L805) returns changed views. [persistAll](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L414-L425) skips an absent syncer or launches a goroutine and logs errors. [CellSyncer.Persist](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync.go#L557-L648) reads the CR, creates if missing, compares desired content or updates the object. [Non-nil links](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync.go#L697-L719) supply the whole slice, otherwise the old set survives. A link-only change can retain an embedding. [Seed](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync.go#L147-L181) and [watch](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync.go#L292-L300) feed [MirrorCell](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L1212-L1226) and [Mirror](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L581-L625). A local engine signal alone is no CR acknowledgement. [ADR-071 status](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/071-one-store-two-backends.md#L1-L18) and [served-copy rule](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/071-one-store-two-backends.md#L30-L40) distinguish the memory server from snapshot notes. Do not import SQLite or sharded note guarantees.

## Relation matrix

[Schema names](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/api/v1/memorycell_types.go#L7-L21), [ADR-020 list](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/020-associative-memory-architecture.md#L65-L71) and [closed validator](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L1457-L1481) agree on **six** values. Upstream specifies directed associations and confidence. The readings below are proposed conventions informed by the fixtures. Upstream does not define a truth calculus for the verbs. Host sets can carry other strings. Examples include [derived_from](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory_sourcecollapse_test.go#L17-L25), [causes](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory_provenance_test.go#L48-L57) and [relates_to](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/voice_memory_context_test.go#L34-L36) in tests. They are neither new recommendations nor additional model values.

**Common rule for every row.** X → Y means X owns the edge. A full refutation of X marks X stale and leaves Y alone through this edge. Refuting Y marks Y stale and also retires X if X is active and derived. A separate citation or return edge can change the first outcome. A bound member can retire only an owned private target and never its neighbors. No label alone establishes dependence in either direction. Under a warrant-based interpretation retirement is justified only when a necessary premise fails and no sufficient alternative remains. The examples below explain when to accept or question a retirement, without changing the operational rule.

[Original graphs](../../../experiments/004-relation-aware-memory-refutation/fixtures/graphs.json) · [expected warrants](../../../experiments/004-relation-aware-memory-refutation/fixtures/oracle.json) · [measured incoming-only subset](../../../experiments/004-relation-aware-memory-refutation/results/incoming_only.json) · [first Go stream](../../../experiments/004-relation-aware-memory-refutation/raw/go-1.jsonl.gz) · [first Native stream](../../../experiments/004-relation-aware-memory-refutation/raw/native-1.jsonl.gz). Counts isolate X=B pointing to Y=A with no B cell citation of A. Each row shows observed stale B and the **retrospective** K/T/U split of those B labels. Scenarios with A → B or direct refs provide additional controls outside that denominator.

|Relation and proposed reading X → Y|Asymmetry and evidence question|Refute X · effect on Y|Refute Y · effect on X and measured B|Judgment and unresolved convention|
|---|---|---|---|---|
|`triggers` · X initiates or prompts Y, causal or operational|Asymmetric. Initiation need not guarantee occurrence.|Y stays. Review a prediction based solely on X separately from a logged result.|X retires if eligible. 5/5, split 5/0/0.|An independent trigger can survive a disputed result. Check whether this denotes a rule or an actual firing. S09 g013–015, g018.|
|`caused_by` · X is attributed to cause Y|Asymmetric effect → cause. A causal explanation can fail while the observation stands.|Y stays. Recheck a cause inferred only from X.|X retires if eligible. 10/10, split 5/5/0.|Retire an inference solely from Y. Keep a separately measured effect. Is the attribution proposed or established? S07 g007–009.|
|`correlates_with` · X co-varies with Y, association|Meaning can be symmetric. Storage chooses a navigation direction. No entailment.|Y stays. A projection solely from X could still lose support.|X retires if eligible. 55/55, split 55/0/0.|Preserve independent readings. Retire a proxy-based inference only after establishing that the failed proxy was essential. That negative case is missing here. Which observation window and starting anchor? S05 g005, S11 g025–027, S12–14 g029, g040–044.|
|`precedes` · X comes before Y in time or sequence|Asymmetric order, no causal commitment. [Voice fixture](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/voice_memory_context_test.go#L34-L36) uses document order.|Y stays. An inferred later milestone may need review.|X retires if eligible. 5/5, split 5/0/0.|Preserve separately timed events. Retire an inferred timestamp if its sole reference fails, untested here. Is this event order or document order? S06 g006, g016.|
|`explains` · X offers an account of Y|Asymmetric explanatory role. Either assertion might have other evidence.|Y stays. A sole-premise inference should retire. An observed Y can stand.|X retires if eligible. 5/5, split 5/0/0.|Retire an account justified only by the withdrawn report. Preserve an independently documented antecedent. Does X assert a mechanism or explain this occurrence only? S08 g010–012, g017.|
|`contradicts` · X disputes Y under a common scope|Incompatibility may be symmetric. The act of disputing is directed. Withdrawal does not prove the rival.|Y stays. Recheck it on its own evidence.|X retires if eligible. 20/20, split 10/5/5.|Keep a witnessed correction, retire a guess, review a weak lead. Are time and scope identical and alternatives exhaustive? S03–04 g003, g004, g019 and S16 g049.|

These are 100 link-only eligibility observations. For example, the 20 incoming contradictions count B alone. The broader contradiction stratum includes the five active S16 successors too. No reciprocal edge is required. A caller should choose a direction that truthfully describes the intended relationship.

## Direction and history

```text
Stored                       Context before                   Full refute A
A ───────────▶ B              from A reaches B                 A stale, B active
A ◀─────────── B              from B reaches A                 A stale, B stale
A ◀──────────▶ B              either anchor reaches both       A stale, B stale
A              B              each anchor alone                A stale, B active
```

```text
Context from X follows the arrows       X ───▶ Y ───▶ Z
Full refute Z checks incoming edges     X      Y ◀─── Z withdrawn
                                        active stale   stale
A citation can change that boundary     X cites Z directly ⇒ X also stale
Cycle in g040                           A ───▶ D ───▶ B ───▶ A
Full refute A                           A and B stale, D active
```

The backward arrow in the second line represents the retirement effect, never a stored return edge. Assume shared active derived claims with no additional citations unless specified. Every stale node loses ordinary active eligibility. Survivors can still miss a ranked query. In all three resets all 235 link-bearing cells per reset retained their links on exact fetch and in the CR after intervention. A retained edge has no separate validity verdict. Existing expiration and deletion rules limit historical access.

|Case|Evidence and lifecycle interpretation|
|---|---|
|A → B, B → A, both|Matched S11 g025–027. With B independently backed by C, B survived 5/5, 0/5, 0/5 respectively when A was withdrawn. The first reset's post-search returned B and C in g025, only C in g026 and g027. Before withdrawal A's context missed B in g026. An incoming scan still found it.|
|No edge|S01 g001 B cites C and survives. S02 g002 B cites A alone and retires. Cell refs affect eligibility without making context traverse to the cited cell.|
|Chain|Generic X → Y → Z above renames g029's D → B → A. B and D have independent records. D stays active after A falls. The driver anchored A and B, so traversal from D is a source prediction. S12 g036 instead has a chain of cell citations, with four unsupported later steps surviving. In g038 independent totals at D justify stopping there.|
|Cycle|S13 g040 uses a directed association cycle with independent support. Both initial anchor contexts reached all three. After refuting A neither retired anchor returned context. D stayed active. Repeat refutations preserve status, without proving identical audit bytes or testing a circular proof.|
|Multiple relations for the same ordered pair|No such fixture. Store identity permits different relations. Traversal compares scores by ID, one-hop search deduplicates targets before sorting, and refute selects each citing cell once. Expect a single affected source even with an additional cell citation. Metadata order, persistence, capacity and concurrent writes for parallel edges need tests.|

**Retrieval is a separate outcome.** [Recorded reads](../../../experiments/004-relation-aware-memory-refutation/results/retrieval_resets.json) show correction Recall@3, @5 and @10 moving from 10/10 to 5/10. S03 corrections disappeared, S16 successors remained. All 245 supported claims were still fetchable by ID, only 30 were ranked afterwards. The original query targets B and was subject-filtered. This is neither a generic ranking benchmark nor evidence that a model used a returned fact.

## What the evidence can express

- **Cell refs** record sources drawn on. An explicit citation can be entirely appropriate for a sole premise (g002), incomplete for an implicit inference (g009, g012, g015), or incidental to an independently supported claim. The engine treats occurrence of the withdrawn ID as sufficient for one-hop retirement.
- **Edge refs** support the asserted connection. In S15 g045–048, B points to C. A on B itself or in both locations retired B in 10/10 graphs. A only on that link or absent kept B active in 10/10. The latter lacks the required cell warrant even under policy E. The destination C is distinct from link evidence A.
- **Necessity and sufficiency** require independent judgment. S10 g021 and g022 have identical flat refs [A, C]. A dispatch journal alone suffices in g021. In g022 both data and editorial approval are necessary. A list can name both inputs but cannot distinguish OR from AND, convey independence, or certify scope. A weight is confidence in a relationship. It supplies none of those operators.
- **Provenance and uncertainty.** g020's hint, g023's sample and g004's alternative warrant review. In g024 C copies A. A second ID adds no independent witness. Preserve C as a record of what it reported even if the conclusion fails. In g003 the verified schedule independently warrants the correction. In g005 and g016 independently recorded trends and times likewise survive semantically.
- **Authority and history.** S17 g050–053 intentionally gives fragile warrants to all origins. Only derived B cascades. Protected records can require review without authorizing automated retirement. In S16 g049 previously stale Y and superseded Z remain historical, B retires and separately sourced U survives. Lineage does not redirect old edges or validate a new claim.

## Policy retrospective

Only A was measured. B–E are frozen simulations over pre-intervention links, refs, origin and status. The oracle enters scoring only. The names below follow the [original comparison](../../../experiments/004-relation-aware-memory-refutation/POLICY-COMPARISON.md). Precision counts correct retirements over all retirements, including wrongly retired U. Recall uses all 155 T. Coverage excludes holds. Each U decision remains unresolved. A hold earns no automatic success.

|Policy|K kept /245|K retired /245|T kept /155|T retired /155 (recall)|Precision|Automatic /415|Holds /415|New T kept vs A|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|A · observed one hop|140|105|70|85/155|85/205|415|0|0|
|B · direct cell refs|225|20|80|75/155|75/105|415|0|10|
|C · B plus incoming triggers, caused_by, explains|210|35|75|80/155|80/125|415|0|5|
|D · recursive loss of every explicit route|245|0|50|105/155|105/105|415|0|15|
|E · D plus review|80|0|25|105/155|105/105|210|205|0|

**Where the errors move.** All five leave protected neighbors alone. Each retains the 15 deliberately unsupported protected claims. A suppresses the witnessed correction g003 but correctly removes g002. B rescues g003 and misses g009 and g019 across domains. C recovers g009, sacrifices observed effects and antecedents in g007, g017 and g018, and still trusts g019. E holds surviving mixed support, direct link neighbors in either direction and dependent claims reached via refs. Its 205 holds include 165 K, 25 T and 15 U. It misses g046. Review effort and reviewer accuracy are unmeasured.

**D's 15 regressions.** Select oracle T, stock T and D K from [individual decisions](../../../experiments/004-relation-aware-memory-refutation/results/decisions.json). Every affected node is B. Each row spans five domains. D follows explicit refs back to terminals and treats any surviving path as sufficient, including an empty parent list on a non-root claim.

|Case|Graph IDs|Why the claim survives incorrectly|
|---|---|---|
|S07 implicit cause|g009, g062, g115, g168, g221|`caused_by` is present, the sole premise is absent from cell refs. D treats the effect as self-standing.|
|S04 unsupported rival|g019, g072, g125, g178, g231|`contradicts` supplies no warrant. Withdrawing CSV does not establish PDF. This guess lacked support even before withdrawal.|
|S10 joint rule|g022, g075, g128, g181, g234|C survives but is necessary and insufficient. The algorithm treats it as a full substitute.|

D fixes 35 previously missed T retirements in S12. That leaves 70 − 35 + 15 = 50 unsupported claims active. Its other 35 survivors comprise 15 protected claims, 10 missing cell citations in S15 and 10 missing derivations in S08–09. The 15 U promoted by D are **additional**, outside the 50. “Exposure” here means active eligibility under a decision, without simulated search results.

### Sensitivity and competing interpretations

[Strata](../../../experiments/004-relation-aware-memory-refutation/fixtures/design.json) are graph attributes, including B origin and designed chain depth. Counts below come from the same [decisions](../../../experiments/004-relation-aware-memory-refutation/results/decisions.json) joined to [labels](../../../experiments/004-relation-aware-memory-refutation/fixtures/oracle.json). Each cell is **false retirements / unsupported active / holds**. The second column gives K/T/U totals. Marginal slices overlap. A stratum can include other directions, cell refs and additional nodes. It cannot isolate a relation by itself.

|Slice|K/T/U|A|B|C|D|E|
|---|---|---|---|---|---|---|
|triggers|10/10/0|5/5/0|0/5/0|5/5/0|0/5/0|0/0/15|
|caused_by|5/10/0|5/0/0|0/5/0|5/0/0|0/5/0|0/0/10|
|correlates_with|135/35/0|55/10/0|0/10/0|0/10/0|0/10/0|0/10/65|
|precedes|10/0/0|5/0/0|0/0/0|0/0/0|0/0/0|0/0/10|
|explains|10/10/0|5/5/0|0/5/0|5/5/0|0/5/0|0/0/15|
|contradicts|15/5/5|10/0/0|0/5/0|0/5/0|0/5/0|0/0/20|
|No relation|60/85/10|20/50/0|20/50/0|20/50/0|0/20/0|0/15/70|
|Direction AB|20/20/0|0/10/0|0/10/0|0/10/0|0/10/0|0/0/30|
|Direction BA|65/15/5|60/0/0|0/10/0|15/5/0|0/10/0|0/0/75|
|Independent evidence|155/0/0|85/0/0|0/0/0|15/0/0|0/0/0|0/0/110|
|Implicit evidence|0/20/0|0/10/0|0/20/0|0/15/0|0/20/0|0/0/20|
|Derived origin|245/140/15|105/55/0|20/65/0|35/60/0|0/35/0|0/10/205|
|Depth 2|25/15/0|10/5/0|5/5/0|5/5/0|0/0/0|0/0/15|
|Depth 3|40/20/0|10/10/0|5/10/0|5/10/0|0/0/0|0/0/20|
|Depth 5|70/30/0|10/20/0|5/20/0|5/20/0|0/0/0|0/0/30|
|First graph per family|70/50/15|35/5/0|5/5/0|10/5/0|0/5/0|0/0/80|

At depth one, D retains 50/90 unsupported versus A's 35/90. Its aggregate advantage depends on repeated deep variants. Taking only the first graph per (domain, facts) leaves 135 claims in 120 graphs. Both A and D keep 5/50 unsupported, with different errors. This order-sensitive check does not imply equal sampling probabilities. Among the 15 ambiguous labels (g004, g020, g023 and analogues), A retires all, B and C keep five and retire ten, D keeps all and E holds all. Pooling those with T would change the question.

**Additional retrospective calculation for #208.** For each eligible node, keep stock's derived-origin condition and direct cell citation. Otherwise retire only if an outgoing edge targets A with a relation outside the exclusion set. Count once per node. Match the three-exclusion version against every C decision on scored nodes. The [offline calculation](../../../sessions/2026-12-27.md#recalculate-the-exclusions) uses two narrower exclusions chosen after seeing the cases. Neither ran on X-Ray.

|Ignored for retirement only|Supported kept /245|False retirements /245|Unsupported active /155|Correct retirements /155|U retired /15|
|---|---:|---:|---:|---:|---:|
|Correlation|195|50|70|85|15|
|Correlation and order|200|45|70|85|15|
|Also contradiction (C)|210|35|75|80|10|

Both narrow exclusions preserve full automatic coverage with no new T kept here. The incoming-only subset has **zero T or U correlation or order controls**. For example, a prediction that relies solely on a proxy with an omitted citation would test the opposite risk. That is a proposed countercase, without a measured outcome. Both exclusions also conflict with the current any-link contract. The [frozen gate](../../../experiments/004-relation-aware-memory-refutation/ACCEPTANCE-CRITERIA.md) rules out choosing by aggregate gains while that conflict remains. **Clarify the default now. Defer both narrower defaults and opt-in relation switches.** A caller can reopen sources, withhold doubtful answers and inspect returned cascade IDs. A new server-side review state is unjustified.

## Design choices

Letters here identify architectures, independent of the policy labels above. Each writer would need the same scope, non-disclosure and concurrency checks below. No design has runtime acceptance.

|Choice|Fit, reuse and new work|Retrieval, autonomy and lifecycle|Compatibility, cost, tests and open decision|
|---|---|---|---|
|A · Add one edge, keep refutation|ADR-051/062 primitive using the engine, new guarded mutation, MCP and SDK. Requires source authority, target visibility and safe write-back.|Agents can author traversable paths. A new incoming citation can retire an independently supported source.|Additive API, existing data rules preserved. Moderate work plus unresolved persistence races. Test both endpoints, capacity and concurrent writers. Accept the cascade explicitly?|
|B · Writer plus relation filter|Adds a shared selector or switch, conflicts with ADR-053 by default. Same writer controls as A.|More independent facts survive in some strata. g019 defeats a broad exemption. Existing associations change meaning.|High compatibility cost across hosts, versions and replicas. Test legacy graphs and coexisting modes. Which relation set and migration are authorized?|
|C · Separate association and required support|Conceptually fits ADR-020. Existing refs cannot encode sufficient alternatives or joint proof. A durable dependency contract would need provenance, permissions and migration.|Navigation could remain independent. Autonomy depends on trustworthy authoring of necessary premises.|Highest complexity. Concurrent graph and evidence updates would need consistency. Test copies, circular support, alternatives and old data. Who supplies sufficient justifications? Defer.|
|D · Keep lifecycle, optional caller review|Compose fetch, recorded dependencies and returned IDs. A separate preview would need a shared read-only selector and filtered incoming results.|Caller reopens sources. Context cannot enumerate all incoming links. An after-the-fact review cannot prevent retirement.|Caller-only work is additive. Preview adds authorization, stale-result and race costs. Test no mutation, scope parity and recomputation. Is preflight needed?|
|E · Keep host-only authorship|Use existing Go hosts, trusted ingestion, explicit context and source retrieval. No extra permissions or writes.|A Native agent can consume existing associations and maintain its own inventory. It cannot add an edge independently.|Lowest cost. Existing behavior and storage risks remain. Characterize direction and recovery. Is remote authoring in scope at all?|

**Stage E → conditional A.** Retain E during alignment. If maintainers accept the lifecycle cost and write boundary, evaluate A alone. If they require association-only semantics first, stop and settle that as an independent design. A caller can explore D without a new API. Keep any preview separate and recompute on apply. Keep B and C outside the writer proposal.

## Proposed contract

**Concept only, pending alignment.** A single Native `link_memory` operation and a typed Go SDK method, provisionally `Client.LinkMemory(ctx, request)`, would address existing exact IDs. No new kind, relation, reverse write, dependency flag, confidence default or inference. The proposed tool description should tell callers that the source can become stale when a full writer refutes the target.

### Payload choices

Prefer a flat request matching existing MCP argument style. A typed SDK input would carry both IDs, the relation and an explicit weight, including zero. An alternative nests the existing SDK `Link` under a source ID, simplifying reuse but mixing wire naming styles and inviting unreviewed evidence fields. Adding a list to `Write` would blur creation, dedup and destructive replacement. Reject that option.

```json
{
  "source_id": "obs42",
  "target_id": "rule88",
  "relation": "correlates_with",
  "weight": 0.8
}
```

Illustrative decoded tool result, with success limited to what the operation actually knows.

```json
{
  "source_id": "obs42",
  "target_id": "rule88",
  "relation": "correlates_with",
  "weight": 0.8,
  "outcome": "created",
  "acknowledgement": "in_memory"
}
```

- Proposed outcomes are `created` and `unchanged`. A bare boolean loses replay information. Returning a whole source item adds unrelated content and potential metadata exposure. Neither success promises disk state or restart survival.
- Proposed refusals follow [SDK ToolError and IsNotFound](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/client.go#L118-L169). For example, `{"error":"not found"}` covers hidden or missing endpoints. Only after authorization distinguish invalid input, conflicting metadata or capacity. An alternative typed result for conflicts would need an agreed client convention. Keep transport or decode failures separate. Never infer success from an unknown tool or empty outcome.
- The richer alternative accepts `"evidence_refs":["event:maintenance-window"]` on the **link only**. References can themselves disclose private IDs. Prefer the four-field slice until reference visibility, syntax, ordering and comparison are agreed. Reject unsupported evidence input explicitly. Never drop existing evidence or translate it into cell citations. Existing edges with nonempty refs cannot equal a request without them.

### Guardrail provenance

**I** existing invariant or surface, **M** explicit [maintainer request](https://github.com/triageagent-dev/x-ray/issues/208#issuecomment-8075001322), **S** security requirement, **F** recorded failure or boundary observation, **P** proposed choice requiring agreement. An existing upsert or library rule is identified separately from its proposed application to a new tool.

|Boundary|Source|Decision under consideration|
|---|---|---|
|Tool authority|I [scope dispatch](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L684-L717), S, P|Classify as write explicitly. Use existing full `xray:memory.write` for the first slice, outside member write-own. Reject read-only, bound and unauthenticated callers before lookup. No new scope.|
|IDs and existence|I [exact lookup](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L531-L548), M, S, F [F probe](link25.log), P|Require two nonblank exact IDs. No case folding, prefix, title, subject, implicit creation or trimming into another identity. Require both in the served store at mutation. Apply visibility before returning any distinguishing metadata.|
|Ownership and visibility|I [owner checks](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L530-L546), M, S, P|Require write authority on source and visibility of target. Restrict initial design to shared public endpoints. Exclude private endpoints even when owned, and exclude configuration. A future private path would need an authenticated owner, same-owner and cross-scope analysis and read filtering. No borrowed subject or implicit admin access to private data.|
|Origin, kind and active state|I [writing rules](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/spec.md#L99-L107) and [activity](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/item.go#L76-L84), F, P|Propose a Native-writable derived source only. No edits to observed, verified, human or server-managed sources. A visible active protected target may be referenced without editing it. Reject stale, superseded or elapsed endpoints. Preserve origin, content, deadline, scope and lineage. Resolve user-authored versus model-authored edge attribution first.|
|Relation and self|I [validator](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L675-L695)|Only the six exact values. Reject self-links, unknown labels and empty destinations. Never normalize a host label into a model value.|
|Weight|I [documented range](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/api/v1/memorycell_types.go#L13-L20), M, F, P|Require finite numeric [0,1], checking before narrowing to float32. No clamping or omitted weight. Reject nonfinite SDK input before encoding. Compare replay at the stored precision. A zero score need not hide a traversed item.|
|Replay and conflict|I [pair identity](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L716-L745), S, P|After access checks, a single identical stored pair yields unchanged, without timestamps, signals or persistence writes. A changed weight, different refs or ambiguous repeated keys yields conflict. Distinct relations may coexist under the existing key if capacity permits. Never claim ownership of the old edge.|
|Capacity and host protection|I [12-link cap](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L1477-L1481), M, S, P|Count all stored entries, including host edges. Check exact replay first. Reject growth at or above capacity, even when the candidate is stronger. No eviction or rewriting. `LinksSet` is transient and neither label nor weight proves authorship.|
|Link evidence and later visibility|I [read projection](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memview.go#L98-L110), S, P|Defer new edge refs. Decide what a public source may expose if a target becomes private or is deleted. Consider fetch and list metadata as well as context. Do not silently scrub historical host links.|
|Concurrency and acknowledgement|I [async handoff](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L414-L425), F [002-B](../../../experiments/002b-guarded-evidence-enrichment/CONTRIBUTION-DECISION.md), P|Validate mutable conditions and insert atomically within one engine. Separate serving, persistence, watch convergence and restart. No new token, CAS or durable success contract assumed.|

### Compatibility and failure boundaries

**Why a thin wrapper is unsafe.** Two requests can both observe room for one edge. A later `AddLink` under its own lock can evict a host edge, or a same-key call can overwrite metadata. Check and insert on one protected snapshot using shared validation and copy-on-write conventions. Leave existing [replacement and eviction tests](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store_test.go#L477-L528) valid. Do not hold an engine lock during network I/O. A handler check followed by independent `Get` and `AddLink` calls cannot enforce this contract.

**Where a local lock ends.** [Refute selects hits before separate Expire calls](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L904-L922). [Ordinary edits](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L537-L559) can carry a prior snapshot into [Upsert](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory.go#L583-L589). A target may be selected for retirement while still active. A later persist of an older non-nil slice can lose a new edge, remove host metadata or restore stale cell fields. A missing CR can enter the create path. These are source-based risks for the proposed operation, without a measured Native link race. A local insertion check cannot promise serial order with lifecycle operations, queue writes or other replicas.

**Prior negative evidence.** In [002-B reporting waves](../../../experiments/002b-guarded-evidence-enrichment/results/reporting.json), arm C, `retry=false`, ordinary reads differed from storage in 18 + 20 + 20 + 19 = 77 of 80 rounds within the bounded check. [Original boundary results](../../../experiments/002b-guarded-evidence-enrichment/results/original.json) show 10/10 losses after releasing a delayed legacy writer. [Results and restart context](../../../experiments/002b-guarded-evidence-enrichment/RESULTS.md) concern evidence edits. They demonstrate why a successful guarded write and an ordinary read can disagree. They do not measure link loss. Preserve the NO-GO on `5a5057e` and the pause on OSS-024/030.

**Proposed operating boundary.** On creation, hand the changed source view to the normal persistence path when configured. Return the served-copy outcome only. Read back the source via ordinary fetch and check direction via context. After a lost reply, recheck current endpoints and payload before any replay. An identical read cannot prove a previous background write succeeded. Verify persisted snapshots and restart separately in any future approved qualification. Do not bypass the served copy with a new storage read. If maintainers require durable, cross-writer protection or guaranteed recovery and the existing path cannot provide it, block the writer. A weaker acknowledgement does not excuse host data loss.

## Future acceptance

Proposed gates for a separately approved implementation. No row has run for this interface. Reuse [store characterizations](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store_test.go#L477-L545), [cascade tests](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store_test.go#L594-L625), [member tests](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpmember_test.go#L469-L499) and [CR comparisons](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/cellsync_test.go#L450-L492) as baselines.

|Surface|Evidence required to proceed|
|---|---|
|Tool and SDK|Discover a distinct write tool. Confirm wire and typed outcomes agree, required zero weight survives, malformed or unsupported fields fail, tool errors stay separate from network failures, old servers fail explicitly and existing clients retain their behavior.|
|Access|Compare full, bound, read-only and absent credentials. Cover owned and foreign private endpoints in both positions, mixed scopes, hidden versus absent, forged subject, protected source versus protected target and configuration. No unauthorized mutation or identifier disclosure.|
|Validation|Exercise six relations, host-only strings, self, exact ID mismatch, missing source and target, both retired forms and elapsed deadline. Test zero, one, fractional, missing, negative, above one and nonfinite inputs at the appropriate boundary.|
|Integrity|Identical replay leaves bytes and timestamps unchanged. Changed metadata or duplicate stored keys cannot replace. Test a second relation, 11→12, full, overfull, equal weights, stronger candidate, host labels inside and outside the enum and link refs. Verify unrelated cell fields intact.|
|Read paths|Check exact link and evidence readback, forward and reverse context, weights, cycles, parallel edges, private or retired intermediates and later scope changes. Compare default search with explicitly enabled expansion. No assumption of rank improvement.|
|Lifecycle|Refute each end independently. Include reversed, mutual, unlinked, bare and prefixed citations, edge-only evidence, second hop, independent correction, cycle repeat and protected origins. Preserve member no-cascade, audit, expiry and supersession. Confirm no automatic reverse or retargeting.|
|Interleavings|Force identical and conflicting races, last-slot competition, unrelated insertions, concurrent host refresh, edit, target retirement, deletion, expiry and scope flip. Check engine, ordinary reads and CR. Test multiple replicas if claimed. Reject silent overwrite, resurrection and unauthorized edges.|
|Persistence|Observe acknowledgement, delayed or failed persistence, conflicting updates, response loss and retry, mirror convergence and fresh-server reload independently. Verify no unintended mutation on refusal and no false durable success. State unsupported backend guarantees explicitly.|
|Compatibility|Keep legacy AddLink, ingestion, older tool shapes, member access and default cascade unchanged. A lifecycle change would separately require new matched negative controls, independent adjudication and the original change gate.|

## Agent use

[Issue #208](https://github.com/triageagent-dev/x-ray/issues/208) motivates the timeout and maintenance-window example. In [001's separate graph traces](../../../experiments/001-native-memory-quality/results/graph/graph_results.jsonl), direct search returned two chain items and context from a known anchor returned all three in each of three repeats. Different inputs and a supplied anchor limit inference. [001's Q10 gap](../../../experiments/001-native-memory-quality/RESULTS.md) remains a different case. Neither establishes fewer repeated conclusions.

|Failure|What the caller should inspect|Potential contribution of a link|
|---|---|---|
|Knowledge absent|Is there a prior warranted pattern at all?|None until a record exists.|
|Exists but missed|Were the right anchor and direction reachable within the budget?|A traversable association can expose a missed neighbor. No help if the anchor is missed too.|
|Retrieved but unused|Did the decision actually cite and apply the prior condition?|A link can supply context. Application requires a caller decision.|
|Incorrect reuse|Do time, configuration and scope match?|Additional context can expose disqualifying facts or encourage a false analogy.|
|Evidence genuinely changed|Which earlier premise fails and what is still supported?|An association can point to the old claim. Reopen evidence before correction or supersession.|
|Redundant proposal|Does the proposal add warranted information beyond the existing claim?|Navigation enables comparison. Existing [consolidation](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L469-L479) helps inspect similarity. Neither establishes semantic identity.|
|Original source skipped|Was the cited source actually fetched and checked?|An ID can guide fetch. Edge presence, retrieval and source verification are distinct.|

**OSS-025 hypothesis only.** Freeze fictional timeout episodes with unchanged patterns, misleading lookalikes, genuine changes, competing causes and missing sources. Prelabel applicable prior IDs, acceptable applications, novelty, supporting sources, valid edges and post-withdrawal status independently. Compare matched fresh copies with the same queries, anchor-selection rule, task, model, tool budget, timing boundary and counterbalanced order. Vary only the intended access or authoring condition.

1. Native search alone.
2. Same search plus explicit context, without the test edge.
3. Same search and context with pre-existing typed edges.
4. Only after approved Native writing and separate research authorization, allow model-created links during an earlier episode and score reuse on a later one. Include missed writes and bad edges. Do not supply the answer as an anchor.

Log relevant prior retrieved and correctly applied per applicable episode, plus application conditional on retrieval. Score correct novelty judgments over all labeled episodes, redundant proposals per unchanged case, missed changes per novel case and incorrect reuse per reuse attempt. Measure supported relation precision over authored edges, false retirement over supported claims, invalid retention over unsupported claims and source reopening over required evidence checks. Report attempted and successful calls, cost, latency and unresolved reviews by arm. Pair by fact family and keep repeats separate. Fewer proposals with more missed changes would undermine the hypothesis. If retrieval improves without correct application, examine caller reasoning first. No evaluation executed or EGO acceptance claimed.

## Internal alignment brief

### Contribution decision and overlap

|Classification|Decision|
|---|---|
|VERIFIED EXISTING CAPABILITY|Model-edge validation and Go store mutation, trusted ingestion, readback, context and lifecycle already exist.|
|CONFIRMED FUNCTIONAL GAP|The reviewed Native MCP and typed client lack a dedicated edge write. The gap is real. Upstream demand and host scope remain open.|
|DOCUMENTED CURRENT BEHAVIOR|Any incoming link can retire an active derived source under full refutation. Preserve the worked example, direction and member exception.|
|REPRODUCED OBSERVATION|Offline reconstruction matched 004 and identified both unnecessary retirements and unsupported survivors under its labels. No runtime reproduction claimed here.|
|DESIGN HYPOTHESIS|Create-only authorship could help callers capture useful paths. Better retrieval, less repetition and safe remote mutation remain unproven.|
|MAINTAINER ALIGNMENT REQUIRED|CONDITIONAL GO for a future `link_memory` prototype (design A) only after agreement on scope, lifecycle, access, metadata safety and acknowledgement, plus separate owner authorization.|
|NO-GO|No default relation switch, blind AddLink wrapper, bulk setter, inferred proof model, mandatory reciprocal edges, automatic review loop or revival of the rejected evidence prototype.|
|DEFERRED|Optional lifecycle policy, impact preview, private writes, evidence attachment, edit/delete operations and OSS-025 evaluation.|

Read-only GitHub searches on the review date covered open items and all-state keywords `ThoughtLink(s)`, `AddLink`, `link_memory`, `refute_memory`, typed links, refutation, cascade, `get_memory_context` and memory titles. [#208](https://github.com/triageagent-dev/x-ray/issues/208) is the existing OSS-018 discussion. [#119](https://github.com/triageagent-dev/x-ray/issues/119) and [#120](https://github.com/triageagent-dev/x-ray/pull/120) concern voice traversal, [#16](https://github.com/triageagent-dev/x-ray/pull/16) the Go library and [#78](https://github.com/triageagent-dev/x-ray/pull/78) member access. [#130](https://github.com/triageagent-dev/x-ray/issues/130) addresses reranking. [#205](https://github.com/triageagent-dev/x-ray/pull/205) and [#217](https://github.com/triageagent-dev/x-ray/pull/217) concern note storage or shard writes. [#207](https://github.com/triageagent-dev/x-ray/pull/207) closed the separate OSS-028 expiry correction. No equivalent writer PR found in this limited search. No new OSS opportunity or second issue. Keep OSS-025 separate and OSS-024/030 paused.

### Questions to resolve before any prototype

1. Should writing stay host-only? If remote writing fits, can callers knowingly accept that the new edge creates an incoming retirement path? If not, what compatibility decision must precede a writer?
2. Which relations, if any, are purely navigational for lifecycle purposes? How should legacy associations and direct citations behave? What counterexamples would justify changing ADR-053?
3. Is full-write, public-only, derived-source access sufficient? Which author credentials and target origins are valid? How should link metadata and later privacy changes be handled?
4. Are create-only pair identity, unchanged replay, conflicts and no eviction acceptable, including mixed host sets? Is edge evidence essential initially?
5. What must success mean across in-memory, CR, competing writers, restart and replicas? Which races must abort? Would caller-side review suffice without an impact API?

**Falsifiers and stop conditions.** Stay with E if hosts already satisfy the need, the proposed source restriction excludes real authors, maintainers reject the cascade side effect, or protection against host loss, stale resurrection and disclosure cannot be demonstrated within the agreed boundary. If no matched benefit appears, drop the cognitive rationale independently. Preserve the [004 example and characterization recommendation](../../../experiments/004-relation-aware-memory-refutation/CONTRIBUTION-DECISION.md) in either case.

**Exact next action.** The owner reviews these five questions against the existing #208 reply and decides whether to authorize a follow-up in that thread. No message prepared for posting, no contact and no implementation. Recheck the thread and pins before any separately approved work.
