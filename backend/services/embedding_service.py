"""Resume embedding orchestration; job embeddings are intentionally deferred."""

import logging
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool

from config.settings import settings
from database.session import get_db
from libraries.embeddings import voyage_client
from libraries.embeddings.text_builder import content_hash, resume_text
from libraries.embeddings.voyage_client import VoyageEmbeddingError
from repositories.embedding_repository import EmbeddingRepository, embedding_repository

log = logging.getLogger(__name__)


class ResumeEmbeddingService:
    def __init__(self, repository: EmbeddingRepository):
        self.repository = repository

    async def embed_resume(
        self,
        resume_id: UUID,
        sections: dict[str, list[str]],
    ) -> bool:
        """Create or refresh a resume vector; return False if Voyage is disabled."""
        api_key = settings.voyage_api_key
        if api_key is None or not api_key.get_secret_value().strip():
            log.warning("Skipping resume embedding because VOYAGE_API_KEY is unset")
            return False

        try:
            text = resume_text(sections)
        except ValueError as exc:
            log.warning("Skipping resume embedding: %s", exc)
            return False
        text_hash = content_hash(text, settings.voyage_model)
        existing = await self.repository.get_for_resume(resume_id)
        if (
            existing is not None
            and existing.model == settings.voyage_model
            and existing.content_hash == text_hash
        ):
            return True

        try:
            vector = await run_in_threadpool(voyage_client.embed_resume, text)
        except VoyageEmbeddingError as exc:
            log.exception("Voyage resume embedding request failed")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Resume embedding is temporarily unavailable. Please retry.",
            ) from exc
        await self.repository.upsert_resume(
            resume_id=resume_id,
            model=settings.voyage_model,
            content_hash=text_hash,
            vector=vector,
        )
        return True


def resume_embedding_service(
    repository: EmbeddingRepository = Depends(embedding_repository),
) -> ResumeEmbeddingService:
    return ResumeEmbeddingService(repository)
