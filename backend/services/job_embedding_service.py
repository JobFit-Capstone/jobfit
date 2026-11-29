"""Create and refresh embeddings for shared job postings."""

from __future__ import annotations

import logging
from uuid import UUID

from config.settings import settings
from libraries.embeddings import voyage_client
from libraries.embeddings.text_builder import content_hash, job_text
from libraries.embeddings.voyage_client import VoyageEmbeddingError
from models.job import Job
from repositories.embedding_repository import JobEmbeddingRepository
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import DataError, IntegrityError

log = logging.getLogger(__name__)
BATCH_SIZE = 32


class JobEmbeddingService:
    def __init__(self, repository: JobEmbeddingRepository):
        self.repository = repository

    def embed_jobs(self, job_ids: list[UUID]) -> int:
        """Embed new/changed jobs, returning the number of vectors written."""
        api_key = settings.voyage_api_key
        if api_key is None or not api_key.get_secret_value().strip():
            log.info("Skipping job embeddings because VOYAGE_API_KEY is unset")
            return 0
        if not job_ids:
            return 0

        unique_ids = list(dict.fromkeys(job_ids))
        jobs = self.repository.db.scalars(
            select(Job)
            .options(joinedload(Job.company))
            .where(Job.id.in_(unique_ids), Job.user_id.is_(None))
        ).all()
        existing = self.repository.get_for_jobs([job.id for job in jobs])
        pending: list[tuple[Job, str, str]] = []
        for job in jobs:
            try:
                text = job_text(job)
            except ValueError as exc:
                log.info("Skipping job %s embedding: %s", job.id, exc)
                continue
            digest = content_hash(text, settings.voyage_model, "document")
            vector = existing.get(job.id)
            if vector and vector.model == settings.voyage_model and vector.content_hash == digest:
                continue
            if vector is not None:
                vector.content_hash = None
            pending.append((job, text, digest))

        written = 0
        for start in range(0, len(pending), BATCH_SIZE):
            for job, digest, vector in self._embed_batch(pending[start : start + BATCH_SIZE]):
                try:
                    with self.repository.db.begin_nested():
                        self.repository.upsert_job(
                            job_id=job.id, model=settings.voyage_model,
                            content_hash=digest, vector=vector,
                        )
                except (DataError, IntegrityError) as exc:
                    log.warning("Skipping job vector job_id=%s type=%s", job.id, type(exc).__name__)
                    continue
                written += 1
        return written

    def _embed_batch(self, batch):
        try:
            vectors = voyage_client.embed_texts(
                [text for _, text, _ in batch], input_type="document"
            )
        except VoyageEmbeddingError as exc:
            # Invalid input is isolated by bisection. Do not amplify a provider
            # outage or a rate limit with per-record retry storms.
            if exc.status_code in {400, 413, 422} and len(batch) > 1:
                middle = len(batch) // 2
                yield from self._embed_batch(batch[:middle])
                yield from self._embed_batch(batch[middle:])
            else:
                log.warning("Embedding batch deferred jobs=%d status=%s retryable=%s",
                            len(batch), exc.status_code, exc.retryable)
            return
        for (job, _, digest), vector in zip(batch, vectors, strict=True):
            yield job, digest, vector


def embed_job_postings(db: Session, job_ids: list[UUID]) -> int:
    """Convenience entry point for ingestion and live job search."""
    return JobEmbeddingService(JobEmbeddingRepository(db)).embed_jobs(job_ids)
