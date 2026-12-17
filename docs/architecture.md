# Architecture

```mermaid
flowchart LR
    Monitor[Monitoring system] -- signed webhook --> API
    UI[React interface] -- HTTPS --> API[FastAPI]
    API --> DB[(PostgreSQL + pgvector)]
    API -- jobs --> Queue[(Redis)]
    Queue --> Worker[Celery worker]
    Worker --> DB
    Worker --> Gemini[Gemini API]
    API --> Gemini
```

## Layers

| Folder in `backend/app` | Responsibility |
|---|---|
| `api` | HTTP, authentication, validation |
| `services` | Business rules |
| `data` | Models and queries |
| `llm` | Model provider behind an interface |
| `retrieval` | Extraction, chunking and hybrid search |
| `agent` | Tool loop and allowed actions |
| `execution` | Simulated actions |
| `workers` | Background jobs |

## From alert to action

```mermaid
sequenceDiagram
    participant M as Monitor
    participant A as API
    participant W as Worker
    participant G as Gemini
    participant P as Person
    M->>A: Signed alert
    A->>W: Investigate
    loop up to 6 steps
        W->>G: Alert and tool results
        G-->>W: Tool call
    end
    W->>A: Proposal with citations
    P->>A: Approve or reject
    A->>W: Execute once (simulated)
```

## Investigation states

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running
    running --> proposed
    running --> no_action
    running --> failed
    proposed --> approved
    proposed --> rejected
    proposed --> expired
    approved --> executing
    executing --> executed
    executing --> execution_failed
```

## Failure handling

- In background jobs, temporary model errors (rate limits, server errors, lost connections) are retried with increasing delays. In the chat the user is asked to try again.
- Permanent errors mark the job as failed with a message safe to show.
- Jobs are acknowledged after they finish, and processing is idempotent.
- Row locks serialize simultaneous decisions on the same proposal.
