# Implemented architecture

The frontend is React/TypeScript with Vite. FastAPI is organized into routers,
services, repositories, models, DTOs, and libraries. Supabase supplies Auth,
PostgreSQL/pgvector, and private PDF Storage. Voyage supplies vectors; Claude
supplies editor conversation and document tool calls. Neither spaCy nor RoBERTa
is required by the implemented pipeline.

```mermaid
flowchart LR
    Browser[React] --> Auth[Supabase Auth]
    Browser -->|JWT| API[FastAPI]
    API --> JWKS[Supabase signing keys]
    API --> DB[Supabase Postgres + pgvector HNSW]
    API --> Voyage[Voyage embeddings]
    API --> Claude[Claude editor tool loop]
    Browser --> Storage[Private resume-pdfs bucket]
    Feeds[Greenhouse / Lever / Ashby / JSearch] --> API
```

## Authentication and upload sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React
    participant Auth as Supabase Auth
    participant API as FastAPI
    participant V as Voyage
    participant DB as PostgreSQL
    participant Files as Private Storage
    User->>UI: Register or sign in
    UI->>Auth: Email/password or Google OAuth
    Auth-->>UI: Session with JWT
    User->>UI: Upload PDF
    UI->>API: PDF with Bearer JWT
    API->>Auth: Resolve signing key through cached JWKS
    Note over API: Verify ES256, issuer, audience, expiration and UUID subject; validate PDF and parse locally
    API->>DB: Store owned resume, text, sections and skills
    opt Voyage configured
        API->>V: Prepared resume text (query mode)
        V-->>API: 1024-dimensional vector
        API->>DB: Store vector and content hash
    end
    API-->>UI: Resume ID and parsed feedback
    UI->>Files: Store PDF at user_id/resume_id.pdf
    Files-->>UI: Success or separate storage error
```

The backend owns its database transaction. The frontend's separate storage call
cannot be atomically committed with that transaction, so it reports partial success.

## Comparison sequence

```mermaid
sequenceDiagram
    participant UI as React Analyze
    participant API as FastAPI
    participant DB as PostgreSQL
    participant V as Voyage
    UI->>API: Selected job ID OR pasted title/description + resume ID
    API->>DB: Load owned resume and validate current vector
    alt Indexed shared job
        API->>DB: Load selected job and exact cosine similarity
    else Pasted description
        API->>V: Job document using the resume vector's model
        V-->>API: Job vector
        Note over API: Compute exact cosine with stored resume vector
    end
    Note over API: 40/30/30 with comparable vectors; pasted fallback 60/40 with null semantic score
    API->>DB: Save owned match and metadata (pasted job stays private)
    API-->>UI: Analysis ID
    UI->>API: Fetch owned analysis detail
    API-->>UI: Scores, keyword evidence and rule-based feedback/requirements
```

For You recommendations reuse stored vectors and retrieve at most 100 candidates;
HNSW has an exact mode and underfilled-result fallback. This is separate from
single-job exact comparison and does not call an LLM per request.

## Editor sequence

The editor sends the block document, message, conversation history, and tagged job
IDs to `POST /api/resumes/{resume_id}/editor/chat`. FastAPI checks ownership, loads
allowed job descriptions, and runs Claude with document-edit tools. Text and edits
stream as server-sent events. The frontend applies/reviews changes. Explicit save
renders a PDF and uploads it through the normal resume flow as a new version.
PDF parsing/rendering and analysis feedback are local deterministic code.

Pasted-analysis semantic availability is optional: missing/stale/model-mismatched
resume vectors, missing credentials, provider errors, and invalid job vectors use
the 60/40 fallback. Indexed matches keep their existing strict vector checks.
