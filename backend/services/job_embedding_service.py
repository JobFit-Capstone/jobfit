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
            pending.append((job, text, digest))

        written = 0
        try:
            for start in range(0, len(pending), BATCH_SIZE):
                batch = pending[start : start + BATCH_SIZE]
                vectors = voyage_client.embed_texts(
                    [text for _, text, _ in batch], input_type="document"
                )
                for (job, _, digest), vector in zip(batch, vectors, strict=True):
                    self.repository.upsert_job(
                        job_id=job.id,
                        model=settings.voyage_model,
                        content_hash=digest,
                        vector=vector,
                    )
                    written += 1
        except VoyageEmbeddingError:
            log.exception("Voyage job embedding request failed")
            raise
        return written


def embed_job_postings(db: Session, job_ids: list[UUID]) -> int:
    """Convenience entry point for ingestion and live job search."""
    return JobEmbeddingService(JobEmbeddingRepository(db)).embed_jobs(job_ids)
