# Lesson 03 — Agent Infrastructure Tools

**Learning objective:** map real systems to the architecture from Lessons 01–02, identify responsibility boundaries and discover credible contribution directions.

This is an educational synthesis of public project documentation, not a claim that all the products below are integrated. APIs and architecture can change between versions.

## 1. Responsibility map

| Project | Primary responsibility |
|---|---|
| kagent | Kubernetes-native control plane and agent lifecycle/configuration |
| Agent Substrate (ate.dev) | Execution substrate: actors, workers, sandboxes, scheduling and snapshots |
| Spots (Triageagent) | Agent harness plus wake supervisor |
| X-Ray | External memory infrastructure used by agents |
| EGO (Triageagent) | Telemetry and evaluation |
| Temporal | An example of a durable workflow engine |

```mermaid
flowchart TD
    subgraph Platform["One documented platform relationship"]
      K["kagent: declarative configuration and control"] --> A["Agent Substrate: actors and execution"]
      A --> Infra["Kubernetes: infrastructure"]
    end
    subgraph Triage["Triageagent ecosystem"]
      Core["Triage Core: events and domain logic"] --> Spot["Spot: supervisor and harness"]
      Spot <--> X["X-Ray: memory"]
      Spot --> Ego["EGO: telemetry and evals"]
    end
    W["Temporal: separate example of durable orchestration"]
```

No dependency of Triageagent on kagent, Substrate or Temporal is asserted here.

## 2. kagent — control plane

In the newer documented architecture, AgentTemplate describes behavior, Harness describes execution configuration, and Agent combines them. A controller reconciles that configuration into an ActorTemplate in the Substrate API. Session metadata is stored in PostgreSQL; the session plane routes messages through a gateway to an actor. Older releases have different resource models.

```mermaid
flowchart TD
    AT["AgentTemplate"] --> C["kagent controller"]
    H["Harness configuration"] --> C
    AG["Agent"] --> C
    C --> T["Substrate ActorTemplate"]
    T --> ACT["Actor"]
    U["Client / A2A gateway"] --> S["Session"]
    S --> ACT
    S <--> DB[("Session metadata: PostgreSQL")]
```

The control plane ensures declared configuration and lifecycle resources. It is not, by that fact alone, a durable business workflow engine.

Sources: [kagent](https://kagent.dev), [kagent repository](https://github.com/kagent-dev/kagent).

## 3. Agent Substrate — runtime and resource efficiency

Imagine 1,000 logical agents, of which only 20 are active. Keeping one permanently allocated execution environment per idle agent can be inefficient. A substrate can multiplex sessions onto available workers, activate or suspend actors, and use checkpoint/restore to recover supported execution state. Actual efficiency depends on workload, isolation overhead, scheduling and snapshot cost; 20 active agents does not imply exactly 20 workers.

```mermaid
flowchart TD
    Actors["Logical actors: active and idle"] --> P["Substrate control plane"]
    P --> W1["Worker pool / sandbox"]
    P --> W2["Worker pool / sandbox"]
    W1 <--> Store[("Snapshot storage")]
    W2 <--> Store
    W1 --> I["Isolated execution"]
    W2 --> I
```

The public architecture describes ate-api-server, atecontroller, atelet, ateworker and atenet for API/lifecycle, reconciliation, node supervision, sandbox execution and networking. Isolation and snapshot behavior depend on runtime and configuration. A pending asynchronous snapshot is not necessarily durable.

This addresses execution continuity and resource allocation, not the business workflow's completed-step history or exactly-once tool effects.

Sources: [ate.dev](https://ate.dev), [Agent Substrate repository](https://github.com/agent-substrate/substrate).

## 4. Triageagent — an always-on application architecture

The project describes a Triage Core that ingests events and manages domain issues, Spots that wake in response to startup, ticks, state changes or human messages, X-Ray for memory and EGO for telemetry and evaluation. A Spot can start a fresh model conversation and reconstruct continuity from memory.

```mermaid
flowchart TD
    Events["Messages, schedules, state changes"] --> Sup["Spot supervisor"]
    Sup --> H["Harness / agent loop"]
    H <--> Model["Remote model"]
    H <--> MCP["MCP tools / Triage Core"]
    H <--> X["X-Ray memory and retrieval"]
    H --> E["EGO telemetry and evaluation"]
    H --> Idle["Persist relevant knowledge and wait"]
```

X-Ray exposes authored memories and derived knowledge graphs. Its documented MemoryCell resources represent typed knowledge; retrieval makes relevant information available to the agent. This is not a news feed by itself: freshness depends on ingestion, updates, retention, evidence and retrieval logic.

Sources: [Triageagent](https://triageagent.dev), [Spot specification](https://triageagent.dev/spot/spec.html), [X-Ray specification](https://triageagent.dev/xray/spec.html), [X-Ray repository](https://github.com/triageagent-dev/x-ray).

## 5. Three distinct persistence problems

```mermaid
flowchart LR
    T["Task progress"] --> W["Durable workflow history"]
    E["Execution environment"] --> S["Runtime checkpoint / snapshot"]
    K["Knowledge and experience"] --> M["Memory store / retrieval"]
```

| Mechanism | Question it answers |
|---|---|
| Workflow history | What work was completed and what should happen next? |
| Runtime snapshot | How can a supported execution environment be restored? |
| Semantic memory | What does the agent know and what should it retrieve? |

The mechanisms complement each other. A snapshot is not an indexed knowledge base, a memory store cannot resume arbitrary machine execution, and durable workflow orchestration does not automatically persist every internal agent state.

## 6. Knowledge check — learner reflection and corrections

- kagent: creation, configuration, launch and lifecycle. Correct at the control-plane level.
- Substrate: resource distribution and durable workflow. Resource distribution is correct; the distinction is durable execution environment versus durable task orchestration.
- X-Ray: current memory and keeping agents informed. Memory relevance and freshness matter, but the broader role is storing, organizing and retrieving knowledge across sessions.
- Spot: wake and decide what to do. The supervisor handles triggers, while the harness/model chooses actions within a task and its policies. A separate workflow or event system may determine what task is assigned.

## 7. Open-source discovery

| Repository | Candidate area |
|---|---|
| kagent | Dependency reconciliation, status, schedules, tool contracts |
| Agent Substrate | Actor lifecycle, checkpoint durability, scheduling and isolation |
| X-Ray | Memory retrieval, evidence, freshness, privacy, retention |

Examples investigated as learning leads, not reproduced bugs or accepted assignments:

- [kagent #2599](https://github.com/kagent-dev/kagent/issues/2599): dependency reconciliation and retries; report concerns older releases.
- [kagent #3727](https://github.com/kagent-dev/kagent/issues/3727): scheduled work stuck in running state.
- [Substrate #4170](https://github.com/agent-substrate/substrate/issues/4170): pending snapshot loss on node removal; check existing contributor coordination.
- [X-Ray issues](https://github.com/triageagent-dev/x-ray/issues): discuss roadmap with maintainers before selecting a problem.

No product installation, benchmark, upstream patch or issue reproduction is claimed. Verify issue status and maintained branch before contributing. A useful next code-reading target is one actual reconcile method and its tests.

## 8. Engineering questions to explore

1. How do dependency watches and retries avoid duplicate external operations?
2. What guarantees exist if a node disappears before snapshot persistence completes?
3. Where should a long-running task's durable progress live relative to runtime snapshots and semantic memory?

These questions are proposed discussion topics, not questions already submitted to the instructor.
