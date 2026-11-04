# JobFit

JobFit is an intelligent resume analyzer and job matching assistant designed to help job seekers understand how well their resume aligns with a target position.

Users upload a resume and provide a target job description. JobFit analyzes the resume's content and structure, compares it against the requirements of the target position, and returns a match score along with actionable feedback for improving the resume.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Scope](#project-scope)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Testing](#testing)
- [Development Workflow](#development-workflow)
- [Open Decisions](#open-decisions)
- [Contributing](#contributing)
- [Team](#team)

---

## Overview

JobFit combines traditional keyword-based techniques with NLP and semantic similarity methods to evaluate the alignment between a resume and a target job description.

The system is designed to:

- Extract skills, education, experience, and other relevant information from an uploaded resume.
- Compare resume content against a target job description.
- Identify matching and missing skills and keywords.
- Evaluate resume structure and section organization.
- Calculate an overall resume-to-job match score.
- Generate natural-language, actionable recommendations for improving the resume.
- Provide users with information that can help them tailor their resume to a specific position.

### Data Handling

Resume PDF files are processed in memory and are not persisted as uploaded documents.

The application stores structured analysis results and extracted text only when required by the application's functionality and data model.

---

## Features

### Resume Analysis

- PDF resume upload
- Text and layout extraction
- Resume section detection
- Skill and keyword extraction
- Education and experience extraction
- Resume structure analysis

### Job Matching

- Job description input
- Keyword-based matching
- TF-IDF similarity scoring
- Semantic similarity analysis
- Match score generation
- Missing or underrepresented skill identification

### AI Feedback

- Personalized resume recommendations
- Actionable improvement suggestions
- Role-specific feedback
- Natural-language explanations of scoring results

---

## Architecture

```text
                         ┌─────────────────────┐
                         │       React         │
                         │      Frontend       │
                         └──────────┬──────────┘
                                    │
                              HTTP / REST
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │       FastAPI       │
                         │       Backend       │
                         └──────────┬──────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
              ▼                     ▼                     ▼
       ┌─────────────┐       ┌──────────────┐      ┌─────────────┐
       │   PyMuPDF   │       │   NLP / ML   │      │   AI API    │
       │ PDF Parsing │       │   Pipeline   │      │  Feedback   │
       └─────────────┘       └──────┬───────┘      └─────────────┘
                                    │
                           ┌────────┴────────┐
                           │                 │
                           ▼                 ▼
                    ┌─────────────┐   ┌─────────────┐
                    │ scikit-learn│   │   Semantic  │
                    │   TF-IDF    │   │  Embeddings │
                    └─────────────┘   └─────────────┘
                                    │
                                    ▼
                           ┌─────────────────┐
                           │   PostgreSQL    │
                           │    + pgvector   │
                           └─────────────────┘
```

---

## Tech Stack

### Frontend

- **React** — user interface
- **Node.js** — JavaScript runtime and frontend tooling
- **Vercel** — frontend deployment

### Backend

- **Python 3.11+**
- **FastAPI** — REST API framework
- **SQLAlchemy** — ORM
- **Pydantic** — data validation and API schemas
- **PyMuPDF** — PDF text and layout extraction
- **spaCy** — NLP and entity extraction
- **scikit-learn** — TF-IDF and similarity scoring

### Semantic Analysis

- **RoBERTa / sentence-transformers** — semantic similarity and embeddings

The final semantic-search implementation is still being evaluated.

### AI Feedback

- **Anthropic API** — generates natural-language feedback from structured analysis and scoring results

### Database

- **PostgreSQL** — relational database
- **pgvector** — vector storage and similarity search

### Authentication

Authentication provider is currently being evaluated between:

- Firebase Authentication
- Supabase Auth

### Infrastructure

- **Docker** — containerization
- **Docker Compose** — local multi-service development
- **GitHub Actions** — continuous integration and deployment
- **Vercel** — frontend hosting
- **Railway / Supabase** — backend and database hosting
- **Notion** — project planning and task tracking

---

## Project Scope

### Phase 1 — Resume Upload & Job Matching

**Primary prototype goal**

Users provide:

1. A PDF resume
2. A target job description

The system processes the resume and job description and produces:

- Extracted resume information
- Matching keywords
- Missing keywords or skills
- Keyword similarity score
- Semantic similarity score
- Structural analysis
- Overall match score
- Initial recommendations

The Phase 1 implementation should establish the core resume-to-job analysis pipeline.

---

### Phase 2 — Resume Analysis & Revision

Users select a target role and analyze their resume against that role.

The system will provide:

- Role-specific recommendations
- Resume improvement suggestions
- Structural recommendations
- Skill and keyword recommendations
- Potentially AI-generated revised resume content

Phase 2 is dependent on the successful completion of the Phase 1 analysis pipeline.

---

### Phase 3 — Automated Application Handling

**Stretch Goal — Out of Scope for Initial Prototype**

The system could potentially:

- Locate active job listings
- Select appropriate positions
- Use a revised resume
- Populate application information
- Submit applications automatically

This phase is intentionally considered a stretch goal because automated job application workflows introduce significant engineering complexity as well as potential Terms of Service restrictions across job boards and ATS platforms.

Phase 3 is **not required for the S1–S7 prototype deliverable**.

---

## Repository Structure

```text
jobfit/
│
├── frontend/                       # React application
│   ├── src/
│   │   ├── components/             # Reusable UI components
│   │   ├── pages/                  # Application pages
│   │   ├── hooks/                  # Custom React hooks
│   │   ├── services/               # API/client services
│   │   └── context/                # React context/providers
│   ├── package.json
│   └── README.md
│
├── backend/                        # FastAPI application
│   ├── app/
│   │   ├── api/                    # API route handlers
│   │   ├── auth/                   # Authentication logic
│   │   ├── db/                     # Database configuration
│   │   ├── models/                 # SQLAlchemy models
│   │   ├── schemas/                # Pydantic schemas
│   │   ├── services/               # Application/business logic
│   │   │   ├── pdf_analyzer.py
│   │   │   ├── nlp_analyzer.py
│   │   │   ├── structure_analyzer.py
│   │   │   ├── matcher.py
│   │   │   └── feedback.py
│   │   └── main.py                 # FastAPI entry point
│   │
│   ├── tests/                      # Backend tests
│   ├── requirements.txt
│   └── README.md
│
├── docs/                           # Project documentation
│   ├── requirements/
│   ├── architecture/
│   ├── uml/
│   ├── api/
│   └── wireframes/
│
├── .github/
│   └── workflows/
│       ├── backend.yml             # Backend CI
│       └── frontend.yml            # Frontend CI
│
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## Getting Started

### Prerequisites

Install the following before starting development:

- Git
- Node.js 20+
- Python 3.11+
- Docker
- Docker Compose
- A PostgreSQL database or local PostgreSQL instance

### Clone the Repository

```bash
git clone https://github.com/<organization>/jobfit.git
cd jobfit
```

### Backend Setup

```bash
cd backend

# Create the local settings file, then fill in DATABASE_URL and the Supabase URLs.
cp ../.env.example .env

python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate

pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

The API will be available locally at:

```text
http://localhost:8000
```

FastAPI's interactive API documentation will be available at:

```text
http://localhost:8000/docs
```

### Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend will normally be available at:

```text
http://localhost:5173
```

### Docker

For Docker Desktop, run Supabase Local and configure the backend container to
reach its ports through `host.docker.internal`:

```bash
cp backend/.env.docker.example backend/.env.docker
supabase start
supabase db reset
docker compose up --build backend
```

`supabase db reset` resets the **local** Supabase database and applies the local
migrations. Set `VOYAGE_API_KEY` to enable resume embeddings and `JSEARCH_API_KEY`
to enable explicit live job searches. The API is available at `http://localhost:8000`; its interactive
docs are at `http://localhost:8000/docs`. The Compose app uses the local
Supabase Auth and database ports configured in `backend/.env.docker.example`.
Use a development Supabase project, not production, for this test.

To stop the backend container:

```bash
docker compose down
```

To start only the optional standalone PostgreSQL container (not used by the
API):

```bash
docker compose --profile database-only up postgres
```

### Persist ingested jobs

The ingestion command saves jobs to PostgreSQL by default. Apply migrations in
timestamp order, through `20261102100000_job_embeddings.sql`.
`supabase db reset` applies them to the local Supabase instance. Apply
migrations to a hosted project only through that environment's approved
deployment workflow; the `develop` branch is not linked to a Supabase project.

Set `DATABASE_URL`, `SUPABASE_URL`, and `SUPABASE_JWKS_URL` in
`backend/.env`. Use the connection string from Supabase's Database settings,
including its SSL mode. Install backend requirements, then run:

```bash
cd backend
python -m scripts.ingest_jobs --only ashby --limit 2
```

New and changed job descriptions are embedded during ingestion when
`VOYAGE_API_KEY` is set. To generate embeddings for existing active postings
that have no vector yet, run `python -m scripts.embed_jobs --limit 1000` from
the `backend/` directory after applying the job embeddings migration.

The small run is useful for checking the connection and saved rows before
ingesting every configured company. The database connection must use a role
that can write shared job rows despite row-level security. Keep that connection
string on the backend only; never put it in the frontend. To export normalized
jobs to JSONL instead, pass `--out jobs.jsonl`.

---

## Environment Variables

Files containing real credentials should **never be committed to GitHub**. Commit only sanitized `.env.example` templates with blank or placeholder values.

Use `.env.example` as a safe template. Copy it to `backend/.env` when running the backend from the `backend/` directory, then fill in your own values. The real `.env` file is ignored by Git and must never be committed.

### Backend

The backend requires the database connection string and Supabase Auth URLs. Set `VOYAGE_API_KEY` to generate resume and job-post embeddings with Voyage-4-lite. When it is unset, resume uploads and job ingestion still work but embeddings are skipped. Set `JSEARCH_API_KEY` to enable the authenticated `GET /api/jobs/search` endpoint's optional live lookup; cached ATS search works without it.

```bash
cp .env.example backend/.env
```

Get the database connection string from the Supabase project's **Connect** panel. Set `SUPABASE_URL` to the project URL and `SUPABASE_JWKS_URL` to its Auth JWKS endpoint (`<project-url>/auth/v1/.well-known/jwks.json`). Keep both Voyage and JSearch API keys in the backend environment; never put them in frontend code.

### Frontend

Example:

```env
VITE_API_BASE_URL=

# Authentication configuration
VITE_FIREBASE_API_KEY=
VITE_FIREBASE_AUTH_DOMAIN=
VITE_FIREBASE_PROJECT_ID=
VITE_FIREBASE_STORAGE_BUCKET=
VITE_FIREBASE_MESSAGING_SENDER_ID=
VITE_FIREBASE_APP_ID=
```

The exact authentication variables will depend on whether Firebase Authentication or Supabase Auth is selected.

> Never commit `.env` files, API keys, service-account credentials, database passwords, or other secrets.

---

## Testing

### Backend

Run all backend tests:

```bash
cd backend
pytest
```

Run a specific test:

```bash
pytest tests/test_matcher.py
```

### Frontend

Run frontend tests:

```bash
cd frontend
npm test
```

### Continuous Integration

Pull requests should automatically run:

- Backend tests
- Frontend tests
- Linting
- Basic build validation

A pull request should not be merged when required CI checks fail.

---

## Development Workflow

JobFit uses a feature-branch workflow.

### Branches

```text
main
  │
  └── develop
       ├── feature/authentication
       ├── feature/resume-parser
       ├── feature/job-matching
       ├── feature/dashboard
       └── fix/pdf-parser
```

### Branch Naming

Use:

```text
feature/<short-description>
```

for new functionality.

Example:

```bash
git checkout develop
git pull origin develop
git checkout -b feature/resume-parser
```

For bug fixes:

```text
fix/<short-description>
```

Example:

```bash
git checkout -b fix/pdf-extraction
```

### Pull Requests

1. Create a branch from `develop`.
2. Implement the feature or fix.
3. Test your changes locally.
4. Commit your changes with a descriptive message.
5. Push your branch to GitHub.
6. Open a Pull Request into `develop`.
7. Have at least one team member review the changes.
8. Ensure all CI checks pass.
9. Merge the Pull Request after approval.
10. Periodically merge stable `develop` changes into `main`.

### Commit Examples

Use descriptive commit messages:

```text
feat: add resume PDF upload
feat: implement TF-IDF job matching
fix: handle malformed resume PDFs
test: add matcher unit tests
docs: update API documentation
refactor: separate NLP analysis service
```

---

## Open Decisions

The following architectural decisions are still being evaluated:

### Authentication

- Firebase Authentication
- Supabase Auth

### Database Hosting

- Supabase PostgreSQL
- Railway PostgreSQL

### Semantic Similarity

- RoBERTa / sentence-transformers
- VoyageAI embeddings

### Job Search

The initial prototype will focus on matching a resume against a user-provided job description.

External job-board integration may be considered in a later phase.

---

## Contributing

All team members are expected to follow the development workflow described above.

Before opening a Pull Request:

- Ensure the application builds successfully.
- Run relevant tests.
- Verify that no secrets or `.env` files are included.
- Keep commits focused and descriptive.
- Update documentation when functionality changes.
- Keep Pull Requests focused on a single feature or fix.

All changes to `main` must go through a Pull Request.

---

## Team

| Member            | Role                      |
| ----------------- | ------------------------- |
| Bryan and Aidan   | Project Lead / Backend    |
| Taj               | Frontend                  |
| Gustavo and Bryan | NLP / Machine Learning    |
| Quinn and Aidan   | Database / Infrastructure |

Team roles may overlap depending on project requirements.

---

## License

This project was developed as a university capstone project.

Additional licensing information will be added if the project is released publicly.
