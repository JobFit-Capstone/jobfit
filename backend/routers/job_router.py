import uuid
from typing import Literal

from auth.dependencies import get_current_profile_id
from database.session import get_sync_db
from dtos.job_dtos import JobDetail, JobListOut, JobOut
from dtos.job_search_dtos import JobSearchItem, JobSearchResponse
from fastapi import APIRouter, Depends, HTTPException, Query
from libraries.jobs.dedupe import is_ats
from libraries.jobs.providers.jsearch import provider as jsearch_provider
from libraries.jobs.search_params import normalize_params
from services.job_search_service import PAGE_SIZE, search_jobs as perform_search
from services.job_service import get_job as fetch_job
from services.job_service import list_jobs as query_jobs
from sqlalchemy.orm import Session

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


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_sync_db)):
    job = fetch_job(db, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


def _to_item(row: dict) -> JobSearchItem:
    return JobSearchItem(
        job_id=str(row["id"]),
        title=row["title"],
        company=row["company_name"] or "",
        location=row["location"],
        remote=row["remote"],
        employment_type=row["employment_type"],
        posted_at=row["posted_at"],
        apply_url=row["apply_url"],
        source=row["source"],
        also_listed_on=[s for s in (row.get("sources") or []) if s != row["source"]],
        publishers=row.get("publishers") or [],
        is_direct_apply=is_ats(row["source"]) or bool(row.get("is_direct")),
    )
