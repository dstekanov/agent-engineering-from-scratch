# Native link authoring and refutation preview · 2026-12-25

## OSS-018 decision

Prototype a narrow link_memory in the fork. Upstream fit remains open. No API was implemented or proposed upstream in this review.

[ThoughtLink](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/api/v1/memorycell_types.go#L7-L20) defines model confidence. [AddLink](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/memstore/store.go#L675-L752) and its [model-authored boundary](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/memstore/store.go#L1457-L1481) date to [3286842](https://github.com/triageagent-dev/x-ray/commit/3286842716519a4342f984b97eb0cef7999424e7). [ADR-062](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/docs/adr/062-memory-engine-as-a-library.md) makes the engine reusable by hosts. [ADR-020](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/docs/adr/020-associative-memory-architecture.md#L7-L10) delegates model work. Neither establishes permission for arbitrary remote writes. [Native tools](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/internal/xray/mcpserver.go#L631) and [SDK Write](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/xray/memory.go#L199-L229) lack a typed edge setter. Main history search for link_memory found no prior implementation. Keyword review of issues and PRs for ThoughtLink(s), AddLink, link_memory, typed links, refute_memory, refutation and dry run found no equivalent or explicit rejection. [119](https://github.com/triageagent-dev/x-ray/issues/119) and [120](https://github.com/triageagent-dev/x-ray/pull/120) address voice reads. [16](https://github.com/triageagent-dev/x-ray/pull/16) exports the engine. No inference about private maintainer intent.

### Exploratory observation

[Probe](link25_test.go) and [test stdout](link25.log) from X-Ray 9f33dc2262a1eccae8ca44a32b989e6b5886d95f, Go 1.27.5. Three deterministic fresh-store runs. A repeated correlates_with edge stayed a single pair. Context returned one neighbor forward and zero reverse. Refuting the pattern cascaded to the derived observation. Separate AddLink calls accepted a missing target, an expired target and weight 1.2 in 3/3 each. This characterizes the low-level API only. Reproduce from the pinned checkout with PROBE_DIR set to this directory's absolute path.

```sh
overlay=$(mktemp)
printf '{"Replace":{"%s/pkg/memstore/link25_test.go":"%s/link25_test.go"}}' "$PWD" "$PROBE_DIR" > "$overlay"
go test -overlay "$overlay" ./pkg/memstore -run '^TestLinkBoundaryProbe$' -count=3 -v
rm "$overlay"
```

### Fork scope

Use full write scope, active public exact endpoints, writable derived source and validated relation and finite weight in [0,1]. Reuse engine logic under lock. Distinguish repeated identical payload from conflicting metadata. Do not silently replace evidence or evict host links at capacity. Expose an explicit outcome via SDK. Check ordinary fetch, context, normal persistence and restart, plus the impact of refuting either endpoint. Do not expose bulk replacement. Link creation changes one-hop lifecycle behavior per [ADR-053](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/docs/adr/053-graduate-to-v1-and-align-with-core.md#L42-L46). A separate optional preview on refute_memory could reuse selection without mutation or persistence, respect bound-member no-cascade and filter results by visibility. Preserve the existing mutation default. Recompute on actual application. Defer the public preview until a caller needs it.

### OSS-025

[Spot notes](https://github.com/triageagent-dev/spot/blob/f674d4909baa6205b2f3bfea1e506f7964214160/loop-spot/prompts/instruction.md#L384-L398) already prescribe searching before rewriting. [Core](https://triageagent.dev/triage/spec.html) describes near-duplicate merging and grouping patterns by cause. X-Ray context follows outgoing links. Ordinary [link expansion](https://github.com/triageagent-dev/x-ray/blob/9f33dc2262a1eccae8ca44a32b989e6b5886d95f/pkg/memstore/searcher.go#L648) is optional. No model run or private Core source review. A link alone cannot establish that a caller retrieved and applied prior knowledge.

First distinguish retrieval, use and repetition on matched fictional observations with unchanged, genuinely new and contradictory evidence. Compare search alone vs explicit context with and without an existing edge. Measure prior pattern returned, prior pattern used, redundant proposals, missed novelty and incorrect reuse. If the relevant pattern already reaches the model, investigate the decision to repeat before expanding retrieval.
