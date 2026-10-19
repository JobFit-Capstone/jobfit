from __future__ import annotations

import uuid

from app.database.session import get_db
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.dtos.job_dtos import JobDetail, JobListOut, JobOut
from app.services.job_service import get_job, list_jobs

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=JobListOut)
def list_jobs(
    q: str | None = Query(None, description="Matches job title or company name"),
    company: str | None = None,
    remote: bool | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    rows, total = list_jobs(
        db, q=q, company=company, remote=remote, limit=limit, offset=offset
    )
    return JobListOut(
        items=[JobOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = get_job(db, job_id)
    if job is None or not job.is_active:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
