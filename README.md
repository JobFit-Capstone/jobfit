# JobFit

JobFit is a resume analysis, job recommendation, and resume editing application.
Users upload a PDF, browse or search job postings, compare a resume with a selected
posting or a pasted job description, and optionally tailor a new resume version
with Claude. Career-field selection is not implemented.

## Live demo and user manual

- **Live app:** https://jobfit-beta.vercel.app
- **User manual video:** [JobFit-User-Manual.mov](https://github.com/JobFit-Capstone/jobfit/releases/download/v1.0.0/JobFit-User-Manual.mov)
  (about 10 minutes; downloads as a .mov file). It walks through signing in, uploading
  a resume, analyzing a job, browsing recommendations, and tailoring a resume with the
  AI editor.
- **Final submission release:** [v1.0.0](https://github.com/JobFit-Capstone/jobfit/releases/tag/v1.0.0)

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
analysis feedback panels. Skill extraction uses spaCy's English tokenizer and a
case-insensitive `PhraseMatcher` with canonical skill aliases. Analysis,
recommendations, skill overlap, and requirement evidence share this extractor.
It uses a blank pipeline with no trained model download; RoBERTa is not used.
See the [comparison and rollout notes](docs/testing/spacy-trial.md).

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
  API -->|Owned PDF upload/delete| Storage[Private Supabase Storage]
  UI -->|Authenticated PDF download| Storage
  ATS[ATS providers and JSearch] --> API
```

The backend stores extracted text, sections, skills, embeddings, jobs, and analysis
results in PostgreSQL. The backend stores original and edited PDFs in the
private `resume-pdfs` Supabase bucket at `<user_id>/<resume_id>.pdf` for preview and
download. The frontend sends PDFs to an authenticated backend endpoint; direct
browser uploads are denied. Storage reads use account-scoped policies, and
upload/deletion locks prevent delayed uploads from recreating deleted PDFs.
The backend parses PDF bytes but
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
cp .env.example .env.local
npm ci
npm run dev
```

Configure the frontend environment, then open the URL printed by Vite (normally
`http://localhost:5173`). Database schema and the private PDF bucket must exist.
Apply timestamped migrations to a disposable local/staging database through the
Supabase CLI; review hosted changes before applying them. Do not reset a hosted
project. See [backend deployment](docs/deployment/backend.md).

## Docker setup

Use Docker Compose 2.24.4 or newer. The base `docker-compose.yml` is the
production configuration: a multi-stage Python 3.11 slim image runs as UID 10001,
with a read-only filesystem, a temporary `/tmp`, no host-published ports, and no
source mounts. Tests, scripts, development dependencies, and env files are excluded
from the image. A reverse proxy on the Compose network must supply TLS and ingress.

For production, copy `.env.example` to `backend/.env.production` and replace the
local URLs, database connection, CORS origins, and keys with production settings.
Use a database connection with the required TLS mode. The env file stays on the
host; it is not baked into the image. Builds require no secrets, but starting the
API requires valid connection/auth settings and applied migrations.

Always select the base explicitly to avoid the automatic development override:

```sh
docker compose -f docker-compose.yml config --quiet
docker compose -f docker-compose.yml build
docker compose -f docker-compose.yml up -d
```

Operational scripts run separately from a checkout with backend dependencies;
they are deliberately absent from the runtime image. See
[backend deployment](docs/deployment/backend.md) for migration and acceptance checks.

For development, plain `docker compose` automatically merges
`docker-compose.override.yml`. That file adds reload, the source mount, a
container-to-host gateway, and loopback-only backend/database port mappings.
Its `backend/.env.docker` replaces the production env file.

Start Supabase Local first using the Supabase CLI (`supabase start`) from the
repository root, then review its migrations. Copy the container template:

```sh
cp backend/.env.docker.example backend/.env.docker
```

Fill server credentials from your local Supabase settings; put only the public
anon key in `frontend/.env.local`. Optional provider keys may remain empty. Then:

```sh
docker compose up --build backend
```

The container template uses `host.docker.internal` to reach Supabase on the host;
the development override supplies the host-gateway mapping for Linux too.
`SUPABASE_URL` also determines the accepted JWT
issuer: confirm it matches your project's token issuer, and make the JWKS and
Storage URLs reachable from the backend container before testing authentication.
Placeholder credentials do not provide a working hosted database or real login.

The `database-only` profile starts plain pgvector PostgreSQL for experiments; it
does not supply the Supabase Auth/Storage services or their schema. Do not use it
as a substitute for Supabase Local or a configured hosted project.

## Environment variables

Backend (`backend/.env`, ignored by Git):

```dotenv
DATABASE_URL=postgresql://postgres:postgres@localhost:54322/postgres
SUPABASE_URL=http://127.0.0.1:54321
SUPABASE_JWKS_URL=http://127.0.0.1:54321/auth/v1/.well-known/jwks.json
SUPABASE_SERVICE_ROLE_KEY=
CORS_ORIGINS=["http://localhost:5173"]
VOYAGE_API_KEY=
VOYAGE_MODEL=voyage-4-lite
EMBEDDING_DIM=1024
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-sonnet-5-5
AI_DAILY_CHAT_LIMIT=10
AI_MAX_ROUNDS=6
AI_MAX_TOKENS=16000
AI_MAX_TOTAL_OUTPUT_TOKENS=30000
AI_MAX_TOTAL_INPUT_TOKENS=200000
JSEARCH_API_KEY=
RECOMMENDATION_SEARCH_MODE=hnsw
RECOMMENDATION_HNSW_EF_SEARCH=400
TEST_DATABASE_URL=
```

- `DATABASE_URL`, `SUPABASE_URL`, and `SUPABASE_JWKS_URL` are required to start
  the API. Templates contain public local-development defaults, not hosted credentials.
- `SUPABASE_SERVICE_ROLE_KEY` is required for server-side PDF upload and deletion. Use the
  matching project's service-role JWT or secret key only on the backend; missing
  or public credentials fail closed. Other features can start without this key.
- `EMBEDDING_DIM` must remain `1024` to match the database schema.
- `TEST_DATABASE_URL` is test-only; export it in the test process environment when
  running integration tests against a disposable, migrated loopback database.
  The test suite does not load this setting from the backend `.env` file.
- Voyage is required to create resume/job vectors. Without it, uploads and
  ingestion still save data but skip vectors. Indexed-job comparisons require a
  usable resume vector. Pasted descriptions remain analyzable with a 60/40
  keyword/TF-IDF fallback and null semantic score when vectors are unavailable.
  Fallback reason and scoring version are recorded with the saved analysis.
- Anthropic enables editor chat. Without it, preview, manual editing, PDF export,
  and save remain available. `ANTHROPIC_MODEL` overrides the configured default.
- AI chat defaults to Sonnet 5.5, 10 admitted actions per user per UTC day, and
  configurable per-action round/input/output budgets. Only one chat per account
  may run at a time; deploy with one replica and one worker for this in-memory
  guard. Apply the new usage-table
  migration before deploying; see [AI cost-control rollout](docs/deployment/backend.md#ai-chat-cost-control-rollout).
- JSearch is optional; stored/local job search works without it.
- `VOYAGE_MODEL` defaults to `voyage-4-lite`; vectors use 1,024 dimensions. Pasted
  descriptions use semantic scoring only when the stored resume model matches
  the configured model and its content hash is current.

Frontend (`frontend/.env.local`, ignored by Git):

```dotenv
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=http://127.0.0.1:54321
VITE_SUPABASE_ANON_KEY=replace_with_local_supabase_anon_key
```

The checked-in frontend key is a dummy placeholder: replace it with the public
anon key from `supabase status` or your hosted project settings. Frontend values
are public build-time configuration; rebuild after changing them.

The extra environment references in `supabase/config.toml` belong to optional
Supabase features: `OPENAI_API_KEY` (Studio AI),
`SUPABASE_AUTH_SMS_TWILIO_AUTH_TOKEN` (disabled Twilio),
`SUPABASE_AUTH_EXTERNAL_APPLE_SECRET` (disabled Apple), and
`S3_HOST`, `S3_REGION`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` (experimental storage).
They are not backend startup requirements; leave those features disabled unless
you intentionally configure them.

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
python -m ruff check .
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
[GitHub Actions CI](.github/workflows/ci.yml) runs on pushes to `main` and `develop`
and pull requests targeting either branch. Its independent checks are `Backend checks`,
`Frontend checks`, and `Production image`. Backend CI lints for Python correctness
and runs the complete suite against a disposable Supabase database with all
migrations applied. Frontend CI runs lint, application/test type checks, unit/UI
tests, and a production build. Docker CI validates/builds the explicit production
base and checks UID 10001 and excluded development artifacts. All use placeholder
configuration; no repository secrets, publishing, or deployment are needed.

Make those three checks required in the organization's `main` and `develop` branch rulesets,
require pull requests, and prevent direct pushes to enforce the merge gate.
Committing a workflow alone does not configure branch protection.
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
