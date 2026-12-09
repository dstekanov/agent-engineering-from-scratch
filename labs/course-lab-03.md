# Course Lab 03 — Remote Agent Memory with X-Ray

**Course:** Always-on Agents  
**Date:** December 8, 2026  
**Status:** Required tasks completed; ready for submission.  
**Implementation and evidence:** [Lab 03 report](https://github.com/dstekanov/alwayson-agent/blob/3c17045170c3f0067675990fca994e8eb1f9db1c/docs/lab03-report.md)  
**Previous lab:** [Lab 02](course-lab-02.md)

## Assignment

| Task | Result |
|---|---|
| Deploy instructor abox infrastructure | PASS — GitHub Codespaces, three KinD nodes, all ten HelmReleases Ready |
| Configure multi-tenancy authentication | PASS — tenant_create and agent_create |
| Connect an agent to remote memory | PASS — two agent flags and scoped bearer token |
| Remember / analyze / forget | PASS — observed writes, accepted reflection, verified deletion |
| Share experience with existing memory tooling if applicable | Optional; not a mandatory benchmark |

## Architecture

```mermaid
flowchart LR
    E["Local Kubernetes shop"] --> A["Always-on Agent"]
    A --> T["Private SSH tunnel"]
    T --> X["X-Ray in Codespaces"]
    X --> C["Service catalog"]
    X --> M["Tenant memory"]
    M --> S["MemoryCell persistence"]
```

## What I learned

- A GitOps release may fail because a referenced chart is no longer available. A narrowly scoped EGO chart correction restored readiness; [contribution branch](https://github.com/dstekanov/abox/tree/fix/ego-chart-0.10.3) prepared, upstream PR submission not confirmed.
- A tenant is an access boundary, not a materialized graph. First remember creates the notes map. The agent's prompt loader correctly stops on lookup failure instead of assuming absence.
- The service catalog is a separately built artifact, required for service lookup. A snapshot has an embedding fingerprint; same dimensions and node count are insufficient for compatibility.
- Observations and reflection are distinct. The synthetic broken image generated remote event and issue memories, while the reflection summary was accepted but no reflection memory was written. A disposable note was forgotten and verified absent by node lookup.
- Follow-up reflection diagnostics made the rejection observable: three proposed writes returned `bad_evidence`. The gate stayed fail-closed; projection/prompt alignment is a follow-up hypothesis, not a demonstrated fix.
- Remote UI and MCP are accessible through the same verified loopback SSH tunnel. A scoped token can sign into the graph UI.

The detailed experiment, configuration, provenance and limitations are in the linked implementation report. Future exploration of X-Ray's typed-memory API, document indexing and portability is not an extra lab requirement.

Next: [X-Ray research](../lessons/05-xray-memory-model-and-retrieval.md).
