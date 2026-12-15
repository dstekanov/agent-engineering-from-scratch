# Course Lab 05 — Temporal Durable Workflows

**Course:** Always-on Agents  
**Date:** December 14, 2026  
**Status:** Instructor demo partially reproduced; MAX passed; pattern selection completed. Instructor grading not yet confirmed.  
**Implementation:** [alwayson-agent / lab05/temporal](https://github.com/dstekanov/alwayson-agent/tree/lab05/temporal)  
**Verified implementation:** [099a170](https://github.com/dstekanov/alwayson-agent/commit/099a170d909c30f39d44a3e034764d76e160390a)  
**Final report:** [Lab 05 report](https://github.com/dstekanov/alwayson-agent/blob/d6ee3ab70356442a879d1c02175b30d9ba4e12ff/docs/lab05/final-report.md)  
**Previous:** [Lab 04](course-lab-04.md) · **Theory:** [07 — Temporal durable workflows](../lessons/07-temporal-durable-workflows.md)

## Assignment

| Task | Result |
|---|---|
| Reproduce the instructor's demo | PARTIAL — abox infrastructure deployed, Kubernetes failure and recovery reproduced; Always-on RCA, Spot, Reflection and issue closure blocked by missing provider credentials |
| MAX: implement a Temporal workflow | PASS — real five-minute timer, worker outage and recovery, same Workflow ID and Run ID, fresh Kubernetes data |
| Select patterns for own tasks | PASS — nine patterns mapped to future QA Agent use cases with trade-offs |

## Environment

Pinned abox v1.9.1 (`f3f1b575`), Always-on chart 0.13.2, Kubernetes 1.37.0, Temporal 1.10.2, Go 1.27.4, Temporal Go SDK 1.52.0. No paid LLM calls were needed for MAX.

## Architecture

```mermaid
flowchart LR
    C[CLI: schedule / query / result] --> T[Temporal Server: durable history and timer]
    T --> W[Go worker]
    W --> A[CollectStatusActivity]
    A --> K[Kubernetes API]
    K --> A
    A --> W
    W --> T
    T --> C
```

The Workflow determines when to run the Activity; the Activity reads the Deployment and marker ConfigMap. No network calls or ordinary wall-clock time are used inside the Workflow. This standalone MAX does not integrate the new workflow with AX or the agent chat.

## Live experiment

| UTC, December 14 | Event |
|---|---|
| 20:43:18 | TimerStarted — 300 seconds |
| 20:43:56 | Worker stopped |
| By 20:44:48 | Marker changed during worker outage |
| 20:48:18 | TimerFired, no collection Activity scheduled |
| 20:48:23 | Workflow task timeout; task rescheduled |
| 20:48:57 | Worker restarted; Activity read live Kubernetes status and changed marker; same run completed |

Observation was approximately 39.85 seconds after the due time. Final history contains one completed collection Activity, not a general exactly-once guarantee. The real-server duplicate-open test returned the existing Run ID, with no second open execution.

[Three Event History checkpoints, result JSON, timeline, and test logs](https://github.com/dstekanov/alwayson-agent/tree/099a170d909c30f39d44a3e034764d76e160390a/docs/lab05/evidence).

The full Go test suite and real-server integration test passed; vet and builds were reported successful. Implementation and persisted evidence were independently reviewed, not independently rerun.

## Problems and limitations

- Missing Anthropic WIF configuration and Gemini credentials prevented the complete Always-on demo.
- The report states that local Temporal state was lost after a Codespace restart. The cause was not established; this does not invalidate the worker-restart experiment.
- Temporal server/PVC disaster recovery, high availability, model-dependent paths, production permissions and external mutation idempotency were not verified.
- The instructor-demo failure/recovery is reported in the final report; a separate full demo-web event transcript is absent from the evidence bundle.

## Patterns for a future QA Triage Agent

| Pattern | Intended use |
|---|---|
| Entity Workflow | Failure case lifecycle |
| Signal with Start | Deliver test events to the case workflow |
| Child Workflows | Separate bounded investigations and reflection |
| Event Accumulator | Group correlated test failures |
| Parallel Execution | Gather independent evidence |
| Approval | Authorize protected rule promotion or other changes |
| Continue-As-New | Manage long-lived workflow history |
| Non-Retryable Errors | Classify invalid input and non-transient failures |
| Delayed Callback | Collect fresh evidence at a later time |

These are proposed patterns, not implemented QA Agent features. No QA Agent code was changed.

## What I learned

- Durable execution separates process lifetime from execution lifetime.
- Workflow replay reconstructs orchestration from history; Activity retry may repeat external work.
- Temporal execution history, X-Ray semantic memory and Agent Substrate runtime state solve different problems.
- A durable timer does not guarantee execution precisely at the due time if a worker is unavailable.
- Worker recovery is not equivalent to infrastructure disaster recovery.
- Self-correction and RSI are worth investigating separately from memory evolution and durable orchestration. The newer upstream RSI configuration is a research lead, not verified functionality of this lab's historical release.

## References

- [Lecture demo branch](https://github.com/den-vasyliev/abox/tree/feat/temporal-demo)
- [Temporal design patterns](https://docs.temporal.io/design-patterns/)
- [Temporal presentation](https://www.youtube.com/watch?v=PCZghg9ySrY)
- [Full report and evidence](https://github.com/dstekanov/alwayson-agent/blob/d6ee3ab70356442a879d1c02175b30d9ba4e12ff/docs/lab05/final-report.md)
