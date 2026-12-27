# 005 · EGO evaluation coverage, evidence and score freshness

**Completed 27 December 2026 UTC · EGO v0.11.0 · CONDITIONAL GO for a narrow design discussion**

A synthetic model claimed it saved an item. The first evaluation saw the request to save it. The execution span arrived later and showed the write was denied. EGO reopened and completed the session, kept the earlier score and identified the same invocation. A separate server receiving all the same spans before evaluation sent the denial to its judge. [Compare both payloads](RESULTS.md#a-and-b--same-turn-different-evidence).

EGO records useful evidence about the selected turns. With five turns and a cap of two we could identify turns four and five from the run. A change to turn one left both requests identical. For the tested Jev metric, the exposed history could not establish which tool results each selected turn contained at evaluation time. This matters when using an earlier score to create a golden case.

- [Question, baseline and preregistration](PLAN.md) · [exploratory supplement](SUPPLEMENT.md)
- [Current architecture, implementation pins and prior work](ARCHITECTURE.md)
- [A–H, golden replay, restart and H1–H7](RESULTS.md) · [machine-readable comparisons](receipt.json)
- [Options, decision and autonomous memory evaluation](DECISION.md)
- [Reproduce and inspect evidence](ARTIFACTS.md) · [environment](environment.json) · [inputs](fixtures/) · [raw records](raw/) · [checksums](files.sha256)
- [Session journal](../../sessions/2026-12-27.md) · [memory quality index](../../00-home/index.md)

## Scope and open questions

The original December 23–24 Research 035/036 reports and artifacts were not identified. A later research discussion located during review describes 036 as discovery and the count guard as an open question. That retrospective supports the motivation only. The earlier [OSS-018C review](../../knowledge/patterns/typed-links-and-maintenance/oss-018c-design-review.md) and [Experiment 004](../004-relation-aware-memory-refutation/README.md) motivate checking whether independent evidence survives a decision. This is the next experiment in the existing register. No OSS opportunity number was assigned.

The evidence is limited to one release, plain sessions, synthetic OTLP/HTTP, one local Jev profile, short inputs, fixed ordering by distinct timestamps and one machine. Timing repeats and a clean rebuild test the harness and lifecycle. They cannot estimate frequency in production. The stub discriminates evidence mechanically. No deployed agent, real judge accuracy, actual durable memory, feedback loop, tenant isolation, late segment behavior, clock rollover, purging during a call or production spending limit was tested in this harness. Some have separate stock tests. No upstream modifications or outreach.

The decision turns on a policy question. Should a historical score be reused as the baseline for today's reconstructed evidence when the original input cannot be verified? Until resolved, retain the score as history and review applicability independently before relying on it.
