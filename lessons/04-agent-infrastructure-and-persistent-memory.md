# Lesson 04 — Agent Infrastructure, GitOps and Persistent Memory

**Learning objective:** understand how a remote agent platform is provisioned, how its desired state is maintained, and where agent knowledge survives failure.

**Context:** Course Lab 03, December 2026. The target architecture uses the instructor's [abox kagent-1.0 branch](https://github.com/den-vasyliev/abox/tree/b29cb3beda905af1594107a5eadd5c197cf3ea29), X-Ray v2.12.0 and a dedicated GitHub Codespace. This is a conceptual lesson with reported preflight evidence, not a completed deployment report.

## 1. From a laptop to a remote agent platform

A Codespace provides a remote Linux development environment. Docker runs containers; KinD (Kubernetes in Docker) uses containers as Kubernetes nodes. Kubernetes orchestrates the workloads inside those nodes.

```mermaid
flowchart TD
    Mac["Mac: local Always-on Agent"] <-->|"MCP via private tunnel"| X
    subgraph Cloud["GitHub Codespaces"]
      VM["Linux virtual machine"] --> Dev["Development container / Docker access"]
      Dev --> Kind["KinD: Kubernetes nodes as containers"]
      Kind --> CP["Control plane"]
      Kind --> W1["Worker 1"]
      Kind --> W2["Worker 2"]
      CP --> W1
      CP --> W2
      W1 --> X["X-Ray Pod + embedding sidecar"]
      W2 --> Apps["Other platform workloads"]
    end
```

| Layer | Responsibility |
|---|---|
| Codespaces | Remote compute and development environment |
| Docker | Container execution and isolation |
| KinD | Creates Kubernetes nodes using containers |
| Kubernetes | Scheduling, networking, configuration and workload lifecycle |

The instructor's configuration declares one control-plane node and two workers. This is a three-node logical cluster, not three independent physical machines: all nodes share the Codespace's underlying resources. The control plane includes the API server, scheduler, controllers and etcd; kubelet and a container runtime on each node execute assigned Pods.

The agent itself does not need to run in Kubernetes. A local process can consume a remote memory service through MCP.

