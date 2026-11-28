import uuid
from typing import Literal

from auth.dependencies import get_current_profile_id
from database.session import get_sync_db
from dtos.job_dtos import JobDetail, JobListOut, JobOut
from dtos.job_search_dtos import JobSearchItem, JobSearchResponse
from dtos.match_dtos import JobSkillOverlap
from libraries.jobs.compensation import display_salary
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from libraries.jobs.dedupe import is_ats
from libraries.jobs.providers.jsearch import provider as jsearch_provider
from libraries.jobs.search_params import normalize_params
from libraries.scoring.skills import keyword_score
from libraries.scoring.text import normalize_scoring_text
from repositories.match_repository import MatchRepository
from services.job_search_service import PAGE_SIZE, search_jobs as perform_search
from services.job_service import get_job as fetch_job
from services.job_service import list_jobs as query_jobs
from sqlalchemy import column, select, table, text
from sqlalchemy.orm import Session, joinedload

from models.job import Job

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=JobListOut)
def list_jobs(
    q: str | None = Query(None, description="Matches job title or company name"),
    company: str | None = None,
    remote: bool | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_sync_db),
):
    rows, total = query_jobs(
        db, q=q, company=company, remote=remote, limit=limit, offset=offset
    )
    return JobListOut(
        items=[JobOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/search", response_model=JobSearchResponse)
def search_jobs_endpoint(
    q: str = Query(..., min_length=2, max_length=100),
    location: str = Query("", max_length=100),
    remote: bool | None = None,
    date_posted: Literal["all", "today", "3days", "week", "month"] = "all",
    employment_type: Literal["", "fulltime", "parttime", "contractor", "intern"] = "",
    page: int = Query(1, ge=1, le=5),
    live: bool = Query(False, description="Use true only for an explicit user search"),
    _profile_id=Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
) -> JobSearchResponse:
    try:
        params = normalize_params(
            query=q,
            location=location,
            remote=remote,
            date_posted=date_posted,
            employment_type=employment_type,
            page=page,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    outcome = perform_search(db, params, provider=jsearch_provider, live=live)
    return JobSearchResponse(
        results=[_to_item(row) for row in outcome.jobs],
        page=outcome.page,
        page_size=PAGE_SIZE,
        total=outcome.total,
        from_cache=outcome.from_cache,
        cached_at=outcome.cached_at,
        live_status=outcome.live_status,
        quota_exhausted=outcome.quota_exhausted,
    )


@router.get("/saved", response_model=list[JobOut])
def saved_jobs(
    user_id: uuid.UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    saved = table("saved_jobs", column("user_id"), column("job_id"), column("saved_at"))
    return db.scalars(
        select(Job)
        .join(saved, saved.c.job_id == Job.id)
        .options(joinedload(Job.company))
        .where(saved.c.user_id == user_id, Job.user_id.is_(None))
        .order_by(saved.c.saved_at.desc(), Job.id)
    ).all()


@router.put("/saved/{job_id}", status_code=204)
def save_job(
    job_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    if fetch_job(db, job_id) is None:
        raise HTTPException(404, "Job not found")
    db.execute(text("""
        INSERT INTO saved_jobs (user_id, job_id) VALUES (:user_id, :job_id)
        ON CONFLICT (user_id, job_id) DO NOTHING
    """), {"user_id": user_id, "job_id": job_id})
    return Response(status_code=204)


@router.delete("/saved/{job_id}", status_code=204)
def unsave_job(
    job_id: uuid.UUID,
    user_id: uuid.UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    db.execute(text("DELETE FROM saved_jobs WHERE user_id = :user_id AND job_id = :job_id"),
               {"user_id": user_id, "job_id": job_id})
    return Response(status_code=204)


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_sync_db)):
    job = fetch_job(db, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/{job_id}/skill-overlap", response_model=JobSkillOverlap | None)
def job_skill_overlap(
    job_id: uuid.UUID,
    resume_id: uuid.UUID | None = None,
    user_id: uuid.UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    repository = MatchRepository(db)
    job = fetch_job(db, job_id)
    if job is None or not job.is_active:
        raise HTTPException(404, "Job not found")

    if resume_id is None:
        resume = repository.active_resume(user_id)
        if resume is None:
            return None
    else:
        resume = repository.owned_resume(resume_id, user_id)
        if resume is None:
            raise HTTPException(404, "Resume not found")

    _, matching, missing = keyword_score(
        normalize_scoring_text(resume.raw_text, "resume_text"),
        normalize_scoring_text(job.description, "job_text"),
    )
    return JobSkillOverlap(
        resume_id=resume.id,
        resume_filename=resume.file_name,
        matching_skills=matching,
        missing_skills=missing,
    )


def _to_item(row: dict) -> JobSearchItem:
    return JobSearchItem(
        job_id=str(row["id"]),
        title=row["title"],
        company=row["company_name"] or "",
        location=row["location"],
        remote=row["remote"],
        employment_type=row["employment_type"],
        salary_text=display_salary(row.get("salary_text"), row.get("pay_description")),
        posted_at=row["posted_at"],
        apply_url=row["apply_url"],
        source=row["source"],
        also_listed_on=[s for s in (row.get("sources") or []) if s != row["source"]],
        publishers=row.get("publishers") or [],
        is_direct_apply=is_ats(row["source"]) or bool(row.get("is_direct")),
    )
