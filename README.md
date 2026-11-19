# JobFit

JobFit is a resume analysis, job recommendation, and resume editing application.
Users upload a PDF, browse or search job postings, compare a resume with a selected
posting or a pasted job description, and optionally tailor a new resume version
with Claude. Career-field selection is not implemented.

## Implemented features

- Supabase Auth registration, email/password login, and Google sign-in.
- Authenticated PDF upload with a 5 MB size limit, PDF signature checks, and a
  10-page parsing limit. PyMuPDF extracts text; rule-based code detects sections,
  skills, projects, education, and experience.
- Rule-based strengths, improvements, keyword evidence, and job requirement
  checks for tracked skills, degrees, and experience durations.
- Keyword, TF-IDF, and Voyage embedding comparison for both selected postings
  and pasted descriptions. Comparable vectors use 40% keyword, 30% TF-IDF, and
  30% semantic scoring. Pasted analyses fall back to 60% keyword / 40% TF-IDF
  with a null semantic score when comparable vectors are unavailable. Scores
  express similarity, not hiring probabilities.
- Greenhouse, Lever, and Ashby job ingestion; optional JSearch live refreshes.
- Personalized recommendations using stored vectors, pgvector HNSW candidate
  retrieval, and combined-score ranking. Saved jobs and analysis history.
- Claude resume editing with streamed changes, live preview, change review,
  version restoration, undo, PDF export, and saving a new resume version.
  The original is retained. With a selected job the initial prompt requests
  tailoring; otherwise it requests general cleanup.

Analysis feedback and requirement checks are deterministic rules. Claude is used
in the resume editor; it does not generate the saved comparison score or the
analysis feedback panels. Extraction does not use spaCy or RoBERTa.

Requirement checks are partial: recognized skills, degrees and explicit years
are not a checklist of every qualification. Whole-document embedding similarity
does not verify production experience, seniority, collaboration or AI-assisted
development. Unrecognized headings can lose required/preferred context, and
suggestions can put a nice-to-have ahead of an unmet core qualification. See
[known limitations](docs/limitations.md) before interpreting a match score.

## Architecture and data handling

```mermaid
flowchart LR
  UI[React frontend] --> Auth[Supabase Auth]
  UI -->|Bearer token| API[FastAPI]
  API -->|JWT verification| JWKS[Supabase JWKS]
  API --> DB[Supabase PostgreSQL + pgvector]
  API -->|Create vectors| Voyage[Voyage embeddings]
  API -->|Editor chat and tools| Claude[Anthropic Claude]
  UI -->|Authenticated PDF upload/download| Storage[Private Supabase Storage]
  ATS[ATS providers and JSearch] --> API
```

The backend stores extracted text, sections, skills, embeddings, jobs, and analysis
results in PostgreSQL. The frontend also stores original and edited PDFs in the
private `resume-pdfs` Supabase bucket at `<user_id>/<resume_id>.pdf` for preview and
download. Storage uses account-scoped policies. The backend parses PDF bytes but
does not store the original PDF in a database column; multipart uploads may spool
to temporary disk. If PDF storage fails after analysis data was saved, the UI
reports the partial success. Resume deletion removes the stored PDF and database
resume through the application's deletion flow.

Resume embedding input excludes the header and redacts email, phone, and URL
patterns. Editor requests include the current document, conversation, and tagged
job descriptions. Never put database credentials or provider API keys in frontend
variables. The frontend's Supabase anon key is used with Auth and RLS policies.

See [architecture and sequences](docs/architecture/system.md),
[functional requirements and traceability](docs/requirements/functional-requirements.md),
[non-functional requirements](docs/requirements/non-functional-requirements.md),
and [user stories](docs/requirements/user-stories.md).
See the [security review](docs/security-review.md) for checked controls,
configured database observations, pending migration and unverified boundaries.

## Repository structure

```text
backend/
  main.py                 FastAPI entry point
  config/                 Validated environment settings
  auth/                   Supabase JWT verification
  routers/                HTTP endpoints
  services/               Upload, matching, ingestion, embeddings, editor workflows
  repositories/           Database access
  models/                 SQLAlchemy mappings
  dtos/                   Request/response schemas
  libraries/              Parsing, scoring, provider adapters, document operations
  scripts/                Ingestion, backfill, database and vector diagnostics
  tests/                  Unit, HTTP, parsing, and opt-in database integration tests
frontend/
  src/pages/              React routes
  src/components/         Reusable UI and editor components
  src/hooks/              Loading and editor orchestration
  src/services/           API, Supabase, storage, and request deduplication
  src/utils/              Document change tracking and other pure helpers
  tests/                  Utility and DOM component/integration tests
supabase/migrations/       Timestamped SQL schema and storage-policy migrations
docs/                     Requirements, architecture, deployment, and test plans
```

The backend is organized by layer. It starts with `uvicorn main:app`, not
`backend/app/main.py`. Database migrations live under `supabase/migrations/`;
there is no Alembic migration workflow in this repository.

