# What the result means

## Observations and interpretation

**RQ1–2.** A derived note pointing at the refuted cell is treated like a direct citation for retirement. The engine also preserves a stale record for inspection. [ADR-053 and the MCP handler](ARCHITECTURE.md) make the operational choice explicit. This answers whether links participate. They give no basis for calling every neighbor logically dependent. The [105 false retirements](RESULTS.md) are losses under a particular utility criterion. No contract violation was observed.

**RQ3–4.** In the symmetric S11 pairs, reversing the stored edge changed the outcome while the facts stayed fixed. Extra evidence did not veto retirement. S15 makes a further distinction. A ref on an edge supports the association. Listing A there did not trigger retirement of B when the edge pointed to C. The destination and the evidence for that destination have different roles.

**RQ5.** None of the six enum values alone proves that the source claim requires the truth of the destination. An independently measured effect can outlive a proposed cause. A prediction inferred only from that cause loses its warrant. A relation about two events may itself need review even if one event is certain. These are semantic judgments. The measured model retained stored edge metadata and offered no separate edge validity verdict.

**RQ6.** The [policy comparison](POLICY-COMPARISON.md) supports the first three predictions and the risk behind H4. The recursive heuristic improves pooled totals yet fails on new cases. H5 holds only in the narrow sense that the review arm makes fewer automatic mistakes at lower coverage. This experiment cannot value an hour of reviewer effort or infer the accuracy of a future reviewer.

## Proposed workflow for RQ7–8

1. The caller records the withdrawn proposition, applicable time and contrary source. Read the original and known candidate IDs. Preserve the source reference, claim text and prior scope for audit.
2. Separate references needed to support a claim from navigational links. Revisit downstream dependents. Check whether remaining sources are firsthand, applicable and independently sufficient, jointly necessary, or copies. Ask for review when a source covers only part of the assertion, a provenance path is incomplete, or the alternatives remain open.
3. Use the store's authorized operation for the target. Read its returned cascade and fetch affected IDs. This is an after-the-fact inventory. Following outgoing context from A alone cannot enumerate incoming citations. Keep unresolved decisions outside trusted answers. Stop when each known affected claim has a recorded decision or review owner.
4. When entitled to write, publish a checked successor with explicit provenance. Do not blindly flip a historical record active. Re-run the relevant query, verify what an agent can actually retrieve and record any unresolved gap.

The stock SDK can fetch, search, explore outgoing links, refute, expire and supersede. Those calls ran here. A full reverse impact scan, trusted review queue, complete proof representation, automatic independent verification and Native typed-link authoring were unavailable as dedicated primitives in the reviewed surface. A caller can maintain a dependency inventory and review state. No autonomous loop was executed.

## RQ9 and next hypothesis

[Clarify the current behavior first](CONTRIBUTION-DECISION.md). A future test could compare explicit sets of alternative justifications, each with required inputs, against these same cases. Add provenance roots, effective time, evidence scope and a recorded check result. Include conflicting witnesses, missing sources and circular derivations. That would be an information-enriched experiment. No result here establishes how reliably an agent can supply those fields.

## Supplemental contract check

After scoring, six selected unmodified upstream tests passed ([log](verification/contract-tests.txt)). The [adapter test](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory_provenance_test.go#L48-L84) seeds a link named causes directly. That spelling lies outside the AddLink vocabulary. It tests retirement of a preexisting link, without establishing that AddLink would admit it. This is one concrete reason to test the six supported labels through validation. The [handler test](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/memory_provenance_test.go#L274-L297) exercises a cell citation. The [member test](https://github.com/triageagent-dev/x-ray/blob/cd5df3b178e24072ab28e3f93d65213ed31087e4/internal/xray/mcpmember_test.go#L469-L499) distinguishes member and admin reach in a test rig. These checks are separate from the 1,620 experimental calls.
