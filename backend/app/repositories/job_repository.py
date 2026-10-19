"""Persistence + queries for jobs. Never imports from the ingestion service
(it only receives objects shaped like NormalizedJob).

Shared jobs (user_id IS NULL) are what ingestion writes and what the public job
feed reads. A user's own pasted jobs live in the same table and are never
touched or exposed here.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.job import Company, Job, JobSource
from app.libraries.jobs.schemas import NormalizedJob

# Job column -> NormalizedJob attribute, copied on every sync.
_FIELD_MAP = {
    "title": "title",
    "description": "description_text",
    "description_html": "description_html",
    "description_sections": "description_sections",
    "location": "location",
    "is_remote": "is_remote",
    "department": "department",
    "employment_type": "employment_type",
    "salary_text": "salary_text",
    "apply_url": "apply_url",
    "posting_url": "posting_url",
    "posted_at": "posted_at",
}


def _values(nj: NormalizedJob) -> dict:
    values = {col: getattr(nj, attr) for col, attr in _FIELD_MAP.items()}
    values["description_sections"] = [
        section.model_dump() for section in nj.description_sections
    ]
    return values


@dataclass
class UpsertResult:
    created: int = 0
    content_changed: int = 0
    unchanged: int = 0
    deactivated: int = 0
    reactivated: int = 0
    # Jobs whose text is new/different: these need (re)embedding later.
    needs_embedding: list[uuid.UUID] = field(default_factory=list)


def _get_source_id(session: Session, name: str) -> int:
    """job_sources is seeded by the migration; create the row if it's missing."""
    source_id = session.scalar(select(JobSource.id).where(JobSource.name == name))
    if source_id is None:
        source = JobSource(name=name)
        session.add(source)
        session.flush()
        source_id = source.id
    return source_id


def _get_or_create_company(
    session: Session, ats: str, token: str, name: str
) -> Company:
    company = session.scalar(
        select(Company).where(Company.ats == ats, Company.board_token == token)
    )
    if company is None:
        company = Company(name=name, ats=ats, board_token=token)
        session.add(company)
        session.flush()
    elif company.name != name and name != token:
        company.name = name
    return company


def upsert_jobs(session: Session, jobs: list[NormalizedJob]) -> UpsertResult:
    """Sync a batch of NormalizedJob-like objects into the DB.

    Each (source, company_slug) group in the batch is treated as a FULL snapshot
    of that board: active jobs of that board missing from the batch are
    deactivated. Does not commit; the caller owns the transaction.
    """
    result = UpsertResult()
    now = datetime.now(timezone.utc)

    groups: dict[tuple[str, str], list] = defaultdict(list)
    for job in jobs:
        groups[(job.source, job.company_slug)].append(job)

    for (source, slug), batch in groups.items():
        source_id = _get_source_id(session, source)
        company = _get_or_create_company(session, source, slug, batch[0].company_name)

        existing = {
            j.source_job_id: j
            for j in session.scalars(
                select(Job).where(
                    Job.source_id == source_id, Job.company_id == company.id
                )
            )
        }
        seen: set[str] = set()

        for nj in batch:
            seen.add(nj.source_job_id)
            row = existing.get(nj.source_job_id)
            if row is None:
                row = Job(
                    user_id=None,
                    source_id=source_id,
                    company_id=company.id,
                    source_job_id=nj.source_job_id,
                    content_hash=nj.content_hash,
                    is_active=True,
                    first_seen_at=now,
                    last_seen_at=now,
                    source_updated_at=nj.updated_at,
                    **_values(nj),
                )
                session.add(row)
                session.flush()  # assigns row.id
                result.created += 1
                result.needs_embedding.append(row.id)
                continue

            if not row.is_active:
                row.is_active = True
                result.reactivated += 1
            row.last_seen_at = now
            row.source_updated_at = nj.updated_at
            changed = row.content_hash != nj.content_hash
            for col, value in _values(nj).items():
                setattr(row, col, value)
            if changed:
                row.content_hash = nj.content_hash
                result.content_changed += 1
                result.needs_embedding.append(row.id)
            else:
                result.unchanged += 1

        for source_job_id, row in existing.items():
            if source_job_id not in seen and row.is_active:
                row.is_active = False
                result.deactivated += 1

    session.flush()
    return result


def list_jobs(
    session: Session,
    *,
    q: str | None = None,
    company: str | None = None,
    remote: bool | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Job], int]:
    """Active shared jobs only."""
    stmt = (
        select(Job)
        .join(Job.company)
        .where(Job.user_id.is_(None), Job.is_active.is_(True))
    )
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(func.lower(Job.title).like(like), func.lower(Company.name).like(like))
        )
    if company:
        stmt = stmt.where(func.lower(Company.name) == company.lower())
    if remote is not None:
        stmt = stmt.where(Job.is_remote.is_(remote))

    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(
        stmt.options(joinedload(Job.company))
        .order_by(Job.posted_at.desc().nulls_last(), Job.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total


def get_job(session: Session, job_id: uuid.UUID) -> Job | None:
    """A shared job by id; a user's own pasted jobs are never returned here."""
    return session.scalar(
        select(Job)
        .options(joinedload(Job.company))
        .where(Job.id == job_id, Job.user_id.is_(None))
    )
