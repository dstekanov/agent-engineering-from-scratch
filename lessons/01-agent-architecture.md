# Lesson 01 — Runtime, Harness and Workflow

**Learning objective:** separate the agent's decision-making loop, execution environment and orchestration before selecting a framework.

## 1. From a model to an agent

A language model generates a response or proposes a tool call. An agent harness manages the interaction with that model: it supplies context, validates actions, executes tools, incorporates observations and decides whether to continue. The model alone does not provide durable execution, permissions or a reliable completion guarantee.

```mermaid
flowchart TD
    Goal["Task or goal"] --> C["Build context"]
    C --> M["Model proposes action"]
    M --> D{"Tool call or final?"}
    D -->|"Tool call"| P["Validate schema and permissions"]
    P --> T["Execute tool"]
    T --> O["Record observation"]
    O --> C
    D -->|"Final"| V["Validate result"]
    V --> E["Return result"]
    P -->|"Denied"| O
```

The loop must have explicit stopping conditions, cancellation, a step or cost budget and a policy for tool errors. A textual claim of success is not evidence that a tool ran.

## 2. Responsibilities

| Layer | Question | Example |
|---|---|---|
| Model | What action or answer should be proposed? | A remote LLM |
| Harness | How does the agent reason, act and check its result? | Agent loop, context, memory access, tools, skills, policies, guardrails, evaluation and traces |
| Runtime | Where and how does execution occur? | A local Go process, container, sandbox or managed session |
| Workflow | How is the work coordinated across steps and failures? | Fetch PR, run review, evaluate, publish |
| Trigger | When should work start? | Webhook, schedule, user message |
| Control plane | What desired configuration and resources must be maintained? | Kubernetes controller |

These boundaries are architectural responsibilities, not a universal taxonomy; an implementation can combine several layers. An inference runtime is distinct from an agent runtime. A server provides resources; an agent runtime manages execution on those resources.

```mermaid
flowchart TD
    Event["GitHub PR event"] --> W["Workflow orchestration"]
    W --> Clone["Clone repository"]
    Clone --> R["Invoke review agent"]
    subgraph Runtime["Agent runtime / execution environment"]
      R --> H["Harness / agent loop"]
      H <--> L["Model API"]
      H <--> Tools["GitHub and test tools"]
      H <--> Mem["Project memory / context"]
      H --> G["Policy and evidence checks"]
    end
    G --> Tests["Run deterministic tests"]
    Tests --> Eval["Evaluate review"]
    Eval --> Approval["Approval if required"]
    Approval --> Publish["Publish review"]
```

A workflow can mix deterministic code and probabilistic agent steps. Use ordinary code when it reliably solves a problem; do not call an LLM unnecessarily. In Temporal, workflow code must be deterministic for replay; model and tool calls belong in activities or another appropriate external execution boundary. Activity retry can repeat side effects, so idempotency is necessary.

## 3. Guardrails versus evaluations

A guardrail enforces a boundary (for example, no repository writes without approval). An eval measures quality (for example, whether a reported defect is supported by evidence). An evaluator agent can also be wrong. Evidence, tests and independent review remain important.

## 4. Always-on agents

An always-on agent need not run inference continuously. It may sleep until a message, schedule, external event or another agent's completion wakes it.

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Executing: trigger
    Executing --> Persisting: task ends or yields
    Persisting --> Idle: state saved
    Executing --> Recovering: failure
    Recovering --> Executing: resume or retry
    Recovering --> Idle: safe stop
```

Recovery is not one problem:

| State | Examples | Recovery mechanism |
|---|---|---|
| Workflow progress | Completed steps, timers | Durable orchestration history |
| Agent state | Context, observations, task checkpoint | Durable agent/session state |
| Environment | Files, process state, workspace | Persistent volume or runtime snapshot |
| Knowledge | Facts, decisions, experiences | Memory storage and retrieval |

Markdown is a file format, not a durability guarantee. A snapshot is not a semantic retrieval system. A workflow engine does not automatically restore files or every internal agent step.

## 5. Learning evidence

The lecture [How always-on agents work — Lee Robinson](https://youtu.be/L1OBRtfPS34) was watched. The knowledge check covered server/VM/container execution, event triggers, Markdown/database storage, recovery and tool access. Follow-up discussion clarified that Temporal is one possible durable orchestration mechanism, not a verified dependency of the lecture's system, and that tools alone do not control behavior.

The PR-review scenario was decomposed into runtime, harness and workflow. Claude Code was also discussed as a harness example; scheduling is a trigger rather than the entirety of a workflow, and execution may be local or cloud-based.

## 6. Personal Lab 01 — minimal harness (planned)

Implement a Go CLI without an agent framework. Start with a deterministic fake model, a calculator tool and a bounded loop. Define model and tool interfaces, record observations, handle unknown tools, errors, cancellation and repeated calls. Then consider a real model adapter with credentials supplied through environment variables.

Acceptance cases: successful tool call; unknown tool; max-step stop; tool failure; cancellation. Run `go test ./...` and document actual results. This is a planned exercise, not an implementation claim.

## Further reading

- [Lee Robinson — How always-on agents work](https://youtu.be/L1OBRtfPS34)
- [Temporal documentation](https://docs.temporal.io/)
- [Kubernetes controllers](https://kubernetes.io/docs/concepts/architecture/controller/)

Next: [Controllers and operators](02-kubernetes-controllers.md).
