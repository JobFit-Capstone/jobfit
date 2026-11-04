"""Generate vectors for shared jobs that do not have a current embedding.

Run from ``backend`` after applying the job embeddings migration:
    python -m scripts.embed_jobs --limit 1000
"""

from __future__ import annotations

import argparse
import logging

from config.settings import settings
from database.session import make_engine, make_session_factory
from models.embedding import Embedding
from models.job import Job
from services.job_embedding_service import embed_job_postings
from sqlalchemy import or_, select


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
            stmt = (
                select(Job.id)
                .outerjoin(Embedding, Embedding.job_id == Job.id)
                .where(
                    Job.user_id.is_(None),
                    Job.is_active.is_(True),
                    or_(
                        Embedding.id.is_(None),
                        Embedding.model != settings.voyage_model,
                        Embedding.content_hash.is_(None),
                    ),
                )
                .order_by(Job.first_seen_at, Job.id)
                .limit(args.limit)
            )
            job_ids = list(session.scalars(stmt))
            embedded = embed_job_postings(session, job_ids)
        logging.info("backfill: selected=%d embedded=%d", len(job_ids), embedded)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
