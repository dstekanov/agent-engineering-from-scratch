# NO-GO · do not submit 5a5057e

The need survives at v2.22.2. A guarded inner operation protects competing guarded writers. It does not resolve an already acknowledged legacy edit, and the cache can retain a value that lost at storage. A deadline can pass between validation and commit. These findings outweigh successful focused tests and the small public API diff.

1. Submit nothing now. Keep OSS-024 and OSS-030 together. Review a documentation and test-only change first.
2. Define the writer boundary. Either enforce participation per object or version queued mutations from the moment they are derived. Resolve failed pending generations and restore coherent reads. Preserve deliberate replacement, never automatically union evidence into a correction.
3. Start with non-expiring eligible cells unless maintainers explicitly accept weaker deadline semantics. Resolve ADR-071's served-copy rule with an explicit conditional storage capability or accepted exception. Add machine-readable outcomes and audit coverage.
4. Rerun mixed writers before and after version selection, delayed expiry, restart and two-replica races against any new pin. Require evidence of the revised guarantees before proposing a public interface.

There is enough value for regression coverage. The data do not justify supporting an extra public tool across backends today. No change was applied to the candidate, and no upstream action is authorized by this record.

## Decision after reporting replication · 2026-12-23

**NO-GO for 5a5057e as a PR. Yes to presenting the measured problem and the narrow design for discussion after owner approval.** The protected storage operation is useful. The [replication](RESULTS.md) adds evidence that even ordinary SDK creation followed only by guarded enrichment can leave ordinary readers behind the authoritative result. This happened at 77/80 single-wave final checks. It is a bounded read discrepancy. Do not describe it as permanent loss. The full inventory differences in four legacy pairs also preclude an unconditional compatibility claim.

**Confirmed** — stale rejection, valid recovery, correction preservation, ordered no-ops, graceful restart and the mixed-writer counterexample. **Source observations** — one optional read parameter, one new tool, one optional result field and SDK helpers. The authoritative path uses a second read mechanism and bypasses the ordinary write path. **Judgment** — the evidence-only payload is minimal for this use case. A separate public tool still imposes duplicated validation, backend contracts, feature negotiation and operational support. Resolve ADR-071 and the pending-write policy before choosing this API or a general exact-ID guard. **Unknown** — production incidence, root cause of the mirror mismatch, availability under sustained contention and external client compatibility.

### Evidence required before a PR

1. Add a regression using Native creation and immediately guarded addition. Trace watch delivery, pending state and ordinary fetch through quiescence. Verify the intended visibility contract after failed and successful persistence. Resolve ancillary-note persistence with explicit source barriers.
2. Specify how legacy intent can coexist with the guarded path. Exercise both orderings around version selection, including in-flight corrections. Prove a revised implementation meets its stated scope. Specify expiry and ambiguous acknowledgements.
3. Agree on a storage capability, full-write authorization, older-client fallback and observable errors. Verify supported backends, the pinned integration suite and races again. Avoid promising compatibility with an older server that ignores the optional flag.
4. Keep four separate follow-ups. Deployed multi-replica rollout and failover need a deployment test. Background indexing needs realistic sustained churn. Mixed writers need end-to-end queue and recovery tests in addition to the current counterexample. Broader performance needs controlled load, resource profiling and tail latency under contention.

The next contribution should be a local regression and design note covering the two forms of disagreement. Upstream outreach and submission remain separate owner decisions.
