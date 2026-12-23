# Alternatives for maintainers

The desired property is an update of the exact active claim a caller inspected, with a confirmed storage result. All paths still need semantic review of evidence.

| Option | Safety, persistence and replicas | Authority and compatibility | Agent cost, implementation and maintenance |
|---|---|---|---|
| A · fetch, union, upsert | S02/S04 stale loss and rollback even on one process. Async. Requires coordination of all writers | Existing scopes and schemas | Cheap acknowledgement, full payload, host must serialize. Lowest server cost |
| B · Kubernetes replacement | D enforces a single-object precondition across writers. Caller handles 409. Later blind replacement still wins | Cluster RBAC exceeds typical Native permissions. Bypasses Native validation | GET/PUT, full object and CR knowledge. Good administrative control, poor general agent API |
| C · candidate append | Durable cross-process CAS in tested slice, conservative conflicts. S13 and deadline gaps | New narrow tool, full write only, selective persisted read | Short request, full object response. Extra storage reads and duplicate validation. Maintenance burden includes an ADR exception |
| D · optional upsert condition | Could share CAS across correction and replacement if exact-ID, update-only and synchronous. Must resolve pending writes | Additive argument but two modes, broader authorization and lifecycle review | More client fields and risk of stale text. Highest branching cost in current handler |
| E · dedicated conditional update | Explicit authoritative API and conflict result, compatible with shared conditional persistence if designed first | Separate scope and field allowlist possible. Extra tool and client branching | Higher initial cost, smaller long-term duplication if several use cases emerge. No measured speed claim |
| F · documentation and tests | Records hazards and safe coordination assumptions. No additional runtime protection | No change to permissions or existing clients | Cheapest to adopt and maintain. No performance overhead |

**Choose F now.** Preserve explicit replacement and add the deterministic queued-payload regression. Compare E with a restricted C only after defining how participating cells exclude or resolve outstanding legacy writes. If maintainers require the served-copy rule without exceptions, an internal revision-aware persistence contract must come first. A generic upsert switch alone leaves the queue problem intact. For trusted administrators B already supplies the storage primitive. No basis yet for paying for a permanent extra public tool.
