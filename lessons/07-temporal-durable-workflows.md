# 07 — Temporal: durable workflows for an always-on agent

**Course:** Always-on Agents · Lab 05
**Date:** December 14, 2026
**Previous:** [AX: Task, Runner, Actor and Scheduled Execution](06-ax-task-runner-actor.md)

## The engineering problem

An agent can book work for later, but a timer in a process's memory disappears when that process stops. In Lab 04 a host-side scheduler dispatched a task to AX after five minutes. The collector read a fresh marker through Kubernetes MCP. Restart recovery of the scheduler was not established. Lab 05 moved the wait and execution lifecycle to Temporal and used a Go Activity for a read-only Kubernetes check.

The instructor's Kubernetes failure and recovery were reproduced. Missing provider credentials blocked Always-on RCA, Spot and Reflection. The independent MAX workflow needed no model calls.

## What we observed

```mermaid
sequenceDiagram
    participant C as Client
    participant T as Temporal Server
    participant W as Go worker
    participant K as Kubernetes API
    C->>T: Start with stable Workflow ID
    T->>W: Workflow task
    W->>T: Start 5-minute timer
    Note over W: Stop worker
    Note over K: Change synthetic marker
    T->>T: TimerFired
    Note over W: Restart worker
    T->>W: Resume workflow
    W->>K: Activity reads Deployment and marker
    K-->>W: Current status and marker
    W->>T: Complete workflow
    C->>T: Fetch result
```

The client timestamp `requested_at` is retained for provenance. The workflow computes `due_at` with `workflow.Now()`. The worker stopped before the timer fired; the server recorded `TimerFired` while it was stopped. After restart the same Workflow ID and Run ID completed and returned the changed marker. The observed status was 1/1 ready for `Deployment/temporal`. A separate test against the real server confirmed a second start did not create a second open run. Automated tests and vet passed.

The [final report](https://github.com/dstekanov/alwayson-agent/blob/d6ee3ab70356442a879d1c02175b30d9ba4e12ff/docs/lab05/final-report.md) links the timeline, three histories and test output. The [verified implementation](https://github.com/dstekanov/alwayson-agent/tree/099a170d909c30f39d44a3e034764d76e160390a) contains the workflow and Activity.

## Replay and retry

A Workflow replays recorded events to reconstruct its state. A completed Activity's recorded result is reused in replay. Workflow code must be deterministic and changes must remain compatible with existing histories. A failed or unacknowledged Activity may be retried, so external work can happen more than once. For mutations, use idempotency keys and reconciliation; a single successful read in this experiment proves no exactly-once guarantee.

Temporal history records execution events and results. X-Ray stores semantic memory for retrieval. Agent Substrate manages actor runtime state and configured snapshots or volumes. Their persistence and recovery boundaries differ: none automatically replaces the others.

## Patterns for a future QA Agent

| Pattern | Example | Trade-off |
| --- | --- | --- |
| Entity Workflow | One lifecycle per issue ID | Hot entities and growing history require partitioning or rollover. |
| Signal with Start | Submit an alert to an existing entity or start it | Deduplicate event IDs; signal delivery does not mean processing finished. |
| Child Workflows | Separate investigation per service | Coordinate cancellation and parent close policy. |
| Event Accumulator | Batch a burst of related alerts | Bound memory and maximum wait; handle late events. |
| Parallel Execution | Run independent read-only checks | Limit concurrency and define partial failure behavior. |
| Approval | Wait for an authorized decision before a protected change | Authenticate the approver and handle expiry. |
| Continue-As-New | Carry compact state into a fresh run | Run ID changes; carry state and handle pending messages. |
| Non-Retryable Errors | Reject invalid requests or denied access | Incorrect classification can discard recoverable work. |
| Delayed Callback | Use a durable timer before a fresh status check | Execution may be late; handle cancellation and duplicates. |

These are proposed patterns, not features added to the QA Agent. The lab restarted only a worker; it did not test Temporal Server disaster recovery, production load or external mutations. Exported histories preserve the original experiment after the lab server state was lost on a Codespace restart.

## Further reading

- [Temporal design patterns](https://docs.temporal.io/design-patterns)
- [Temporal durable execution](https://docs.temporal.io/durable-execution) and [retry policies](https://docs.temporal.io/encyclopedia/retry-policies)
- [Go workflow versioning](https://docs.temporal.io/develop/go/workflows/versioning)
- [X-Ray specification](https://triageagent.dev/xray/spec.html) and [Agent Substrate API guide](https://ate.dev/docs/reference/api-guide/)
