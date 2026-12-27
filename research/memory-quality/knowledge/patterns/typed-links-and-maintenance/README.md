# Typed links and autonomous memory maintenance

**[OSS-018C design review](oss-018c-design-review.md) · 2026-12-27.** Keep the one-hop default. A separate create-only Native writer requires alignment on lifecycle effects, scope, host-edge safety and persistence before any prototype. [Internal questions](oss-018c-design-review.md#internal-alignment-brief) · [Issue #208](https://github.com/triageagent-dev/x-ray/issues/208) · [Experiment 004](../../../experiments/004-relation-aware-memory-refutation/README.md) · [December 25 fork review](fork-review.md). OSS-025 remains unmeasured.

## Evaluation follow-up

[Experiment 005](../../../experiments/005-ego-online-evaluation/README.md) checks the evidence available to EGO when judging a maintenance operation. Late tool results can change evaluator input while an older score remains visible. [Autonomous evaluation boundaries](../../../experiments/005-ego-online-evaluation/DECISION.md#independent-evaluation-of-autonomous-memory-maintenance) preserve independent read-back and distinguish execution evidence from model claims. OSS-025 learning effects remain open.

[Experiment 006](../../../experiments/006-ego-golden-case-provenance/RESULTS.md#h6-and-s3--reference-truth-and-memory-maintenance) tests synthetic evidence preservation and directed linking. A lost source or unwanted reverse edge could enter a good case when read-back arrived late. Check the required postcondition independently before treating a trace as a reference. No memory service was exercised.

## Original discovery

2026-12-23. Initial discovery for OSS-018 and OSS-025. This is an exploratory source review and a Go store probe. No model or live MCP experiment ran. The probe followed source inspection. Its expectations were not independently preregistered.

## OSS-018 · What does a link mean when a claim is refuted?

X-Ray v2.22.2 exposes [typed links on reads](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L71-L75), [public context traversal](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L568-L573) and [Store.AddLink](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L699-L730). The [SDK Write](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/xray/memory.go#L199-L229) and [MCP upsert](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L310-L335) carry evidence references but expose no corresponding typed edge setter. [Issue 119](https://github.com/triageagent-dev/x-ray/issues/119) concerns voice traversal. A targeted issue and PR search for ThoughtLink(s), typed links, contradicts, refute and cascade found no equivalent proposal. This is a limited keyword search.

The [refutation rule](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store.go#L903-L938) checks the destination without inspecting the relation. The [existing test](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/pkg/memstore/store_test.go#L594-L625) covers an explains edge. [MCP dispatch](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L452-L461) uses RefuteOnly for bound members, so these store results cannot be generalized to every caller.

### Local observation

Each case creates a new in-memory store. A derived note says a report runs every half hour and cites a separate schedule note. Refute the old hourly claim. Only the link or extra evidence reference changes. All three repeats agreed.

| Connection from half-hour note to hourly claim | Half-hour note after refutation |
| --- | --- |
| None | active 3/3 |
| Extra direct evidence reference | stale 3/3 |
| triggers, caused_by, correlates_with, precedes, explains, contradicts | stale 3/3 for each relation |

The independent schedule remained active throughout. These are 24 deterministic cases. PASS indicates fixture and control success. It does not assert that every cascade is desirable. The tool explicitly describes link-based retirement. Treat this as a semantics question. Should an independently supported contradiction require revalidation when the claim it disputes is withdrawn? Retiring the counterclaim can remove useful knowledge. Retaining it automatically can also be wrong when it depends on the withdrawn source.

[Probe](oss018_test.go) and [output](link-results.log). To reproduce from an unmodified X-Ray checkout at `cd5df3b178e24072ab28e3f93d65213ed31087e4`, set PROBE_DIR to this directory's absolute path and run with Go 1.27.5.

```sh
overlay=$(mktemp)
printf '{"Replace":{"%s/pkg/memstore/oss018_test.go":"%s/oss018_test.go"}}' "$PWD" "$PROBE_DIR" > "$overlay"
go test -overlay "$overlay" ./pkg/memstore -run '^(TestRelationCascadeProbe|TestStore_RefuteCascadesOneHopToDerivedCitations)$' -count=3 -v
rm "$overlay"
```

## OSS-025 · Where does maintenance belong?

- [X-Ray ADR-020](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/adr/020-associative-memory-architecture.md#L7-L10) assigns consolidation to the caller. [consolidate_memory](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpserver.go#L469-L479) already reports or applies near-duplicate grouping.
- [AlwaysOn's seed prompt](https://github.com/triageagent-dev/alwayson/blob/62aaf8a03bf51bdeebd91e55744934779d35d4ca/docs/reflection-system-prompt.md#L1-L19) already covers inspection, replacement, expiry, rejection and verifiable facts. Its three-item limit covers adds and replacements. The seed is not evidence of any deployment's effective prompt.
- [Spot ADR-098](https://github.com/triageagent-dev/spot/blob/b3939f1aad6a1eb2c77a34be3533753387a49434/docs/adr/098-spot-on-tria-runtime.md#L63-L77) leaves machine policy in Core. Its [loop](https://github.com/triageagent-dev/spot/blob/b3939f1aad6a1eb2c77a34be3533753387a49434/internal/agent/loop.go#L115-L135) checks finish. A stop mechanism alone does not establish memory maintenance quality. Core implementation was unavailable for review.
- [EGO](https://github.com/triageagent-dev/ego/blob/fdbc73d32bfe246192941e6fba7fc374e4cdd0d1/docs/spec.md#L145-L165) already describes findings and improvement tracking. A dedicated evaluation of independent counterclaims remains an open question. Targeted searches for memory maintenance in Spot and EGO, reflection in AlwaysOn and consolidation in X-Ray did not establish an equivalent PR.

### Next decision

Prioritize a small shared regression fixture before proposing a new tool or loop. Freeze labels for a true dependent, an independently supported contradiction, a correlated observation, a reversed edge and an unlinked control. Compare existing public MCP refutation on preloaded cells and the store result. Measure mistaken retirement, invalid dependents retained, independent evidence visibility and agreement between endpoints. Keep policy and observed behavior separate. For maintenance, assess whether a caller can revisit the original evidence and propose the right disposition before applying a change. Record tool use, stop reason and unsupported actions. Do not infer model performance from scripted tests. If existing paths already satisfy the intended policy, propose only missing examples or coverage. No paid calls or upstream action.

## Separate documentation check · OSS-028

[Two-row correction](https://github.com/dstekanov/x-ray/commit/e8a2ef0d01dddb6a11f9afa4aa00e11c30732297) reconciles Kinds with [Retention](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/docs/spec.md#L511) and defaultTTLByKind. Searches of open PRs and all states for hypothesis, TTL, retention, expiry, default deadlines and docs titles found no duplicate. Related PR #16 describes the library. [Temporary Go test](oss028_test.go) confirmed the two fresh defaults with [output](ttl-focused.log). Use the overlay recipe with internal/xray/oss028_test.go mapped to oss028_test.go and run TestOSS028DefaultExpiry in ./internal/xray. make fmt, make lint and make test passed. The fork contains no test overlay. [Existing link checks](thoughtlinks.log) also passed.
