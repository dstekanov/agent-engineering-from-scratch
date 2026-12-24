# Contribution decision · preserve the default

**GO for a small documentation example for owner consideration. NO-GO for changing behavior.** The measured implementation matches the documented [one-hop rule](ARCHITECTURE.md). The [best automatic simulation](POLICY-COMPARISON.md) introduces 15 new invalid exposures. No submission or outreach.

|Rank|Candidate and evidence|User impact and fit|Scope, compatibility and cost|Uncertainty and next action|
|---|---|---|---|---|
|1|C1 · Clarify semantics. ADR-053 already names links. S03 and S11 expose direction and audit history.|Agents can anticipate stale corrections and plan rechecks. Fits the existing contract.|One worked spec example, no API changes, low cost.|Intent beyond conservative eligibility is unknown. Offer the example below only with separate approval.|
|2|C2 · Characterization tests. Existing store coverage includes explains. Incoming contradiction, correlation and temporal controls all retired.|Protects documented behavior while exposing its cost to reviewers.|Table-driven store cases plus a reversed control. Compatible, low cost.|Avoid locking in a semantic preference. Tie assertions to current eligibility.|
|3|C7 · Evaluation suite. Existing examples test operations. Here 415 decisions expose opposite risks.|Gives policy authors a repeatable trade-off test.|Keep full suite here. A small portable fixture subset is additive, moderate upkeep.|No production weights or independent panel. Seek external validation only if authorized.|
|4|C8 · Agent re-evaluation. Stock returns cascade IDs. E held 205/415.|Caller could verify surviving evidence before republishing. Fits ADR-020 and existing reflection concepts.|Caller inventory, review owner, expiry and recheck. Opt-in, high ongoing review cost.|No agent-quality evidence. Test a bounded manual workflow first.|
|5|C5 · Report-only impact. Current refute returns effects after mutation. S11 shows why outgoing exploration misses incoming edges.|A preview could warn about a valid neighbor. Consolidation already has a report mode but different semantics.|Consider a Go helper before any new MCP surface. Additive but requires visibility checks and freshness semantics. Moderate cost.|No demand or race guarantees measured. Prototype a caller-side inventory first.|
|6|C4 · Evidence-aware lifecycle. D retained 50 invalid claims, including 15 new exposures.|Would spare backed claims and propagate real losses, but guesses disjunction.|Represent support groups and provenance, version semantics, preserve legacy behavior. High migration and maintenance cost.|S10 defeats flat lists. Research explicit justification sets separately.|
|7|C6 · Native link writer. AddLink and administrative CRs exist. SDK Write lacks arbitrary edges.|Useful for authoring, also creates new retirement paths.|Would require ownership, destination visibility, cap, update and audit rules. Additive interface, high security and maintenance burden.|No user demand established by fixture loading. Defer.|
|8|C3 · Relation switch. C lost 35 valid claims and kept 75 invalid.|A global mapping misclassifies effects, guesses and explanations.|Change to a shared library with multiple hosts. Defaults would break callers. Opt-in still adds policy upkeep.|Identical enums admit different truth labels. Reject a relation-only default.|

Doing nothing is defensible given the existing spec. The marginal value of C1 is showing **direction, consequence and recovery together** with no new behavior or maintenance mechanism.

## Suggested example

Suppose a derived correction B cites a schedule C and has a contradicts link to A. A full-access refutation of A also marks B stale, even though C remains active. The reverse link alone would not retire B. Fetch B and C by ID, check the schedule and publish a verified correction if appropriate. A bound member can refute only an owned private target without cascading to neighbors.
