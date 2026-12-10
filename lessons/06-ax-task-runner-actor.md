# 06 — AX: Task, Runner, Actor and Scheduled Execution

**Course:** Always-on Agents · Lab 04  
**Date:** December 10, 2026  
**Version studied:** AX v0.4.0-rc.2, Agent Substrate in abox  
**Previous:** [X-Ray: Memory Models and Retrieval](05-xray-memory-model-and-retrieval.md)

## 1. From a single agent process to delegated execution

In [Lab 03](../labs/course-lab-03.md), our Always-on Agent on the Mac investigated synthetic Kubernetes warnings, ran reflection using Gemini and stored observations and accepted reflection notes in remote X-Ray. Three reflection writes were reported after the citation-reference prompt correction. This does not prove semantic correctness or subsequent reuse.

```mermaid
flowchart LR
    K["Shop Kubernetes warning"] --> A["Always-on Agent on Mac"]
    A --> R["Analysis and reflection"]
    R --> X["Remote X-Ray memory"]
```

AX was not executing reflection in that experiment. The question for Lab 04 is how the same kind of work could be delegated to an isolated execution environment.

## 2. Task, Actor, Runner

| Component | Responsibility |
|---|---|
| Task | Declarative execution specification: image, commands, resource limits, environment, and optional workspace/gateway configuration |
| AX Server | Accepts task definitions and orchestrates their lifecycle |
| Actor | Managed isolated execution unit with identity and workspace |
| Agent Substrate / Worker | Supplies and manages the sandbox execution resources |
| AX Runner | Process supervisor inside the sandbox; prepares the workspace, starts commands, supplies health and metadata, and handles process termination |
| Agent or application | Performs the actual work; may be an LLM agent, a deterministic collector or any suitable program |

A Task says **what to run**, an Actor provides **where to run it**, and a Runner controls **how the program is started and supervised**. The agent's reasoning is a separate responsibility.

```mermaid
flowchart TD
    P["Parent agent: plan investigation"] --> T["AX Task: investigate issue"]
    T --> S["AX Server"]
    S --> W["Substrate worker"]
    subgraph A["Actor sandbox"]
        R["AX Runner (PID 1)"] --> C["Investigation program"]
        C --> F["Workspace files / result"]
    end
    W --> R
    C --> M["Allowed MCP tools / remote memory"]
```

For example, the parent agent could request an investigation of a synthetic ImagePullBackOff issue. The Task would declare the image and command for the investigation; the Actor would execute it with scoped permissions, and the Runner would supervise the program. Multiple independent investigations could have separate Actors. This is a conceptual extension of Lab 03, not something we executed there.

The actual Lab 04 Actor ran a deterministic Python report collector with a Kubernetes MCP child process. It did not run a second LLM reasoning loop.

### A test automation analogy

| Test automation | AX concept (approximate) |
|---|---|
| Test execution job | Task |
| Isolated test environment | Actor |
| Test launcher / process supervisor | Runner |
| Test program | Agent or application |
| CI orchestrator | AX Server |
| Execution infrastructure | Agent Substrate |

## 3. Suspend and resume

A task can be created in a suspended state. Resuming allocates execution resources; suspending stops active execution and preserves the workspace through the substrate's persistence mechanism. A new execution starts from restored files. This does not promise restoration of RAM or the previous process tree.

```mermaid
stateDiagram-v2
    [*] --> Suspended: apply Task
    Suspended --> Running: resume
    Running --> Suspended: suspend / persist workspace
    Suspended --> Running: resume / restore workspace
    Running --> Crashed: runtime failure
```

**Lab experiment:** the first sample used a private GCR runner image and failed to pull anonymously. With the existing AX Runner Volume and a public digest-pinned Python image, we resumed the sample, wrote a marker in `/workspace`, suspended and resumed again. The same marker and SHA-256 were observed, and the Actor UID remained unchanged. Filesystem persistence was demonstrated; process/RAM continuity was not.

