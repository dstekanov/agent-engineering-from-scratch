# Lesson 02 — Kubernetes Controllers and Operators

**Learning objective:** understand state-based reconciliation and its application to long-running agent infrastructure.

## 1. Imperative versus declarative

An imperative instruction says "start three agents." A declarative specification says "maintain three agents." A controller repeatedly observes current state and makes corrective changes. Convergence is a goal, not a guarantee under persistent failures.

```mermaid
flowchart TD
    S["Desired state: 3 replicas"] --> C["Observe actual state"]
    C --> D{"Desired equals actual?"}
    D -->|"Yes"| Q["Wait for another event"]
    D -->|"No"| A["Calculate corrective action"]
    A --> B["Apply changes"]
    B --> C
    Q --> C
```

A controller can wait for events rather than continuously consume CPU. Reconcile uses observed state, not blindly replayed commands.

## 2. Kubernetes architecture

```mermaid
flowchart TD
    User["kubectl apply"] --> API["Kubernetes API server"]
    API <--> DB[("etcd")]
    Deploy["Deployment controller"] <-->|"API"| API
    RS["ReplicaSet controller"] <-->|"API"| API
    Sch["Scheduler"] <-->|"API"| API
    Node["Kubelet"] <-->|"API"| API
    Node --> CR["Container runtime"]
    CR --> Pod["Running containers"]
```

The Deployment controller reconciles ReplicaSets; the ReplicaSet controller reconciles Pods; the scheduler assigns Pods to nodes; kubelet and the container runtime execute containers. The components coordinate through the API rather than directly calling one another.

- **Desired state:** declared resource spec.
- **Actual state:** observations of relevant resources and external systems.
- **Drift:** difference between desired and actual.
- **Reconciliation:** corrective actions that reduce drift.
- **Convergence:** observed state satisfies the desired state.

## 3. Custom resources and operators

A CustomResourceDefinition (CRD) extends the Kubernetes API with a new resource type. A custom resource is an instance of that type. A custom controller implements its behavior. An operator applies this pattern to domain-specific operational knowledge.

Illustrative resource, not a built-in Kubernetes API:

```yaml
apiVersion: agents.example.com/v1alpha1
kind: Agent
metadata:
  name: pr-reviewer
spec:
  enabled: true
  replicas: 3
  model: review-model
  maxSteps: 20
```

```mermaid
flowchart TD
    A["Agent custom resource: spec and status"] <--> C["Agent controller"]
    C --> P["Ensure runtime resources"]
    C --> S["Ensure configuration and policies"]
    C --> E["Ensure event source connections"]
    P --> H["Harness executes agent tasks"]
```

A CRD alone does not create an agent. The controller must implement the desired behavior. Restoring a Pod does not automatically restore the agent's task or knowledge.

## 4. Events and idempotency

```mermaid
flowchart LR
    E["Resource change"] --> I["Watch / informer"]
    I --> Q["Work queue: resource key"]
    Q --> R["Reconcile"]
    R --> O["Read current state"]
    O --> A["Ensure desired state"]
```

An event requests another observation. Duplicate events should not create duplicate resources. State-based idempotency and safe retries matter more than remembering which event arrived.

### Crash recovery case

Desired replicas = 3; two owned Pods exist. The controller creates a third Pod successfully but crashes before updating Agent status. The new controller must inspect the current resource state, not assume the stale status of two replicas means a fourth Pod is needed.

```mermaid
sequenceDiagram
    participant C as Controller
    participant A as API server
    participant E as etcd
    C->>A: Create third Pod
    A->>E: Persist Pod object
    A-->>C: Created
    Note over C: Crash before updating Agent status
    Note over C: New controller instance
    C->>A: Read Agent spec and list owned Pods
    A-->>C: Desired 3, three Pod objects
    C->>A: Update observed status
    Note over C,A: No fourth Pod is required
```

The controller normally reads through the API or a synchronized informer cache, not directly from etcd. Cache observations can lag. Stable identities, ownership checks, appropriate conflict/AlreadyExists handling and re-observation are needed. Pod existence is distinct from readiness. etcd persists Kubernetes objects, not automatically the agent's workspace or semantic memory.

## 5. Personal Lab 02 — build a minimal controller in Go

Implementation published in [commit bc10069](https://github.com/dstekanov/agent-engineering-from-scratch/commit/bc10069a8b14162525d87f1a5e0bae3af40b6a85).

- [Controller and replica planner](../internal/controller/controller.go): observe, plan and apply corrective actions.
- [Fake runtime](../internal/harness/runtime.go): agent identities held in a map, create/delete operations and failure injection.
- [Table-driven tests](../internal/controller/controller_test.go) and [experiments](../internal/controller/experiment_test.go).

```mermaid
flowchart LR
    D["Controller.Desired"] --> R["Reconcile"]
    S["Runtime.Actual()"] --> R
    R --> P["PlanReplicas"]
    P --> M["Create / Delete"]
    M --> S
```

| Experiment | Test present |
|---|---|
| Agent removal and self-healing | Yes |
| Scale up | Yes |
| Scale down | Yes |
| Duplicate reconciliation | Yes |
| Failed operation and retry | Yes |

The code was inspected at the linked commit. Test execution was not independently verified in this review. To reproduce locally:

```sh
go test ./...
```

### Limitations and discoveries

The fake runtime is a map, not a real agent harness or Kubernetes cluster. If the entire process crashes, the map is lost. Controller replacement with the same runtime instance can illustrate independent lifecycles; it does not demonstrate persistent recovery across process crashes. The planner validates negative desired counts but not negative actual counts. Failure injection models a failure before mutation, not a lost acknowledgment after a successful side effect. Duplicate reconciliation tests do not prove concurrency safety or cache consistency.

Optional next experiment: create a replacement controller sharing the same runtime after successful creation, reconcile, and verify unchanged identities. Do not add a database or Kubernetes just to simulate this behavior.

## Further reading and contribution directions

- [Kubernetes controllers](https://kubernetes.io/docs/concepts/architecture/controller/)
- [Custom resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)
- [Operator pattern](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)
- [Kubebuilder good practices](https://book.kubebuilder.io/reference/good-practices.html)
- [controller-runtime](https://github.com/kubernetes-sigs/controller-runtime): watches, reconciliation, cache consistency, retries, ownership and idempotency.

Next: [Agent infrastructure tools](03-agent-infrastructure-tools.md).
