"""Persistence for resume embedding vectors."""

from uuid import UUID

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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


def embedding_repository(
    db: AsyncSession = Depends(get_db),
) -> EmbeddingRepository:
    return EmbeddingRepository(db)
