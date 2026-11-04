"""Persistence for resume and job embedding vectors."""

from uuid import UUID

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.session import get_db
from models.embedding import Embedding


class EmbeddingRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_for_resume(self, resume_id: UUID) -> Embedding | None:
        result = await self.db.execute(
            select(Embedding).where(Embedding.resume_id == resume_id)
        )
        return result.scalar_one_or_none()

    async def upsert_resume(
        self,
        *,
        resume_id: UUID,
        model: str,
        content_hash: str,
        vector: list[float],
    ) -> Embedding:
        embedding = await self.get_for_resume(resume_id)
        if embedding is None:
            embedding = Embedding(resume_id=resume_id)
            self.db.add(embedding)

        embedding.model = model
        embedding.content_hash = content_hash
        embedding.embedding = vector
        await self.db.flush()
        return embedding


class JobEmbeddingRepository:
    """Synchronous persistence used by the synchronous ATS ingestion path."""

    def __init__(self, db: Session):
        self.db = db

    def get_for_jobs(self, job_ids: list[UUID]) -> dict[UUID, Embedding]:
        if not job_ids:
            return {}
        rows = self.db.scalars(
            select(Embedding).where(Embedding.job_id.in_(job_ids))
        ).all()
        return {row.job_id: row for row in rows}

    def upsert_job(
        self, *, job_id: UUID, model: str, content_hash: str, vector: list[float]
    ) -> Embedding:
        embedding = self.db.scalar(
            select(Embedding).where(Embedding.job_id == job_id)
        )
        if embedding is None:
            embedding = Embedding(job_id=job_id)
            self.db.add(embedding)
        embedding.model = model
        embedding.content_hash = content_hash
        embedding.embedding = vector
        self.db.flush()
        return embedding


def embedding_repository(
    db: AsyncSession = Depends(get_db),
) -> EmbeddingRepository:
    return EmbeddingRepository(db)
