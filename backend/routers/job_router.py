import uuid

from database.session import get_sync_db
from dtos.job_dtos import JobDetail, JobListOut, JobOut
from fastapi import APIRouter, Depends, HTTPException, Query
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
        items=[JobOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_sync_db)):
    job = fetch_job(db, job_id)
    # fetch_job already returns active jobs only; the check is kept as a
    # harmless safety net and can be dropped.
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
