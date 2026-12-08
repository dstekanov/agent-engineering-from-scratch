# Lesson 05 — X-Ray: Memory Models and Retrieval

This is the start of a focused study after Lab 03. The goal is understanding the engine, not just connecting an MCP client, and transferring verified findings to a QA agent. Use synthetic public data for experiments; no employer records.

## 1. Two memory surfaces

Read the [v2.13.0 README](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/README.md) and [SDK](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/sdk.md). This is a pinned research reference, not a claim about the latest release.

| Surface | Unit | Example tools |
|---|---|---|
| Snapshot/tenant graph, as in Lab 03 | Memory nodes in mem.<tenant> and built graph maps | remember, recall, forget, search_graph, get_graph_node |
| Native authored memory | Typed MemoryCell with kind, subject, tags, origin, status, evidence and links | upsert_memory, search_memory, fetch_memory, refute_memory, expire_memory |

Do not assume the native tools are exposed by the Lab 03 serve-snapshots endpoint. Discover the live tool contract before use. Native memory and derived graph maps can coexist in the native server; persistence support differs by mode and version.

## 2. A document-oriented memory experiment

A course participant reported splitting long policies into sections, adding metadata (area/doc/pair), prefixing sections with short descriptions and grouping display regions by kind + tag. They reported over 90% accurate answers; their corpus, evaluation set, baseline and exact ingestion code were not supplied. Treat the outcome as a hypothesis to test, not a benchmark.

The verified [ADR-035](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/adr/035-ui-category-taxonomy.md) defines domain display categories by kind and optional tag. Tags allow the same stable_fact kind to appear in different regions. The native schema has UI categories in a system_configuration MemoryCell; it does not define the student's documents manifest. The latter may be a custom ingestion layer. UI grouping alone is not a retrieval algorithm.

```mermaid
flowchart LR
    D["Source documents"] --> S["Sections / summaries / metadata"]
    S --> C["Authored cells"]
    C --> I["Lexical + embedding index"]
    I --> R["Retrieve relevant candidates"]
    R --> F["Fetch full evidence"]
    F --> A["Grounded answer"]
    C --> U["UI categories: kind + tag"]
```

For QA, source documents may become stable facts, observed CI results events, recurring verified failure signatures operational patterns, and uncertain root causes hypotheses. A category such as Payments is a domain tag, not the same axis as epistemic kind. Evidence and human authority must be preserved. A QA test failure does not by itself establish a product defect.

## 3. Research sequence

| Module | Question / practical result |
|---|---|
| 1. Data model and server modes | Inspect live tools and MemoryCell schema; distinguish typed items, graph nodes, scope, subject, provenance, tags and links. |
| 2. Ingestion and taxonomy | Build a small synthetic QA corpus with known sections, source refs and area/doc tags; compare raw chunks to heading-aware chunks with summaries. |
| 3. Retrieval internals | Trace keyword, semantic embeddings, HNSW, scoring, filtering, result limits and full-content retrieval in source; measure retrieval against labeled questions. |
| 4. Memory lifecycle | Trace create, dedup/update, expire, refute, supersede and evidence links; test observed facts versus hypotheses. |
| 5. Persistence and portability | Follow actual SQLite/cells and snapshot formats; investigate export/import of already populated stores with source preserved. |
| 6. QA transfer | Map the evidence contract into the chosen memory surface; validate source provenance, read/write constraints, retrieval and end-to-end incident analysis. |

First exercise: inspect the existing snapshot endpoint and native API contracts without changing the healthy Lab 03 cluster. Then build a separate synthetic corpus for the selected mode. Define questions and expected section IDs before indexing. Compare retrieval hit rate and answer correctness separately; no target accuracy is presumed.

## Primary sources

- [ADR-020 associative memory](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/adr/020-associative-memory-architecture.md) (read supersession notes).
- [ADR-035 category taxonomy](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/adr/035-ui-category-taxonomy.md).
- [MemoryCell schema](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/api/v1/memorycell_types.go).
- [Native MCP tools](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/internal/xray/mcpserver.go).
- [Graph tools and tenant memory](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/graph.md).
- [ADR-071 persistence](https://github.com/triageagent-dev/x-ray/blob/v2.13.0/docs/adr/071-one-store-two-backends.md) — phases 1 and 3 implemented for serve-snapshots, phases 2 and 4 not built.

No new benchmark or native-mode deployment has been performed yet. Results will be added as experiments are run.
