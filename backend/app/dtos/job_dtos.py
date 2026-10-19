"""What the API returns to the frontend (not the ingestion contract)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    company_name: str | None = None
    location: str | None = None
    is_remote: bool | None = None
    department: str | None = None
    employment_type: str | None = None
    salary_text: str | None = None
    apply_url: str | None = None
    posted_at: datetime | None = None


class JobDetail(JobOut):
    description: str
    posting_url: str | None = None


class JobListOut(BaseModel):
    items: list[JobOut]
    total: int
    limit: int
    offset: int
