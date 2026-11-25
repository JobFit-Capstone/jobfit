"""Generate vectors for shared jobs that do not have a current embedding.

Run from ``backend`` after applying the job embeddings migration:
    python -m scripts.embed_jobs --limit 1000
"""

from __future__ import annotations

import argparse
import logging
from types import SimpleNamespace
from uuid import UUID

from config.settings import settings
from database.session import make_engine, make_session_factory
from models.embedding import Embedding
from models.job import Company, Job
from libraries.embeddings.text_builder import content_hash, job_text
from services.job_embedding_service import embed_job_postings
from sqlalchemy import select
from sqlalchemy.orm import Session


SCAN_PAGE_SIZE = 200
log = logging.getLogger(__name__)


def job_page_statement(page_size: int, after_id: UUID | None = None):
    # Read only hashing inputs and scalar vector metadata, never full vectors.
    statement = (
        select(
            Job.id, Job.title, Job.description, Job.location, Job.is_remote,
            Job.department, Job.employment_type, Job.salary_text,
            Company.name.label("company_name"),
            Embedding.model.label("embedding_model"),
            Embedding.content_hash.label("embedding_hash"),
        )
        .outerjoin(Company, Company.id == Job.company_id)
        .outerjoin(Embedding, Embedding.job_id == Job.id)
        .where(Job.user_id.is_(None), Job.is_active.is_(True))
        .order_by(Job.id).limit(page_size)
    )
    if after_id is not None:
        statement = statement.where(Job.id > after_id)
    return statement


def pending_job_ids(db: Session, limit: int, *, page_size: int = SCAN_PAGE_SIZE) -> list[UUID]:
    """Detect missing, invalidated, and legacy non-null stale hashes by content.

    The scan advances past current rows using keyset pagination. Applying the
    embedding limit before checking hashes would miss stale rows beyond the first
    page of already-current jobs.
    """
    if limit < 1 or page_size < 1:
        raise ValueError("Backfill limits must be positive")
    pending = []
    after_id = None
    scanned = 0
    while len(pending) < limit:
        rows = db.execute(job_page_statement(page_size, after_id)).mappings().all()
        if not rows:
            break
        for row in rows:
            scanned += 1
            try:
                expected = content_hash(job_text(SimpleNamespace(**row)), settings.voyage_model, "document")
            except (ValueError, TypeError):
                log.warning("Skipping unhashable job job_id=%s", row["id"])
                continue
            if row["embedding_model"] != settings.voyage_model or row["embedding_hash"] != expected:
                pending.append(row["id"])
                if len(pending) == limit:
                    break
        after_id = rows[-1]["id"]
    log.info("backfill scan: checked=%d pending=%d", scanned, len(pending))
    return pending


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    engine = make_engine()
    try:
        session_factory = make_session_factory(engine)
        with session_factory.begin() as session:
            job_ids = pending_job_ids(session, args.limit)
            embedded = embed_job_postings(session, job_ids)
        logging.info("backfill: selected=%d embedded=%d", len(job_ids), embedded)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
