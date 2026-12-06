# Course Lab 02 — Building an Always-on Agent

**Course:** Always-on Agents  
**Study period:** December 2–6, 2026  
**Implementation:** [alwayson-agent](https://github.com/dstekanov/alwayson-agent)  
**Published lab snapshot:** [2c14124](https://github.com/dstekanov/alwayson-agent/commit/2c141246d32ba6a35a4b0636b8bbf91e8082c557)  
**Previous lab:** [Course Lab 01](course-lab-01.md)

This lab moves from understanding controllers and agent runtimes to building an agent that continuously observes a real Kubernetes API, interprets events, maintains operational context and supports investigation. These are original learning notes; implementation and operational instructions live in the separate implementation repository.

## 1. Assignment coverage

| Assignment area | Evidence |
|---|---|
| Build an always-on agent following the public Build Skill | [Implementation snapshot](https://github.com/dstekanov/alwayson-agent/tree/2c141246d32ba6a35a4b0636b8bbf91e8082c557) |
| Connect Kubernetes and GitHub MCP servers | [Lab report: MCP calls](https://github.com/dstekanov/alwayson-agent/blob/2c141246d32ba6a35a4b0636b8bbf91e8082c557/docs/lab02-report.md#mcp-calls) |
| Investigate the correct Agent Substrate atecontroller image | Public release and registry manifest identified; actual target workload version remains unverified |

The [reference Build Skill](https://github.com/triageagent-dev/alwayson/blob/62aaf8a03bf51bdeebd91e55744934779d35d4ca/skills/build-always-on-agent/SKILL.md) describes 15 implementation slices. External Kubernetes and GitHub MCP integration extends that sequence for the course assignment.

## 2. Architecture: from a controller to an agent

An always-on agent does not require an LLM to run continuously. A deterministic process watches the environment, maintains state, and invokes a model when an event or investigation warrants it.

```mermaid
flowchart TD
    K["Kubernetes API"] --> I["Event informer"]
    I --> D["Filter and deduplicate"]
    D --> A["Event analyzer"]
    A --> C["X-Ray service catalog"]
    A --> M["X-Ray observed memory"]
    C --> A
    A --> S["Issue store"]
    A --> L["Decision model"]
    L --> S
    S --> R["Reflection loop"]
    M --> R
    C --> R
    R --> M
    R --> H["Health summary"]
    S --> T["Read-only tools / MCP"]
    H --> T
    C --> T
    T --> U["Web UI / Chat / Voice"]
    E["External Kubernetes and GitHub MCP"] --> U
```

| Component | Responsibility |
|---|---|
| Controller | Observe Kubernetes events and keep the watch alive |
| Analyzer | Resolve the affected service, record evidence and open or append issues |
| Decision model | Review initial severity for a new issue |
| Reflection | Review the workspace, synthesize findings and propose useful knowledge |
| X-Ray | Supply service and dependency context; store and retrieve memory |
| MCP | Expose tools across process boundaries |
| UI and chat | Let a human inspect state and investigate without modifying infrastructure |

Unlike the desired-state controller from Lab 01, this controller primarily observes and interprets. It is not an automatic remediation operator.

## 3. Kubernetes event ingestion

A shared informer lists existing objects, synchronizes its local cache and watches subsequent API changes. It does not need to poll the entire cluster every few seconds.

The lab watches `events.k8s.io/v1`. An Event has a reason, type, note, regarding object and potentially a series count. The event is a signal about an observation, not a durable record of every individual occurrence or proof of root cause.

Repeated events can overwhelm an agent. Deduplication and issue aggregation solve different problems:

- Event deduplication suppresses repeated equivalent signals within a time window.
- Issue aggregation groups relevant observations into an operational case.
- A model does not need to classify every repeated warning.

```mermaid
sequenceDiagram
    participant K as Kubernetes API
    participant C as Controller
    participant A as Analyzer
    participant X as X-Ray
    participant S as Issue store
    participant L as Decision model
    K->>C: Warning Event
    C->>A: Deduplicated observation
    A->>X: Resolve affected service
    X-->>A: Service context
    A->>X: Remember observation
    A->>S: Open or append issue
    opt New issue eligible for decision
        A->>L: Event evidence
        L-->>A: Severity verdict
        A->>S: Apply bounded adjustment
    end
```

A service catalog is important: an event about a Pod must be mapped to the intended service. An unresolved object or unknown blast radius is not evidence that the system is healthy.

### Severity and blast radius

Blast radius represents potential impact, not necessarily observed customer harm. In the reference, catalog-based thresholds produce an initial severity. The decision model receives event evidence without the initial severity or blast radius, so it can provide a separate judgment. The controller limits the adjustment to one severity level and retains the initial value on model failure.

Illustrative reference thresholds: warning at 0.2 and critical at 0.5. These are configurable policy choices, not universal reliability metrics.

## 4. Memory: graphs, observations and retrieval

The lab distinguishes a service map from the agent's changing observations.

```mermaid
flowchart LR
    J["Service catalog JSON"] --> B["Build service-map snapshot"]
    P["Source repository"] --> G["Optional code-graph snapshot"]
    B --> X["X-Ray"]
    G --> X
    N["Nomic embedding server"] --> X
    A["Always-on agent"] -->|"remember / recall"| X
    X --> C["Catalog and dependencies"]
    X --> M["Operational notes"]
```

| Concept | What it represents |
|---|---|
| Service catalog | Named components, ownership, tier, declared dependencies and impact metadata |
| Code graph | Symbols, files and their relationships, built from source code |
| Observed memory | Facts and events recorded from actual signals |
| Derived memory | Findings or patterns synthesized from evidence |
| Embeddings | Numeric representations used for semantic similarity search |
| Snapshot | Portable graph data and its search index |

Embeddings support retrieval; similarity alone does not prove a dependency or root cause. The catalog can provide graph relationships, while operational notes supply historical context.

X-Ray supports different server modes. A writable graph snapshot server exposes the graph and note-oriented tools used by this lab. The typed memory server works with memory items such as MemoryCells and can register graph snapshots as mental maps. Tool availability depends on the actual version, mode and endpoint; check MCP discovery instead of assuming the APIs are identical.

The local implementation used a writable snapshot server and a Nomic embedding endpoint. The embedding model returned 768 dimensions; the graph configuration used 256. The service map contained three synthetic services and one declared dependency. This was a real memory backend, not a claim that three application workloads were deployed.

The local-to-remote memory transition and authenticated tenant isolation are subjects of the next course lab. They are not claimed as completed here.

## 5. Decision, reflection and agent loops

The decision model and reflection model solve different problems. A decision is a narrow classification triggered by a new issue; reflection reviews a broader state over time.

```mermaid
flowchart TD
    T["Scheduled check or material issue change"] --> F["Snapshot current facts"]
    F --> P["Load reflection prompt from memory"]
    P --> L["LLM turn"]
    L --> Q{"Tool call or terminal result?"}
    Q -->|"Investigation tool"| E["Read issues, events, dependencies or memory"]
    E --> L
    Q -->|"submit_reflection"| V["Validate result against facts"]
    V -->|"Valid"| H["Publish health summary; apply permitted memory actions"]
    V -->|"Invalid or unavailable"| D["Report failure or deterministic fallback"]
```

Important implementation lessons:

- Tools give the model access to state that was not in its initial prompt. The harness owns tool execution, response handling and termination.
- A scheduled reflection can become stale immediately after a new issue opens. An issue-change trigger with debounce is useful alongside periodic scheduling.
- A health summary is not the source of truth. Live issue counts and freshness remain visible independently of generated text.
- A valid reflection can produce zero memory writes. Relevance and evidence matter more than accumulating notes.
- The prompt can be stored and loaded from memory, allowing a reviewed configuration to evolve without recompiling the binary.
- Normal timeouts, finite agent-loop termination and cancellation are reliability controls. Additional spending quotas are a separate operational policy.
- Usage metrics must distinguish actual reported tokens, estimates and unavailable measurements. An API error without usage metadata is not evidence of zero consumption.

## 6. MCP and evidence-based investigation

MCP connects an agent host to tool servers. The host discovers the available tools and their schemas; the model selects a tool, while the host executes the call and returns the result. The protocol does not automatically make a server's data trustworthy or authorize every advertised operation.

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent host
    participant L as LLM
    participant K as Kubernetes MCP
    participant G as GitHub MCP
    U->>A: Investigate an image failure
    A->>L: Question and available tool schemas
    L->>A: Inspect workload
    A->>K: Read pods / events
    K-->>A: Observed runtime facts
    A->>L: Tool result
    L->>A: Check upstream release
    A->>G: Read release and source
    G-->>A: Published release evidence
    A->>L: Tool result
    L-->>A: Evidence-based answer or uncertainty
    A-->>U: Findings and limitations
```

For an image investigation, separate the declared Deployment image, the image actually reported by a running container, the upstream release tag and the immutable registry digest. The latest public release is not necessarily the deployed version. A missing workload or inaccessible source must be reported as missing evidence, not replaced with a guess.

The lab's read-only chat investigation located the public `atecontroller:v1.0.1` release image and the associated registry manifest. It did not find that workload in the authorized local cluster. See the [image evidence and limitation](https://github.com/dstekanov/alwayson-agent/blob/2c141246d32ba6a35a4b0636b8bbf91e8082c557/docs/lab02-report.md#atecontroller-image).

## 7. Experiments and engineering lessons

| Experiment | Learning |
|---|---|
| Kubernetes API with controlled Warning events | Verified event ingestion, issue creation and real model decisions without requiring a full application stack |
| Local X-Ray memory and restart | Verified note retrieval and persistence in exercised local scope |
| Reflection against active issues | Found model timeouts and failures that scripted tests alone could not reveal |
| Reference comparison and model substitution | The same HTTP 504 occurred with the reference client; `gemini-3-flash-preview` completed reflection while `gemini-3.8-flash` was failing in the final active-issue tests |
| Embedding endpoint outage and recovery | Memory retrieval failures were linked to the unavailable embedder; direct search and recall recovered after restart |
| Read-only external MCP investigation | Verified real Kubernetes and GitHub tool calls; missing runtime evidence prevented a definitive deployed-image answer |

The published implementation is a learning build, not a production-certified system. Its reported final Go regression tests, vet and build passed. The detailed [lab report](https://github.com/dstekanov/alwayson-agent/blob/2c141246d32ba6a35a4b0636b8bbf91e8082c557/docs/lab02-report.md) and [build log](https://github.com/dstekanov/alwayson-agent/blob/2c141246d32ba6a35a4b0636b8bbf91e8082c557/docs/build-log.md) contain the commands and evidence; these local tests were not independently rerun for this write-up.

The final reflection check used both the reference prompt and the stored prompt, with valid submissions and no forced memory writes. Direct recall succeeded; the model did not invoke recall in those final passes. Full microphone interaction and the real workload failure/recovery demonstration remain separate follow-up experiments.

**The main engineering lesson:** establish a working reference baseline before adding production-hardening mechanisms. Every extra constraint or abstraction should solve a demonstrated problem. Real integration tests and controlled comparisons are more informative than adding complexity to satisfy hypothetical requirements.

## 8. Applying the concepts to QA: QA Triage Agent

In parallel, I am building a QA Triage Agent to apply the same architectural ideas to automated test failures rather than Kubernetes warnings.

```mermaid
flowchart LR
    F["Test execution / reports"] --> N["Evidence normalizer"]
    N --> J["Versioned evidence contract"]
    J --> A["QA Triage Agent"]
    A --> C["Failure cases and classification"]
    C --> R["Reflection and investigation"]
    M["Memory and dependencies"] <--> R
    R --> H["Human QA engineer"]
```

The foundation has been exercised with synthetic evidence. The next step is to agree on the evidence contract, normalize one test framework's reports and evaluate the agent against independently labeled failures. The goal is useful, evidence-backed triage, not replacing engineering judgment.

I plan to measure classification correctness, evidence-supported root-cause findings, abstention, false confidence, investigation time and cost per useful outcome. Real-world evaluation and production use remain future work. No employer source code, test data or internal implementation details are included in these public notes.

## 9. Knowledge check

- Why can an always-on agent spend most of its time waiting rather than calling an LLM?
- How does an informer differ from polling and why are duplicate signals expected?
- Why should severity classification and reflection be separate?
- What is the difference between a service catalog, code graph and operational memory?
- Why does an available MCP tool not automatically imply permission to execute it?
- How would you distinguish an embedding outage from a model-provider failure?
- What evidence would prove that a particular container image is actually deployed?
- When is a reflection pass with no memory writes the correct outcome?

## Sources

- [Always-on reference implementation (62aaf8a)](https://github.com/triageagent-dev/alwayson/tree/62aaf8a03bf51bdeebd91e55744934779d35d4ca) and [Build Skill](https://github.com/triageagent-dev/alwayson/blob/62aaf8a03bf51bdeebd91e55744934779d35d4ca/skills/build-always-on-agent/SKILL.md).
- [X-Ray v2.12.0](https://github.com/triageagent-dev/x-ray/releases/tag/v2.12.0) and [graph documentation](https://github.com/triageagent-dev/x-ray/blob/v2.12.0/docs/graph.md).
- [Kubernetes controllers](https://kubernetes.io/docs/concepts/architecture/controller/) — continuing the study from Lab 01.
- [Kubernetes MCP server](https://github.com/containers/kubernetes-mcp-server) and [GitHub MCP server](https://github.com/github/github-mcp-server).
- [Agent Substrate v1.0.1](https://github.com/agent-substrate/substrate/releases/tag/v1.0.1).
- [My Lab 02 implementation and test evidence](https://github.com/dstekanov/alwayson-agent/tree/2c141246d32ba6a35a4b0636b8bbf91e8082c557).

Original learning notes and diagrams prepared with AI assistance. Private course materials are not redistributed.
