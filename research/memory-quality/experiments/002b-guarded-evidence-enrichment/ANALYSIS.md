# Why the two writes differ

## Observed original workflow

Reporting S02, [stock run 1](raw/reporting/S02-1-A.jsonl.gz). The candidate's [legacy path](raw/reporting/S02-1-B.jsonl.gz) exhibited the same result. This is read-modify-write. Both writers computed valid local unions. The second whole-list replacement discarded E2 because it was computed from an earlier read. A lost update is possible even if the server processes these requests one at a time.

```mermaid
sequenceDiagram
    participant A
    participant B
    participant N as Native
    participant K as Kubernetes
    A->>N: Fetch
    N-->>A: E1
    B->>N: Fetch
    N-->>B: E1
    A->>N: Upsert text and E1,E2
    N-->>A: updated
    N->>K: Async replacement
    Note over K: Observer confirms E1,E2
    B->>N: Upsert original text and E1,E3
    N-->>B: updated
    N->>K: Async replacement
    Note over K: Observer finds E1,E3
```

The observer waited for storage before B sent the stale write. An acknowledgement by itself would have been ambiguous. In simultaneous S03, many acknowledged legacy requests instead lost a storage race. Counting those as previously persisted loss would overstate the evidence.

## Observed guarded workflow

Reporting S02, [guarded run 1](raw/reporting/S02-1-C.jsonl.gz). Labels r0–r2 denote distinct opaque revisions. A fresh read binds retry intent to the current claim. In [S04](raw/reporting/S04-1-C.jsonl.gz), the fresh read showed 30 minutes, so the client withheld the old contribution.

```mermaid
sequenceDiagram
    participant A
    participant B
    participant N as Native
    participant K as Kubernetes
    A->>N: Fetch persisted
    N->>K: GET
    N-->>A: E1, r0
    B->>N: Fetch persisted
    N->>K: GET
    N-->>B: E1, r0
    A->>N: Append E2 if r0
    N->>K: GET then conditional update
    K-->>N: E1,E2 committed
    N-->>A: E1,E2, r1
    B->>N: Append E3 if r0
    N->>K: GET
    N-->>B: revision_conflict
    B->>N: Fetch persisted
    N->>K: GET
    N-->>B: E1,E2, r1
    Note over B: Recheck identity, active state and meaning
    B->>N: Append E3 if r1
    N->>K: GET then conditional update
    K-->>N: E1,E2,E3 committed
    N-->>B: E1,E2,E3, r2
```

## Source-backed interpretation

[Legacy MCP](https://github.com/dstekanov/x-ray/blob/5a5057e05a40fc668aa3f39f95b26dc6b66476fd/internal/xray/mcpserver.go#L409-L429) launches persistence asynchronously. [Persist](https://github.com/dstekanov/x-ray/blob/5a5057e05a40fc668aa3f39f95b26dc6b66476fd/internal/xray/cellsync.go#L564-L651) chooses a version after intent is formed. A local lock cannot compare the client's original snapshot. Adding a guard to a separate tool leaves this path unchanged.

[Guarded code](https://github.com/dstekanov/x-ray/blob/5a5057e05a40fc668aa3f39f95b26dc6b66476fd/internal/xray/evidence_update.go) uses optimistic concurrency control. It derives an opaque precondition from UID and resourceVersion and checks an uncached read. Conditional Kubernetes Update is the compare-and-swap for a changed object. A competing write between GET and PUT can still cause a conflict. The server reports that conflict to the caller. A successful change returns persisted evidence. A lost response requires a new read even when the write committed.

Idempotency describes the stored result. Repeating a reference with a current token is a successful no-op, while replay with an old token can fail. Neither case adds a duplicate. Claim applicability remains a caller judgment. Here it was a deterministic check against a known statement. A valid token also permitted irrelevant support in original S16.

## What remains uncertain

The reporting fixture creates its target via SDK before guarded writes. Original S03 used an admin-created target and its ordinary mirror converged. [Mirror](https://github.com/dstekanov/x-ray/blob/5a5057e05a40fc668aa3f39f95b26dc6b66476fd/pkg/memstore/store.go#L591-L673) protects apparent pending local changes, comparing timestamps and previously seen versions. An SDK seed with subsecond timestamps and a missed or delayed initial observation could explain a stale ordinary read. These traces do not establish the internal event order. Instrument the pending generation and watch sequence before attributing cause. An independent reader saw authoritative contents. Ordinary read agreement is a distinct property.

A newly read token cannot tell the caller which proposition a piece of evidence supports. An elapsed clock deadline need not alter an object revision. A late unguarded writer can still commit a replacement. These are different limits and need separate decisions. See [source review](ARCHITECTURE-REVIEW.md) and [alternatives](ALTERNATIVES.md).
