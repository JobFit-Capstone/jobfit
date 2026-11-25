"""Remove Storage bytes before committing removal of the owned resume row."""

import logging
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.concurrency import run_in_threadpool

from libraries.resume_pdf_storage import ResumePdfStorage, StorageDeletionError, resume_pdf_storage
from repositories.resume_repository import ResumeRepository, function_scoped_resume_repository

log = logging.getLogger(__name__)


class ResumeDeletionService:
    def __init__(self, repository: ResumeRepository, storage: ResumePdfStorage):
        self.repository = repository
        self.storage = storage

    async def delete(self, resume_id: UUID, user_id: UUID) -> None:
        # Serialize concurrent deletes, and establish ownership before privileged
        # Storage access. A missing/foreign resume remains an idempotent 204.
        resume = await self.repository.lock_owned_resume(resume_id, user_id)
        if resume is None:
            return
        try:
            await run_in_threadpool(self.storage.delete_pdf, user_id, resume_id)
        except StorageDeletionError as exc:
            log.warning("Resume PDF deletion deferred status=%s", exc.status_code)
            # The DB dependency rolls back; the row remains available for retry.
            raise HTTPException(503, "Could not delete the resume PDF. Please retry.") from None
        # If this write/commit fails, retrying Storage deletion is harmless.
        await self.repository.delete_resume(resume_id, user_id)


def resume_deletion_service(
    repository: ResumeRepository = Depends(function_scoped_resume_repository),
    storage: ResumePdfStorage = Depends(resume_pdf_storage),
) -> ResumeDeletionService:
    return ResumeDeletionService(repository, storage)
