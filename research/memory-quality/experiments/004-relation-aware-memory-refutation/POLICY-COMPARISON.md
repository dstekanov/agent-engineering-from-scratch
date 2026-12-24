# Same labels, five policies

A comes from the observed post-state. B–E are [offline rules](policies/decide.py) over the same graph metadata, pre-intervention statuses and withdrawn ID. No simulated ranking or persistence. They receive no oracle fields, scenario identity or enriched evidence. All preserve protected origins.

- **B** retires immediate cell citations only.
- **C** adds incoming causal-family links (triggers, caused_by, explains). This intentionally conservative approximation treats causal descriptions as a reason to distrust a neighbor. The [schema](ARCHITECTURE.md) does not guarantee such dependence. It also conflates directions.
- **D** follows explicit dependence recursively. One remaining route to a terminal source suffices. It can follow a copy to its failed source even when the source document itself stays available for audit. This approximation resembles alternative justifications, without representing conjunction.
- **E** adds holds for surviving mixed support, link neighbors in either direction and their derived dependents. A hold suspends trust and costs one review. No review is resolved here.

|Arm|Supported kept|False retirements|Invalid active|Precision|Recall|Encoded dependency recall|Contradiction stratum kept|
|---|---:|---:|---:|---:|---:|---:|---:|
|A measured|140/245|105/245|70/155|85/205|85/155|75/125|5/15|
|B simulated|225/245|20/245|80/155|75/105|75/155|75/125|15/15|
|C simulated|210/245|35/245|75/155|80/125|80/155|75/125|15/15|
|D simulated|245/245|0/245|50/155|105/105|105/155|105/125|15/15|
|E simulated|80/245|0/245|25/155|105/105|105/155|105/125|5/15|

|Arm|Automatic coverage|Errors among automatic decisions|Reviews = unresolved|Three-class correct|Retirements / graphs|Max step retired|
|---|---:|---:|---:|---:|---:|---:|
|A measured|415/415|190/415|0/415|225/415|205/265|1|
|B simulated|415/415|115/415|0/415|300/415|105/265|1|
|C simulated|415/415|125/415|0/415|290/415|125/265|1|
|D simulated|415/415|65/415|0/415|350/415|105/265|5|
|E simulated|210/415|25/210|205/415|200/415|105/265|5|

Every [matrix and slice](results/metrics.json) uses row and column order K, T, U. Go, Native and CR readback are separate measured entries for A. See [individual decisions](results/decisions.json) and [receipt](verification/receipt.json).

**D gives the best fully automatic trade-off here.** It fixes 35 missed chain retirements but introduces 15 new unsupported exposures, five each in S04, S07 and S10. It also promotes all 15 unsettled claims. Its zero false retirements depend on the fixture structure. Of 50 unsupported survivors, 15 are protected origin cases, 10 lack cell evidence in S15, 20 lack explicit derivation in S04 and S07–09 and five require joint evidence. The reduction from 70 to 50 conceals new failure modes.

**E minimizes invalid retention** while withholding 165 valid, 25 invalid and 15 genuinely ambiguous claims. Automatic accuracy reaches 185/210, with almost half the workload deferred. Always deferring would achieve just 15/415 strict matches and zero automatic coverage. E fails the coverage gate.

**Sensitivity.** The first graph per domain/fact family contributes 135 evaluated claims in 120 graphs. A preserves 35/70 and D 70/70. Both retain 5/50 unsupported claims, with different failures. D's pooled advantage on invalid retention depends on the depth and variant mix. None passes the [change gate](ACCEPTANCE-CRITERIA.md).