Source: [abox cluster.tf](https://github.com/den-vasyliev/abox/blob/b29cb3beda905af1594107a5eadd5c197cf3ea29/bootstrap/cluster.tf).

## 2. Infrastructure as Code: OpenTofu

Infrastructure as Code describes resources declaratively rather than creating them manually. In this lab the kind provider creates the cluster; Kubernetes-related providers and a bootstrap module install the initial Flux infrastructure.

```hcl
resource "kind_cluster" "this" {
  name           = var.cluster_name
  wait_for_ready = true
  node_image     = var.kind_node_image
  # The instructor also declares the three-node topology.
}
```

| Command | Meaning |
|---|---|
| tofu init | Initialize providers and modules |
| tofu validate | Check configuration validity |
| tofu plan | Calculate proposed resource changes |
| tofu apply | Execute the plan |

The state file records OpenTofu's managed resource identities and attributes. It is not the agent's memory store, and it may contain sensitive values. A saved plan is useful for reviewing intended changes before applying them. The lab's separate kubeconfig isolates the new cluster from existing environments.

Source: [abox bootstrap configuration](https://github.com/den-vasyliev/abox/tree/b29cb3beda905af1594107a5eadd5c197cf3ea29/bootstrap).

## 3. Reconciliation: OpenTofu, Flux and Kubernetes

A one-time provisioning command is different from a continuously running reconciliation loop. Flux observes declared configuration and reconciles it into Kubernetes resources. Kubernetes controllers then maintain the desired state of those resources.

```mermaid
flowchart LR
    IaC["OpenTofu: provision cluster"] --> Flux["Flux controllers"]
    OCI["Declared platform configuration"] --> Flux
    Flux --> Deploy["Deployment: desired replicas"]
    Deploy --> RC["Kubernetes Deployment / ReplicaSet controllers"]
    RC --> Pods["Running Pods"]
    Pods -. "Observe current state" .-> RC
```

If a managed Pod is deleted, its ReplicaSet controller normally creates a replacement. There may be downtime, especially for a single replica. If a Deployment itself is removed and remains in the managed desired state, Flux can reapply it. Kubernetes reconciliation does not automatically recover data that existed only inside a deleted process or container.

A similar loop underlies operators and event-driven agents, although an observational agent is not necessarily authorized to change its environment.

See [Lesson 02](02-kubernetes-controllers.md) for the controller fundamentals.

## 4. OCI artifacts: configuration is not a container image

OCI registries can hold more than executable container images.

| OCI content | Purpose |
|---|---|
| Container image | Binary, runtime and filesystem layers |
| GitOps artifact | Kubernetes manifests, HelmRelease objects and configuration |
| Graph artifact | X-Ray graph snapshots and associated data |

The instructor publishes platform configuration to `ghcr.io/den-vasyliev/abox/releases-kagent-1.0`. Flux's ResourceSetInputProvider selects a published semantic-version tag; the ResourceSet creates an OCIRepository and Kustomizations for CRDs and application resources.

A tag is a human-readable reference that may move. A digest identifies specific artifact content. Record both the bootstrap source commit and the deployed artifact digest; they need not represent the same Git revision.

### A real lab debugging lesson

| Source | Observed version |
|---|---|
| Bootstrap Git HEAD | b29cb3b |
| Published OCI 1.0.1 source | 7de482e |
| Published OCI 1.0.0 source | cffafbc |

The original deployment harness required byte-for-byte equality between the published release and the Git HEAD's release tree. It blocked before creating Kubernetes. The [commit comparison](https://github.com/den-vasyliev/abox/compare/7de482eb80a02d71a8b0214f555286b952398cee...b29cb3beda905af1594107a5eadd5c197cf3ea29) showed that the branch was one commit ahead of 1.0.1 and had changed Substrate configuration for optional in-cluster Always-on deployment. The X-Ray release manifest was unchanged. The revised harness selects the instructor's published release and records its digest separately.

Another preflight initially blocked on an invented 20 GiB free-disk requirement. Actual measured free space was 19.265 GiB. The final correction removed speculative hard resource minimums and retained measurement. The lesson is to reproduce the reference first and distinguish documented prerequisites, actual platform failures and optional production policies.

Sources: [Flux bootstrap](https://github.com/den-vasyliev/abox/blob/b29cb3beda905af1594107a5eadd5c197cf3ea29/bootstrap/flux.tf), [release workflow](https://github.com/den-vasyliev/abox/blob/b29cb3beda905af1594107a5eadd5c197cf3ea29/.github/workflows/flux-push.yaml), [lab harness](https://github.com/dstekanov/alwayson-agent/tree/f348bb08251105260b97865237afd627c869f8fb).

## 5. Helm and the agent platform

A Helm chart packages resource templates and default values. A HelmRelease declares the chart version and overrides; Flux's helm-controller installs and reconciles it. Kubernetes controllers run the resulting workloads.

```mermaid
flowchart TD
    T["OpenTofu"] --> K["KinD cluster"]
    T --> F["Flux Operator + FluxInstance"]
    O["Published OCI release"] --> F
    F --> CRD["CRDs"]
    F --> HR["HelmReleases"]
    CRD --> HR
    HR --> GW["AgentGateway"]
    HR --> KA["kagent"]
    HR --> AS["Agent Substrate"]
    HR --> E["EGO"]
    HR --> X["X-Ray"]
```

| Component | Responsibility |
|---|---|
| Flux | Declarative platform configuration and reconciliation |
| AgentGateway | Routing traffic to endpoints |
| kagent | Agent configuration and lifecycle control |
| Agent Substrate | Agent execution environments, workers and isolation |
| EGO | Telemetry and evaluation |
| X-Ray | Knowledge graphs, retrieval and persistent memory |

These are the roles in the target lab platform, not evidence that every component is already healthy. The optional in-cluster Always-on deployment is outside the current memory exercise.

## 6. X-Ray: CRDs, persistence and in-memory retrieval

A Custom Resource Definition extends Kubernetes with an API type. MemoryCell is an X-Ray custom resource. CRDs define the resource schema; custom resources are the actual objects persisted by the Kubernetes API, normally backed by etcd.

The lab uses the **graph snapshot server**, not the full native typed-memory server. Its documented Helm configuration includes:

```text
graph serve-snapshots
-store=cells
-require-token
-embedding-endpoint=http://localhost:8090
-embedding-model=nomic
-embedding-dims=256
```

```mermaid
flowchart TD
    A["Agent / tenant-scoped MCP"] <-->|"remember / recall"| X["X-Ray snapshot server"]
    X <--> I["In-process graph and retrieval indexes"]
    X <--> E["Embedding sidecar: Nomic 256d"]
    X <-->|"Load and persist note/access records"| K["Kubernetes API: MemoryCells"]
    K <--> DB[("etcd")]
    G["Graph snapshots / inline graph or OCI graphRef"] --> X
```

X-Ray's snapshot Cells backend stores one note per cell, with serialized parser.Result data, a vector when available, and metadata used to reconstruct the note. Tenant and agent access records also use cells; only token hashes are stored, not recoverable plaintext tokens. Built maps may be inline data or referenced by digest-pinned OCI artifacts.

The server builds and queries its graph and search indexes in process. Persisting the data does not mean the index lives in etcd. On restart the server can reconstruct the index from persisted records and compatible vectors. The graph and vector index serve different roles: graph edges express relationships, whereas embeddings support semantic similarity. Similarity is not proof of a dependency or causal relationship.

Snapshot notes may contain typed information as attributes, but are not automatically equivalent to the native typed-memory server's facts, events or relationship semantics. Verify the actual MCP tool schema and server mode.

Sources: [X-Ray HelmRelease](https://github.com/den-vasyliev/abox/blob/7de482eb80a02d71a8b0214f555286b952398cee/releases/xray.yaml), [X-Ray graph documentation](https://github.com/triageagent-dev/x-ray/blob/v2.12.0/docs/graph.md), [Cells backend implementation](https://github.com/triageagent-dev/x-ray/blob/v2.12.0/internal/codegraph/cellstore/cellstore.go).

## 7. Remote memory and multi-tenancy

A tenant represents a memory scope. Multiple authorized agents in a tenant share its memory; another tenant should not see it. The lab's token-authenticated server exposes an admin MCP endpoint for creating tenants and agents, and tenant-specific endpoints for memory access.

```mermaid
flowchart LR
    A["Local Always-on Agent"] --> L["Local loopback port"]
    L --> T["Private Codespaces tunnel"]
    T --> F["Kubernetes port-forward"]
    F --> X["X-Ray tenant MCP endpoint"]
    X --> M["mem.lab03-course"]
```

The private tunnel carries the traffic to the remote server while allowing the client to use a literal localhost address. A scoped agent token authorizes the X-Ray request; access to the tunnel does not replace X-Ray authorization. Do not expose the plain HTTP endpoint publicly or reuse an admin token as an agent credential.

The proposed endpoint and live tunnel/auth behavior remain to be verified in Lab 03.

## 8. Three kinds of state and memory portability

| State | Example | Recovery mechanism |
|---|---|---|
| Infrastructure state | Cluster, Deployment, Service | OpenTofu / Kubernetes / Flux configuration |
| Application state | Agent issues, progress, runtime records | Application-specific store and backup |
| Agent knowledge | Notes, graphs, metadata and embeddings | X-Ray backend and graph artifacts |

For X-Ray's snapshot server, the same logical memory can use a local SQLite store or Kubernetes MemoryCells. Both keep writable notes and access records persistently when configured. A previous local in-process server may also have persisted writable snapshots to disk; in-process indexing does not imply all data is volatile.

A container image restores software, not the mutable state accumulated while that software was running. Restoring existing memory may require notes, logical IDs, full metadata and expiry, serialized data, compatible vectors, graph snapshots and external artifacts, plus scoped access configuration. Separate agent application state needs its own backup. Data loss is possible if the entire Codespace or its cluster storage is deleted.

The [One Store, Two Backends ADR](https://github.com/triageagent-dev/x-ray/blob/v2.12.0/docs/adr/071-one-store-two-backends.md) describes portable export/import as a future phase. It explicitly marks universal export/import unimplemented in v2.12.0 and [v2.13.0](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/adr/071-one-store-two-backends.md). Same-backend recovery is a different problem from cross-backend conversion.

The contribution hypothesis is to export **already populated stores** without changing their historic write path. Create data with an unmodified released X-Ray, then implement and test a migration tool. Compare source and restored records, IDs, attributes, graph edges, vectors, expiry, isolation and retrieval. Keep the source unchanged and backup outside the original environment. Do not claim portability until a real round trip succeeds.

These concepts also apply to a future Nomad deployment without requiring Kubernetes as the destination: storage and orchestration are separate decisions.

## 9. Knowledge check — learner reflection

| Question | Learner's understanding | Clarification |
|---|---|---|
| What happens if an X-Ray Pod is deleted? | Reconciliation restores desired state. | Correct: the Kubernetes workload controller replaces the managed Pod; replacement can take time, and availability is not guaranteed during recovery. |
| What happens if the X-Ray process restarts? | Persistent memory survives; earlier local memory was in process. | Correct for successfully persisted records with intact storage. Retrieval indexes are still in process in both modes; distinguish durable notes/snapshots from volatile state and unfinished writes. |
| What happens if the Codespace is deleted? | Memory is lost; portability should solve it. | Correct risk. Recovery requires an independently stored, verified backup; the proposed migration tool is not yet implemented. |
| Why isn't moving a Docker image enough? | Graphs, relationships and nodes must be transferred. | Correct, and include writable notes, vectors, metadata, TTL and the access/agent state needed for equivalent behavior. |

The conceptual knowledge check is complete. The lab's ten reported offline tests and preflight passed; a pre-bootstrap artifact selection failure was corrected. Deployment, authenticated memory operations and backup/restore are separate live experiments, not verified by this lesson.

**Next experiment:** compare a disposable note before and after restarting the X-Ray Pod, then restore it into a fresh instance from a backup of a populated source. Separate observed state from expected recovery.
