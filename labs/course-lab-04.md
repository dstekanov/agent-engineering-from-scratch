# Course Lab 04 — AX, Agent Substrate and Scheduled Tasks

**Course:** Always-on Agents  
**Date:** December 9–10, 2026  
**Status:** Required tasks and functional MAX completed; ready for submission.  
**Implementation:** [alwayson-agent / lab04/ax](https://github.com/dstekanov/alwayson-agent/tree/lab04/ax)  
**Final evidence:** [6ef0a1b](https://github.com/dstekanov/alwayson-agent/commit/6ef0a1b1a2105de2b0803d882c3fc73e93411547)  
**Submission report:** [Lab 04 report](https://github.com/dstekanov/alwayson-agent/blob/e166b03288846feb0c5d6861dd274a28e9d39951/docs/lab04-report.md)  
**Previous:** [Lab 03](course-lab-03.md)

## Assignment

| Task | Result |
|---|---|
| Deploy abox and connect Always-on to X-Ray, Kubernetes and GitHub MCP | PASS for exercised integrations; own Pod in a separate Codespace, all three MCP connections and real tool calls |
| Explore AX and AX Studio | PASS — CLI, Studio API, worker and controller inventory |
| Run a sample sandbox | PASS — resume/suspend/resume, exact marker and hash persisted |
| MAX: schedule a cluster report in five minutes | PASS — actual delayed Actor execution, fresh MCP observations and report retrieved through chat |

The live results are reported experiment evidence; the implementation and artifacts were reviewed. The instructor's grading is not confirmed.

## Architecture

```mermaid
flowchart TD
    U["Chat"] --> A["Always-on: opt-in host scheduler"]
    A -->|"At due time"| X["AX Task"]
    X --> S["Substrate Actor"]
    S --> R["Runner + Python collector + K8s MCP"]
    R --> G["Egress Gateway"]
    G --> K["Kubernetes API"]
    R --> W["Workspace RESULT + report"]
    W --> A
    A --> U
    P["Separate in-cluster Always-on Pod"] --> M["X-Ray / K8s / GitHub MCP"]
```

The MAX demonstration deliberately uses a separate trusted host scheduler rather than granting the existing in-cluster Pod scheduling privileges.

## Experiments and problems encountered

| Problem | Diagnosis and outcome |
|---|---|
| In-cluster K8s MCP initialization EOF | Corrected mounted kubeconfig path and explicit stdio configuration; live calls succeeded |
| GitHub MCP tool discovery exceeded client 64 KiB frame budget | Narrowed tools at server startup using its supported tool-selection flag; discovery response reduced to about 6 KiB |
| Sample runner image pull denied | Private GCR example; used public digest-pinned Python image with existing AX Runner Volume |
| Task-held credential | Moved actual token to gateway credential provider; Task sends a placeholder |
| Gateway HTTPS HTTP 503 / UnknownIssuer | Verified Kubernetes private CA was missing from egress trust bundle; appended it and restarted egress only; HTTP 200 and Actor report succeeded |
| EGO chart availability | Remained degraded in the lab; did not block the exercised assignment |

## MAX — live evidence

Task: `lab04-sched-20261210-220247`.

| UTC, December 10 | Event |
|---|---|
| 22:02:47 | Booking accepted |
| During wait | New synthetic Kubernetes Event created; Task not yet present at pre-due check |
| 22:07:47 | Due time and dispatch |
| 22:07:57.499 | Actor observation |
| 22:08:00 | Scheduler completed |
| 22:08:03 | Report returned by chat status query |

The actual wait was 300 seconds. The report included the marker created during the wait, proving that the Actor collected new observations rather than replaying precomputed host data.

[Detailed experiment](https://github.com/dstekanov/alwayson-agent/blob/6ef0a1b1a2105de2b0803d882c3fc73e93411547/docs/lab04/prompt-03b-scheduled-report.md) · [Final chat evidence](https://github.com/dstekanov/alwayson-agent/blob/6ef0a1b1a2105de2b0803d882c3fc73e93411547/docs/lab04/prompt-03b-samples/05-final-chat.txt).

## What I learned

- Task, Actor and Runner are separate responsibilities; an Actor does not have to run an LLM.
- Suspend/resume preserves demonstrated workspace files, not necessarily the old process or RAM.
- Credential injection, authorization and TLS trust are independent concerns.
- Running is not completed; application results must be separate from runtime state.
- Scheduled execution must obtain fresh evidence at execution time.
- Runtime workspace, operational state and semantic memory are different abstractions.

See the full theory: [06 — AX: Task, Runner, Actor and Scheduled Execution](../lessons/06-ax-task-runner-actor.md).

## Potential open-source contributions

These are investigation candidates, not confirmed upstream defects or submitted pull requests.

| Target | Candidate |
|---|---|
| [abox](https://github.com/den-vasyliev/abox) | Document or support narrowly scoped Kubernetes CA trust for HTTPS credential injection. Reproduced failure and working lab correction: [TLS report](https://github.com/dstekanov/alwayson-agent/blob/6e37fc771898dcbbe67fa7bb5c7acad940c385f1/docs/lab04/tls-trust-actor-acceptance.md). |
| [AX](https://github.com/google/ax) | Clarify the private GCR example and public image + runner-volume alternative for external learners. The upstream runner documentation already notes private image access; check current examples before proposing changes. |
| [Always-on](https://github.com/triageagent-dev/alwayson) / MCP | Investigate guidance or a regression test for large tool-discovery responses and server-side narrowing; the observed client limit may be intentional. |

The abox candidate has the strongest reproduced root cause and working fix. Before proposing a patch, inspect current upstream code and agree on the intended trust boundary with the maintainer.

The exercise is deliberately narrow: fixed command, host-side scheduler and chat-status retrieval. Future durability or production security improvements are separate learning topics, not additional course tasks.

## References

- [Instructor abox / feat/ax-studio](https://github.com/den-vasyliev/abox/tree/feat/ax-studio)
- [Google AX](https://github.com/google/ax)
- [AX Studio](https://github.com/agentexecutor/studio)
- [Final implementation report](https://github.com/dstekanov/alwayson-agent/blob/e166b03288846feb0c5d6861dd274a28e9d39951/docs/lab04-report.md)
