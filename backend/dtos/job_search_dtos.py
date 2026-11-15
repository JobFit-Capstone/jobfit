"""Response models for GET /api/jobs/search (merge into dtos/job_dtos.py if you prefer)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class JobSearchItem(BaseModel):
    job_id: str
    title: str
    company: str
    location: str | None = None
    remote: bool | None = None
    employment_type: str | None = None
    salary_text: str | None = None
    posted_at: datetime | None = None
    apply_url: str
    source: str  # canonical source: greenhouse | lever | ashby | jsearch
    also_listed_on: list[str] = Field(default_factory=list)
    publishers: list[str] = Field(default_factory=list)
    is_direct_apply: bool = False


class JobSearchResponse(BaseModel):
    results: list[JobSearchItem]
    page: int
    page_size: int
    total: int
    from_cache: bool
    cached_at: datetime | None = None
    live_status: str
    quota_exhausted: bool = False
