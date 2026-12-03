# Course Lab 01 — Always-on Agents

**Course:** Always-on Agents  
**Submission:** [agent-engineering-from-scratch](https://github.com/dstekanov/agent-engineering-from-scratch)  
**Study period:** November 30–December 2, 2026

## Assignment coverage

The first course assignment asks learners to review supplementary reading and tool references, focus on runtime, harness and workflow, and prepare for Kubernetes controllers and agent event sources. This repository documents that study and an additional Go reconciliation experiment.

| Assignment area | Evidence |
|---|---|
| Runtime, harness, workflow | [Lesson 01](../lessons/01-agent-architecture.md) |
| Always-on agent architecture | [Lecture notes and knowledge check](../lessons/01-agent-architecture.md#5-learning-evidence) |
| Supplementary tool exploration | [Lesson 03](../lessons/03-agent-infrastructure-tools.md) |
| Preparation for controllers and event sources | [Lesson 02](../lessons/02-kubernetes-controllers.md) |
| Additional hands-on practice | [Go controller implementation and experiments](../lessons/02-kubernetes-controllers.md#5-personal-lab-02--build-a-minimal-controller-in-go) |

## Learning summary

- Watched Lee Robinson's *How always-on agents work* lecture and answered architecture questions about execution, triggers, persistence, recovery and behavior control.
- Studied the boundaries between a model, agent harness, runtime, workflow, controller and event source; applied them to a PR-review agent.
- Studied declarative management, desired/actual state, reconciliation, CRDs, operators, duplicate events and controller restart recovery.
- Reviewed public architecture material for kagent, Agent Substrate (ate.dev), Triageagent and X-Ray, including the differences between runtime snapshots, task progress and semantic memory.

## Additional implementation

The repository contains a minimal controller and in-memory runtime simulator, not a production Kubernetes operator.

```mermaid
flowchart LR
    Spec["Desired replicas"] --> C["Controller"]
    State["Observed runtime"] --> C
    C --> Plan["Create / delete plan"]
    Plan --> State
```

The implementation includes table-driven planner/controller tests and five experiment scenarios: agent removal and self-healing, scaling up, scaling down, duplicate reconciliation and retry after an injected failure.

- [Published implementation commit](https://github.com/dstekanov/agent-engineering-from-scratch/commit/bc10069a8b14162525d87f1a5e0bae3af40b6a85)
- [Experiment tests](../internal/controller/experiment_test.go)
- Reproduce with `go test ./...`. Test execution has not been independently verified for this write-up.

## Key takeaways

Controller reconciliation should observe current resource state rather than repeat event commands. The Kubernetes API abstracts persistent object storage in etcd, while a toy in-memory runtime loses its map when the process dies. A recovered Pod does not guarantee recovered task progress or knowledge. A harness defines how a model interacts with tools and policies; an execution substrate allocates and restores execution capacity; a workflow engine coordinates tasks; a memory system retrieves knowledge.

## Sources and study status

- [How always-on agents work — Lee Robinson](https://youtu.be/L1OBRtfPS34) — watched.
- [Kubernetes controller documentation](https://kubernetes.io/docs/concepts/architecture/controller/) and [Kubebuilder](https://book.kubebuilder.io/reference/good-practices.html) — references for the controller study.
- [kagent](https://kagent.dev), [Agent Substrate](https://ate.dev), [Triageagent](https://triageagent.dev), [X-Ray](https://triageagent.dev/xray/spec.html) — architecture review, not hands-on product deployment.
- Suggested reading from the course includes *Kubernetes Programming with Go* (Philippe Martin), *Agent Substrate: From Pods to Sandboxes* (Christian Posta), and harness engineering materials. Completion of these books is not claimed.

The separate personal **Lab 01: Minimal Agent Harness** is still planned. Its numbering is independent of the official course Lab 01. No upstream contribution or complete reading of all recommended books is claimed.

These original learning notes and diagrams were prepared from the study discussions with AI assistance. The course slides and private course materials are not redistributed.