[Lifecycle evidence](https://github.com/dstekanov/alwayson-agent/blob/b20d2bb5c5be30481c57d7dcead59aef0b997f09/docs/lab04/ax-lifecycle-report.md).

## 4. Runner volume and application image

The application image does not need to contain the AX Runner when the runtime is configured to mount the runner volume. In our abox version, `AX_RUNNER_VOLUME_IMAGE` supplied the runner separately. This let us use a public Python application image instead of the inaccessible private GCR example. This is a configuration-dependent capability, not a claim that arbitrary images work in every deployment.

The control plane's Ready or Running state describes execution availability, not whether the application achieved its goal. AX Runner can continue running after a child command exits. The application therefore writes an explicit result artifact.

## 5. Credential injection and TLS trust

An isolated worker should not receive a powerful credential merely because it needs a tool. In our initial proof, a short-lived Kubernetes token appeared in the Task definition. We changed this to Gateway-side credential injection.

```mermaid
flowchart LR
    A["Actor / K8s MCP: placeholder"] --> G["Egress Gateway"]
    S["Credential provider / Secret"] --> G
    G -->|"Verified HTTPS + real authorization"| K["Kubernetes API"]
```

There are three separate questions: authentication identifies the caller, authorization limits what it can do, and TLS trust verifies the server. The gateway needs to terminate HTTPS to replace the authorization header; TLS passthrough cannot perform that replacement.

In the lab, upstream HTTPS failed with HTTP 503 and `UnknownIssuer`. The Kubernetes API used a cluster-private CA not included in the gateway's configured trust bundle. Adding the verified public cluster CA to the existing abox bundle and restarting only the egress gateway resolved the tested request (HTTP 200). TLS verification remained enabled.

This proves the credential-injection path for our lab configuration, not complete least-privilege isolation: the experiment used the existing read-only service account. A production deployment requires independently reviewed identity, permission and credential lifecycle controls.

[Security experiment](https://github.com/dstekanov/alwayson-agent/blob/04fa85e29ab286892c42b600bba12b680d6910b1/docs/lab04/actor-security-contract.md) · [TLS evidence](https://github.com/dstekanov/alwayson-agent/blob/6e37fc771898dcbbe67fa7bb5c7acad940c385f1/docs/lab04/tls-trust-actor-acceptance.md).

## 6. Booking and deferred execution

An always-on agent need not perform continuous inference. It can accept a request now, book work for later, and dispatch a task when it becomes due.

```mermaid
sequenceDiagram
    participant U as User
    participant A as Always-on Agent
    participant X as AX
    participant W as Actor
    participant K as Kubernetes MCP
    U->>A: cluster report in 5 min
    A-->>U: Booking and due time
    Note over A: Wait 300 seconds
    Note over K: New synthetic event during wait
    A->>X: Apply and resume Task
    X->>W: Start execution
    W->>K: Query fresh data
    K-->>W: Current observations
    W-->>A: RESULT and report via workspace retrieval
    U->>A: cluster report status
    A-->>U: Actual report
```

The critical difference is between scheduling **work** and scheduling a **response**. A report collected before the delay would be stale. Our experiment observed a new marker introduced after booking but before dispatch.

The MAX implementation used a fixed operator command, one in-memory booking, a trusted host-side dispatcher and status-pull delivery. These are deliberate lab choices, not universal requirements of AX or always-on agents. A production scheduler might need durable state, owner routing, retries and stronger result validation; these were not course requirements.

## 7. Three kinds of state

| State | Purpose |
|---|---|
| Semantic memory (X-Ray) | Knowledge, observations, patterns and retrieval across investigations |
| Operational state (scheduler/controller) | Bookings, due times, execution attempts and status |
| Actor workspace | Intermediate files and explicit execution artifacts |

Do not confuse a memory server with a transactional scheduler, or the existence of a running Actor with a completed investigation.

For quality engineering, a possible future workflow is: observe a failed test, suspect a temporary environment problem, book a recheck, delegate fresh evidence collection and update the verdict. Start with the simplest worker that satisfies the need; adopting AX is not a prerequisite.

## References

- [AX core concepts, v0.4.0-rc.2](https://github.com/google/ax/blob/v0.4.0-rc.2/docs/concepts.md)
- [AX runner contract](https://github.com/google/ax/blob/v0.4.0-rc.2/docs/runner.md)
- [AX manifests and credential injection](https://github.com/google/ax/blob/v0.4.0-rc.2/docs/manifests.md)
- [Agent Substrate](https://github.com/agent-substrate/substrate)
- [Lab 04 implementation and evidence](../labs/course-lab-04.md)
