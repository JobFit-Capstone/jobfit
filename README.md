# JobFit

JobFit is an intelligent resume-scoring and job-recommendation platform designed to help job seekers understand how well their resumes align with real job postings.

Users upload a resume and either provide a target job description or browse a centralized feed of job postings. JobFit analyzes the resume's content and structure, compares it against the requirements of the target position(s), and returns a match score along with actionable feedback for improving the resume.

## Table of Contents

* [Overview](#overview)
* [Features](#features)
* [Architecture](#architecture)
* [Tech Stack](#tech-stack)
* [Project Scope](#project-scope)
* [Repository Structure](#repository-structure)
* [Getting Started](#getting-started)
* [Environment Variables](#environment-variables)
* [Testing](#testing)
* [Development Workflow](#development-workflow)
* [Open Decisions](#open-decisions)
* [Contributing](#contributing)
* [Team](#team)

---

## Overview

JobFit combines traditional keyword-based techniques with NLP and semantic similarity methods to evaluate the alignment between a resume and job postings. Rather than comparing a resume against a single job description one time, JobFit also ranks the resume against a centralized database of postings, so users can discover roles they are a strong fit for.

The system is designed to:

* Extract skills, education, experience, and other relevant information from an uploaded resume.
* Compare resume content against a target job description.
* Rank the resume against a centralized set of job postings and recommend the best matches.
* Identify matching and missing skills and keywords.
* Evaluate resume structure and section organization.
* Calculate an overall resume-to-job match score.
* Generate natural-language, actionable recommendations for improving the resume.
* Provide users with information that can help them tailor their resume to a specific position.

### Data Handling

Resume PDF files are processed in memory and are not persisted as uploaded documents. JobFit does not use any cloud file or object storage for resumes.

The application stores structured analysis results and extracted text only when required by the application's functionality and data model.

---

## Features

### Resume Analysis

* PDF resume upload
* Text and layout extraction
* Resume section detection
* Skill and keyword extraction
* Education and experience extraction
* Resume structure analysis

### Job Matching

* Job description input (paste text or select a predefined target career field)
* Keyword-based matching
* TF-IDF similarity scoring
* Semantic similarity analysis
* Match score generation
* Missing or underrepresented skill identification

### Job Hub and Recommendations

* Centralized job postings ingested from Greenhouse, Lever, and Ashby
* Resume-to-all-jobs ranking using pgvector similarity search
* Job feed sorted by match score
* Saved jobs
* Stored match results per job

### AI Feedback

* Personalized resume recommendations
* Actionable improvement suggestions
* Role-specific feedback
* Natural-language explanations of scoring results

### Accounts

* Registration and login through Supabase Auth
* Saved jobs and match history tied to the user account

---

## Architecture

```text
                         ┌─────────────────────┐
                         │       React         │
                         │      Frontend       │
                         │ (job feed + reports)│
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
      ┌──────────────┬──────────────┼──────────────┬──────────────┐
      │              │              │              │              │
      ▼              ▼              ▼              ▼              ▼
┌───────────┐  ┌───────────┐  ┌────────────┐  ┌──────────┐  ┌───────────┐
│  PyMuPDF  │  │ NLP / ML  │  │  Ranking   │  │  AI API  │  │ Supabase  │
│    PDF    │  │ Pipeline  │  │  Service   │  │ Feedback │  │   Auth    │
│  Parsing  │  │           │  │            │  │          │  │           │
└───────────┘  └─────┬─────┘  └─────┬──────┘  └──────────┘  └───────────┘
                     │              │
            ┌────────┴────────┐     │
            │                 │     │
            ▼                 ▼     ▼
     ┌─────────────┐   ┌─────────────┐
     │ scikit-learn│   │   Semantic  │
     │   TF-IDF    │   │  Embeddings │
     └─────────────┘   └──────┬──────┘
                              │
                              ▼
                     ┌─────────────────┐        ┌────────────────────┐
                     │   PostgreSQL    │◀───────│   Job Ingestion    │
                     │    + pgvector   │        │ Greenhouse / Lever │
                     └─────────────────┘        │      / Ashby       │
                                                └────────────────────┘
```

Resumes are parsed in memory by the backend. Only the extracted structured data and embeddings needed by the application are written to PostgreSQL.

---

## Tech Stack

### Frontend

* **React** — user interface
* **Node.js** — JavaScript runtime and frontend tooling
* **Vercel** — frontend deployment

### Backend

* **Python 3.11+**
* **FastAPI** — REST API framework
* **SQLAlchemy** — ORM
* **Pydantic** — data validation and API schemas
* **PyMuPDF** — PDF text and layout extraction
* **spaCy** — NLP and entity extraction
* **scikit-learn** — TF-IDF and similarity scoring

### Semantic Analysis

* **RoBERTa / sentence-transformers** — semantic similarity and embeddings

The final semantic-search implementation is still being evaluated.

### AI Feedback

* **Anthropic API** — generates natural-language feedback from structured analysis and scoring results

### Database

* **PostgreSQL** — relational database
* **pgvector** — vector storage and similarity search

### Authentication

* **Supabase Auth** — user registration, login, and JWT-based session verification

### Job Data Sources

* **Greenhouse, Lever, and Ashby job board APIs** — source of job postings for the job hub

### Infrastructure

* **Docker** — containerization
* **Docker Compose** — local multi-service development
* **GitHub Actions** — continuous integration and deployment
* **Vercel** — frontend hosting
* **Railway / Supabase** — backend and database hosting
* **Notion** — project planning and task tracking

---

## Project Scope

### Phase 1 — Resume Upload & Job Matching

**Primary prototype goal**

Users provide:

1. A PDF resume
2. A target job description

The system processes the resume and job description and produces:

* Extracted resume information
* Matching keywords
* Missing keywords or skills
* Keyword similarity score
* Semantic similarity score
* Structural analysis
* Overall match score
* Initial recommendations

The Phase 1 implementation should establish the core resume-to-job analysis pipeline.

---

### Phase 2 — Job Hub & Recommendations

Users move from analyzing a single job description to discovering jobs.

The system will provide:

* Ingestion of job postings from Greenhouse, Lever, and Ashby into the database
* Ranking of a user's resume against all stored jobs using pgvector similarity search
* A job feed ordered by match score
* Saved jobs and stored match results
* Role-specific recommendations
* Resume improvement, structural, skill, and keyword suggestions
* Potentially AI-generated revised resume content

Phase 2 is dependent on the successful completion of the Phase 1 analysis pipeline.

---

### Phase 3 — Automated Application Handling

**Stretch Goal — Out of Scope for Initial Prototype**

The system could potentially:

* Locate active job listings
* Select appropriate positions
* Use a revised resume
* Populate application information
* Submit applications automatically

This phase is intentionally treated as a stretch goal because automated job application workflows introduce significant engineering complexity and potential Terms of Service restrictions across job boards and ATS platforms.

Phase 3 is **not required for the S1–S7 prototype deliverable**.

---

## Repository Structure

```text
jobfit/
│
├── frontend/                       # React application
│   ├── src/
│   │   ├── components/             # Reusable UI components
│   │   ├── pages/                  # Application pages (job feed, upload, results)
│   │   ├── hooks/                  # Custom React hooks
│   │   ├── services/               # API/client services
│   │   └── context/                # React context/providers
│   ├── package.json
│   └── README.md
│
├── backend/                        # FastAPI application
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI entry point
│   │   ├── config.py               # Settings / environment configuration
│   │   │
│   │   ├── auth/
│   │   │   └── dependencies.py     # Supabase JWT verification
│   │   │
│   │   ├── users/
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   └── models.py
│   │   │
│   │   ├── resumes/
│   │   │   ├── __init__.py
│   │   │   ├── router.py           # PDF upload endpoint
│   │   │   ├── schemas.py
│   │   │   ├── service.py
│   │   │   ├── models.py           # Extracted resume data + embedding
│   │   │   ├── parser.py           # PyMuPDF text and layout extraction
│   │   │   └── sections.py         # Resume section detection
│   │   │
│   │   ├── jobs/
│   │   │   ├── router.py           # Job feed, saved jobs
│   │   │   ├── schemas.py
│   │   │   ├── service.py
│   │   │   ├── models.py           # job, company, saved_job
│   │   │   └── ranking.py          # pgvector similarity search across jobs
│   │   │
│   │   ├── ingestion/
│   │   │   ├── service.py
│   │   │   ├── normalizer.py       # Maps provider payloads to the job model
│   │   │   └── providers/
│   │   │       ├── greenhouse.py
│   │   │       ├── lever.py
│   │   │       └── ashby.py
│   │   │
│   │   ├── analysis/
│   │   │   ├── router.py           # Analyze resume against a job description
│   │   │   ├── schemas.py
│   │   │   ├── service.py          # Orchestrates the analysis pipeline
│   │   │   ├── models.py           # match_result
│   │   │   ├── nlp_analyzer.py
│   │   │   ├── structure_analyzer.py
│   │   │   ├── matcher.py          # TF-IDF + semantic similarity
│   │   │   ├── embeddings.py
│   │   │   └── feedback.py         # Anthropic API
│   │   │
│   │   └── database/
│   │       ├── base.py
│   │       └── session.py
│   │
│   ├── scripts/
│   │   ├── __init__.py
│   │   ├── inspect_resume.py       # Inspect resume parsing output
│   │   └── ingest_jobs.py          # Fetches and stores job postings
│   │
│   ├── tests/                      # Mirrors the app/ domains
│   │   ├── auth/
│   │   ├── resumes/
│   │   │   ├── conftest.py
│   │   │   ├── test_pipeline.py
│   │   │   ├── test_router.py
│   │   │   └── test_sections.py
│   │   ├── jobs/
│   │   ├── ingestion/
│   │   └── analysis/
│   │
│   ├── migrations/                 # Alembic database migrations
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── requirements-dev.txt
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
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

### Backend Organization

The backend is organized by domain rather than by layer. Each folder under `backend/app/` owns everything for one part of the application, so a feature branch such as `feature/resume-upload` mostly stays inside `resumes/`.

A domain typically contains:

* `router.py` — FastAPI route handlers
* `schemas.py` — Pydantic request and response models
* `service.py` — business logic
* `models.py` — SQLAlchemy tables for that domain

Shared database setup (`Base`, sessions) lives in `database/`. Authentication is handled by Supabase, so `auth/` only verifies the JWT and exposes the current user to routes. Database changes go through Alembic migrations in `migrations/`.

---

## Getting Started

### Prerequisites

Install the following before starting development:

* Git
* Node.js 20+
* Python 3.11+
* Docker
* Docker Compose
* A PostgreSQL database (with the pgvector extension) or a local PostgreSQL instance
* A Supabase project for authentication

### Clone the Repository

```bash
git clone https://github.com/<organization>/jobfit.git
cd jobfit
```

### Backend Setup

```bash
cd backend

python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate

pip install -r requirements.txt
pip install -r requirements-dev.txt   # testing and development tools
python -m spacy download en_core_web_sm
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

The API will be available locally at:

```text
http://localhost:8000
```

FastAPI's interactive API documentation will be available at:

```text
http://localhost:8000/docs
```

### Loading Job Postings

To populate the job hub, run the ingestion script. It pulls postings from the Greenhouse, Lever, and Ashby APIs, generates embeddings, and stores them in PostgreSQL.

```bash
cd backend
python -m scripts.ingest_jobs
```

The script can be run manually during development. How often it runs in production is still an open decision (see [Open Decisions](#open-decisions)).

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

To run the project's services through Docker Compose:

```bash
docker compose up --build
```

To stop the containers:

```bash
docker compose down
```

---

## Environment Variables

Environment files should **never be committed to GitHub**.

The repository provides an `.env.example` file at the root containing the variables required for local development. Copy it to `.env` and fill in your own values.

### Backend

Example:

```env
DATABASE_URL=

ANTHROPIC_API_KEY=

# Semantic embedding provider (if VoyageAI is selected)
VOYAGE_API_KEY=

# Authentication (Supabase)
SUPABASE_URL=
SUPABASE_JWT_SECRET=
```

### Frontend

Example:

```env
VITE_API_BASE_URL=

# Authentication (Supabase)
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
```

> Never commit `.env` files, API keys, service-account credentials, database passwords, or other secrets.

---

## Testing

### Backend

Backend tests are organized by domain under `backend/tests/`, mirroring `backend/app/`. Pytest settings live in `backend/pytest.ini`, and test dependencies are in `requirements-dev.txt`.

Run all backend tests:

```bash
cd backend
pytest
```

Run the tests for one domain:

```bash
pytest tests/resumes
```

Run a specific test file:

```bash
pytest tests/analysis/test_matcher.py
```

### Frontend

Run frontend tests:

```bash
cd frontend
npm test
```

### Continuous Integration

Pull requests should automatically run:

* Backend tests
* Frontend tests
* Linting
* Basic build validation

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
       ├── feature/database-schema
       ├── feature/resume-parser
       ├── feature/job-matching
       ├── feature/job-ingestion
       ├── feature/job-feed
       └── fix/pdf-parser
```

`feature/database-schema` is the branch for database design work. It covers the SQLAlchemy `models.py` files in each domain, the shared setup in `backend/app/database/`, the Alembic configuration and migrations in `backend/migrations/`, and the ER diagram in `docs/architecture/`. Other features depend on these tables, so open a small Pull Request early and merge it into `develop` before the dependent branches go too far.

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
feat: add Greenhouse job ingestion
feat: add pgvector job ranking
feat: add SQLAlchemy models and initial Alembic migration
fix: handle malformed resume PDFs
test: add matcher unit tests
docs: update API documentation
refactor: separate NLP analysis service
```

---

## Open Decisions

The following architectural decisions are still being evaluated:

### Database Hosting

* Supabase PostgreSQL
* Railway PostgreSQL

### Semantic Similarity

* RoBERTa / sentence-transformers
* VoyageAI embeddings

### Job Ingestion Schedule

* Manual runs of the ingestion script
* Scheduled GitHub Actions workflow
* Triggered from a FastAPI endpoint

---

## Contributing

All team members are expected to follow the development workflow described above.

Before opening a Pull Request:

* Ensure the application builds successfully.
* Run relevant tests.
* Verify that no secrets or `.env` files are included.
* Keep commits focused and descriptive.
* Update documentation when functionality changes.
* Keep Pull Requests focused on a single feature or fix.

All changes to `main` must go through a Pull Request.

---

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
