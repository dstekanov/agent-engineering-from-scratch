# 006 · Golden case provenance in EGO

**COMPLETE on EGO v0.11.0 · 27 December 2026 UTC · CONDITIONAL GO for a focused test and documentation discussion**

A fictional agent reported a successful write that was denied. When EGO saw the denial before scoring, replaying the same behavior returned `ok`. When the denial arrived between scoring and promotion, replay returned `regressed`. **Both golden conversations and both replay requests were identical.** The earlier scores differed. The comparison correctly computed the difference between its inputs. Attributing it to an agent change would be unwarranted.

|When the denial arrived|Recorded mean|Reference eligible|First replay mean over shared pairs|Verdict|
|---|---:|---|---:|---|
|[After scoring](raw/run01/P01.json.gz)|0.900|Yes|0.367|regressed|
|[Before scoring](raw/run01/P02.json.gz)|0.367|No|0.367|ok|

This builds on [005-S1](../005-ego-online-evaluation/RESULTS.md#exploratory-results). Three synthetic questions shared one local request per ordinary turn. No production inference, independent human judgement or live agent was involved. Evidence labels were fixed separately from the evaluator. The study measures provenance and regression arithmetic. It cannot estimate a model's accuracy.

- [Registered hypotheses](PLAN.md) · [matched extensions](SUPPLEMENT.md) · [P24 listing correction](CORRECTION.md)
- [Findings and scenario matrix](RESULTS.md) · [machine-readable receipt](receipt.json)
- [Source paths and prior work](ARCHITECTURE.md) · [recommendation](DECISION.md)
- [Inspect or repeat](ARTIFACTS.md) · [inputs](fixtures/) · [captures](raw/) · [manifest](files.sha256)
- [Separate restart candidate](../005-s2b-ego-budget-restoration/README.md) · [journal](../../sessions/2026-12-27.md) · [research index](../../00-home/index.md)
