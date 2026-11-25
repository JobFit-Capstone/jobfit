"""Persistence + queries for jobs. Never imports from the ingestion service
(it only receives objects shaped like NormalizedJob).

Shared jobs (user_id IS NULL) are what ingestion writes and what the public job
feed reads. A user's own pasted jobs live in the same table and are never
touched or exposed here.
"""

import uuid
import logging
from collections import defaultdict
from dataclasses import dataclass, field

from libraries.jobs.schemas import NormalizedJob
from models.job import Company, Job
from repositories.job_listing_repository import (
    deactivate_missing as deactivate_missing_listings,
    upsert_listing,
)
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, contains_eager, joinedload
from sqlalchemy.exc import DataError, IntegrityError

log = logging.getLogger(__name__)

def _escape_like(text: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@dataclass
class UpsertResult:
    created: int = 0
    content_changed: int = 0
    unchanged: int = 0
    deactivated: int = 0
    reactivated: int = 0
    skipped: int = 0
    # Jobs whose text is new/different: these need (re)embedding later.
    needs_embedding: list[uuid.UUID] = field(default_factory=list)


def upsert_jobs(
    session: Session,
    jobs: list[NormalizedJob],
    *,
    deactivate_missing: bool = True,
) -> UpsertResult:
    """Sync a batch of NormalizedJob-like objects into the DB.

    Each (source, company_slug) group in the batch is treated as a FULL snapshot
    of that board unless ``deactivate_missing`` is False: when True, active jobs
    of that board missing from the batch are deactivated. Pass False for partial
    snapshots (e.g. some listings failed to normalize) so omitted jobs stay
    active. Does not commit; the caller owns the transaction.
    """
    result = UpsertResult()
    groups: dict[tuple[str, str], list] = defaultdict(list)
    for job in jobs:
        groups[(job.source, job.company_slug)].append(job)

    for (source, slug), batch in groups.items():
        seen: set[str] = set()
        failed = False
        for nj in batch:
            listing = {
                "source": nj.source,
                "external_id": nj.source_job_id,
                "source_company_slug": slug,
                "company_slug": slug,
                "company_name": nj.company_name,
                "title": nj.title,
                "location": nj.location,
                "is_remote": nj.is_remote,
                "description_text": nj.description_text,
                "description_html": nj.description_html,
                "description_sections": nj.description_sections,
                "department": nj.department,
                "employment_type": nj.employment_type,
                "salary_text": nj.salary_text,
                "apply_url": nj.apply_url,
                "posting_url": nj.posting_url,
                "posted_at": nj.posted_at,
                "updated_at": nj.updated_at,
                "content_hash": nj.content_hash,
            }
            try:
                with session.begin_nested():
                    upserted = upsert_listing(session, listing)
            except (DataError, IntegrityError, ValueError, TypeError, AttributeError, OverflowError) as exc:
                log.warning("Skipping listing external_id=%s type=%s", nj.source_job_id, type(exc).__name__)
                result.skipped += 1
                failed = True
                continue
            seen.add(nj.source_job_id)
            result.created += int(upserted.created)
            result.content_changed += int(upserted.content_changed and not upserted.created)
            result.reactivated += int(upserted.reactivated)
            if upserted.created or upserted.content_changed:
                result.needs_embedding.append(upserted.job_id)
            else:
                result.unchanged += 1

        if deactivate_missing and not failed:
            result.deactivated += deactivate_missing_listings(
                session, source, slug, seen
            )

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
        .where((Job.expires_at.is_(None)) | (Job.expires_at > func.now()))
    )
    if q:
        pattern = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            or_(
                Job.title.ilike(pattern, escape="\\"),
                Company.name.ilike(pattern, escape="\\"),
            )
        )
    if company:
        stmt = stmt.where(func.lower(Company.name) == company.lower())
    if remote is not None:
        stmt = stmt.where(Job.is_remote.is_(remote))

    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(
        stmt.options(contains_eager(Job.company))
        .order_by(Job.posted_at.desc().nulls_last(), Job.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total


def get_job(
    session: Session, job_id: uuid.UUID, *, active_only: bool = True
) -> Job | None:
    """A shared job by id; a user's own pasted jobs are never returned here."""
    stmt = (
        select(Job)
        .options(joinedload(Job.company))
        .where(Job.id == job_id, Job.user_id.is_(None))
        .where((Job.expires_at.is_(None)) | (Job.expires_at > func.now()))
    )
    if active_only:
        stmt = stmt.where(Job.is_active.is_(True))
    return session.scalar(stmt)
