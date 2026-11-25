"""Serialize original-PDF writes with deletion of the owned resume."""

import logging
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.concurrency import run_in_threadpool

from libraries.resume_pdf_storage import (
    ResumePdfStorage, StorageDeletionError, StorageUploadError, resume_pdf_storage,
)
from libraries.resumes import parser
from libraries.resumes.pdf_worker import run_pdf_task
from repositories.resume_repository import ResumeRepository, function_scoped_resume_repository
from services.resume_service import MAX_UPLOAD_BYTES

log = logging.getLogger(__name__)


class ResumePdfService:
    def __init__(self, repository: ResumeRepository, storage: ResumePdfStorage):
        self.repository = repository
        self.storage = storage

    async def store(self, resume_id: UUID, user_id: UUID, contents: bytes) -> None:
        if len(contents) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "File exceeds the 5 MiB limit.")
        if not contents.startswith(b"%PDF-"):
            raise HTTPException(400, "File is not a valid PDF.")
        # Deletion takes this same row lock. A delayed request after deletion
        # cannot reach Storage; a deletion during upload waits until we finish.
        resume = await self.repository.lock_owned_resume_for_upload(resume_id, user_id)
        if resume is None:
            raise HTTPException(404, "Resume not found")
        try:
            parsed = await run_in_threadpool(run_pdf_task, parser.extract_text, contents)
        except parser.PDFParseError as exc:
            raise HTTPException(422, str(exc)) from None
        if parsed.text != resume.raw_text:
            raise HTTPException(409, "This PDF does not match the saved resume.")
        try:
            await run_in_threadpool(self.storage.upload_pdf, user_id, resume_id, contents)
        except StorageUploadError as exc:
            log.warning("Resume PDF upload deferred status=%s", exc.status_code)
            raise HTTPException(503, "Could not store the resume PDF. Please retry.") from None

        # Defense in depth for an out-of-band deletion or ownership change.
        # The Storage trigger also checks/locks the parent at metadata insertion,
        # covering an upstream upload that finishes after our HTTP timeout.
        if await self.repository.get_resume(resume_id, user_id) is None:
            try:
                await run_in_threadpool(self.storage.delete_pdf, user_id, resume_id)
            except StorageDeletionError as exc:
                log.warning("Late resume PDF cleanup deferred status=%s", exc.status_code)
                raise HTTPException(503, "Could not clean up the resume PDF. Please retry.") from None
            raise HTTPException(404, "Resume not found")


def resume_pdf_service(
    repository: ResumeRepository = Depends(function_scoped_resume_repository),
    storage: ResumePdfStorage = Depends(resume_pdf_storage),
) -> ResumePdfService:
    return ResumePdfService(repository, storage)