## Local setup

Use a current supported Node.js release (Node 22.12+ or Node 24/25) and a Python
version compatible with the pinned backend dependencies. The development suite
has been run with Python 3.14. Docker is optional for containerized local services.

From the repository root:

```sh
cp .env.example backend/.env
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

Fill in `backend/.env` before starting. The API is at `http://localhost:8000`;
interactive endpoint documentation is at `http://localhost:8000/docs`.

In a second terminal:

```sh
cd frontend
npm install
npm run dev
```

Configure the frontend environment, then open the URL printed by Vite (normally
`http://localhost:5173`). Database schema and the private PDF bucket must exist.
Apply timestamped migrations to a disposable local/staging database through the
Supabase CLI; review hosted changes before applying them. Do not reset a hosted
project. See [backend deployment](docs/deployment/backend.md).

## Environment variables

Backend (`backend/.env`, ignored by Git):

```dotenv
DATABASE_URL=YOUR_SUPABASE_POSTGRES_CONNECTION_STRING
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_JWKS_URL=https://YOUR_PROJECT.supabase.co/auth/v1/.well-known/jwks.json
CORS_ORIGINS=["http://localhost:5173"]
VOYAGE_API_KEY=
ANTHROPIC_API_KEY=
JSEARCH_API_KEY=
RECOMMENDATION_SEARCH_MODE=hnsw
RECOMMENDATION_HNSW_EF_SEARCH=400
```

- Voyage is required to create resume/job vectors. Without it, uploads and
  ingestion still save data but skip vectors. Indexed-job comparisons require a
  usable resume vector. Pasted descriptions remain analyzable with a 60/40
  keyword/TF-IDF fallback and null semantic score when vectors are unavailable.
  Fallback reason and scoring version are recorded with the saved analysis.
- Anthropic enables editor chat. Without it, preview, manual editing, PDF export,
  and save remain available. `ANTHROPIC_MODEL` overrides the configured default.
- JSearch is optional; stored/local job search works without it.
- `VOYAGE_MODEL` defaults to `voyage-4-lite`; vectors use 1,024 dimensions. Pasted
  descriptions use semantic scoring only when the stored resume model matches
  the configured model and its content hash is current.

Frontend (`frontend/.env.local`, ignored by Git):

```dotenv
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=https://YOUR_PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=YOUR_PUBLIC_ANON_KEY
```

Enable Google sign-in and allowed redirect URLs in the matching Supabase project.
Real secrets belong in local or hosting environment settings, not committed files.

## Jobs, embeddings, and indexing

From `backend/`, after schema setup:

```sh
python -m scripts.ingest_jobs --only ashby --limit 2
python -m scripts.embed_jobs --limit 1000
python -m scripts.create_vector_index
```

New or changed jobs are embedded during ingestion when Voyage is configured.
HNSW indexes are maintained by PostgreSQL as embeddings change. For a populated
hosted database, create the index concurrently before applying the matching schema
migration. Use `RECOMMENDATION_SEARCH_MODE=exact` to explicitly bypass ANN.
HNSW recommendations retry exact search when the shortlist is underfilled.

See [matching behavior](docs/deployment/matching.md) and
[vector index investigation and rollout](docs/deployment/vector-index-investigation.md).
Ingestion scheduling and deployment hosting are operational choices; this repo
does not implement automatic application submission to employers.

## Testing

Backend:

```sh
cd backend
python -m pytest -q -rs
```

Provider calls are mocked. Database-dependent tests explicitly skip when
`TEST_DATABASE_URL` is unset. Set it only to a disposable local Supabase test
database with all migrations applied; non-loopback targets are rejected. Tests insert/delete fixtures and do not
verify real provider credentials or deployed Google sign-in.

Frontend:

```sh
cd frontend
npm test
npm run lint
npm run build
```

Frontend tests cover request deduplication, document change tracking, editor
prompt/target behavior, and analysis form routing/errors using DOM components
and mocked API boundaries. They do not replace real browser acceptance testing.
See [test plan and manual acceptance cases](docs/testing/test-plan.md). Automated
browser end-to-end coverage and production-provider tests are not claimed.
No GitHub Actions workflow is currently committed; run these checks before PR review.
The [November 19 release checks](docs/testing/release-2026-11-19.md) record the
local database suite, hosted Storage isolation checks and real-browser demo.

## Contributing

Keep changes reviewable, run relevant checks, and update documentation when
behavior changes. Use isolated branches, open a pull request, and review changes
before merging. Never commit `.env` files or provider/database credentials.

## Team

| Member       | Role                         |
| ------------ | ---------------------------- |
| Bryan        | Backend / API routes / NLP   |
| Quinn Nguyen | Database                     |
| Aidan Ross   | Database / Integration       |
| Taj Raysun   | Frontend                     |
| Gustavo      | ML / NLP                     |

Team roles may overlap depending on project requirements.

---

## License

This project was developed as a university capstone project.

Additional licensing information will be added if the project is released publicly.
