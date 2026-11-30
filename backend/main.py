import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app.analysis.nlp_analyzer import get_analyzer

from config.settings import settings
from database.session import sync_engine
from libraries.request_timing import RecommendationTimingMiddleware
from libraries.uploads import UploadBoundaryMiddleware
from routers.resume_router import router as resumes_router
from routers.resume_editor_router import router as resume_editor_router
from routers.job_router import router as jobs_router
from routers.match_router import history_router
from routers.match_router import router as matches_router
from routers.profile_router import router as profile_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail startup if the required runtime extractor cannot initialize. No model
    # downloads or user inputs are involved in constructing the matcher.
    await run_in_threadpool(get_analyzer)
    yield


app = FastAPI(
    title="JobFit API",
    description="Resume analysis and job matching",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(UploadBoundaryMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RecommendationTimingMiddleware)


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(request: Request, exc: SQLAlchemyError):
    # Driver errors can contain failing-row values even with hide_parameters.
    logging.getLogger(__name__).error("Database request failed type=%s", type(exc).__name__)
    return JSONResponse({"detail": "Database operation failed."}, status_code=500)

app.include_router(resumes_router)
app.include_router(resume_editor_router)
app.include_router(jobs_router)
app.include_router(matches_router)
app.include_router(history_router)
app.include_router(profile_router)

# Tables and columns used by resume uploads, job search, and embeddings.
# Each SELECT checks the schema without loading any user data.
REQUIRED_SCHEMA = {
    "ai_usage": "user_id, usage_day, chat_count",
    "profiles": (
        "id, full_name, email, first_name, last_name, phone, location, "
        "linkedin_url, portfolio_url, active_resume_id, created_at, updated_at"
    ),
    "resumes": "id, user_id, file_name, raw_text, created_at",
    "resume_sections": "id, resume_id, section_type, content, sort_order",
    "skills": "id, name",
    "resume_skills": "resume_id, skill_id",
    "job_sources": "id, name",
    "companies": "id, name, ats, board_token, created_at",
    "jobs": (
        "id, user_id, source_id, company_id, source_job_id, title, description, "
        "description_html, description_sections, location, is_remote, department, "
        "employment_type, salary_text, apply_url, posting_url, posted_at, "
        "source_updated_at, content_hash, is_active, first_seen_at, last_seen_at, "
        "created_at, expires_at, search_tsv"
    ),
    "job_source_links": (
        "job_id, source, external_id, source_company_slug, publisher, apply_url, "
        "canonical_url, is_direct, posted_at, expires_at, is_active, last_seen"
    ),
    "search_queries": (
        "query_key, params, status, claimed_at, last_fetched_at, retry_after, "
        "result_count, created_at"
    ),
    "search_query_results": "query_key, job_id, rank",
    "api_usage": "month, provider, request_count",
    "match_results": (
        "id, user_id, resume_id, job_id, overall_score, keyword_score, "
        "semantic_score, matched_keywords, missing_keywords, recommendations, created_at"
    ),
    "embeddings": "id, resume_id, job_id, model, embedding, content_hash, created_at",
}

SCHEMA_CHECK_SQL = text(" UNION ALL ".join(
    f"SELECT 1 FROM (SELECT {columns} FROM public.{table} LIMIT 0) AS schema_check"
    for table, columns in REQUIRED_SCHEMA.items()
))


@app.get("/")
def root():
    return {"message": "JobFit API is running"}


@app.get("/health")
def health_check():
    database_connected = False
    try:
        with sync_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            database_connected = True
            connection.execute(SCHEMA_CHECK_SQL)
    except SQLAlchemyError:
        # Keep connection credentials and raw SQL errors out of this public response.
        return JSONResponse(status_code=503, content={
            "status": "unhealthy",
            "database": "ok" if database_connected else "unavailable",
            "schema": "unavailable" if database_connected else "not_checked",
            "message": (
                "Database schema check failed. Verify required migrations and permissions."
                if database_connected else "Could not connect to the database."
            ),
        })
    return {"status": "healthy", "database": "ok", "schema": "ok"}
