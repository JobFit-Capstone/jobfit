import json
from collections.abc import AsyncIterator
from contextlib import aclosing
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool

from config.settings import settings
from dtos.resume_editor_dtos import (
    EditorChatRequest,
    EditorDocumentResponse,
    ResumeDocument,
    TargetJob,
)
from libraries.resumes.document_import import (
    DocumentTooLargeError,
    document_from_text,
    document_with_page_count_from_pdf,
)
from libraries.resumes.document_render import SinglePageOverflow, render_pdf
from libraries.resumes.parser import PDFParseError
from libraries.resumes.pdf_worker import PDFTimeoutError, run_pdf_task
from models.resume import Resume
from repositories.resume_repository import ResumeRepository, function_scoped_resume_repository
from repositories.target_job_repository import TargetJobRepository, target_job_repository
from repositories.ai_usage_repository import AiUsageRepository, ai_usage_repository
from services.resume_edit_agent import Event, ResumeEditAgent, resume_edit_agent
from services.resume_service import MAX_UPLOAD_BYTES


class ResumeEditorService:
    def __init__(
        self,
        resume_repository: ResumeRepository,
        target_job_repository: TargetJobRepository,
        agent: ResumeEditAgent,
        usage_repository: AiUsageRepository,
    ):
        self.resume_repository = resume_repository
        self.target_job_repository = target_job_repository
        self.agent = agent
        self.usage_repository = usage_repository

    async def _owned_resume(self, profile_id: UUID, resume_id: UUID) -> Resume:
        resume = await self.resume_repository.get_resume(resume_id, profile_id)
        if resume is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
        return resume

    async def load_document(
        self, profile_id: UUID, resume_id: UUID, pdf: bytes | None
    ) -> EditorDocumentResponse:
        resume = await self._owned_resume(profile_id, resume_id)
        if pdf is not None and len(pdf) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="File exceeds the 5 MB limit.",
            )

        document: ResumeDocument | None = None
        source_page_count = None
        source = "text"
        try:
            if pdf and pdf.startswith(b"%PDF-"):
                try:
                    # PyMuPDF is synchronous and CPU-bound, so keep it off the event loop.
                    document, source_page_count = await run_in_threadpool(run_pdf_task, document_with_page_count_from_pdf, pdf)
                    source = "pdf"
                except PDFParseError as exc:
                    if isinstance(exc, PDFTimeoutError):
                        raise HTTPException(422, str(exc)) from None
                    document = None  # Fall back to the text saved at upload.
            if document is None:
                document = document_from_text(resume.raw_text)
        except DocumentTooLargeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
            ) from exc

        if not document.blocks:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="This resume has no text to edit.",
            )
        return EditorDocumentResponse(
            resume_id=resume.id, filename=resume.file_name, source=source, document=document,
            ai_enabled=self.agent.configured, source_page_count=source_page_count,
        )

    async def render_pdf(
        self, profile_id: UUID, resume_id: UUID, document: ResumeDocument, *, single_page: bool = False
    ) -> bytes:
        await self._owned_resume(profile_id, resume_id)
        if not document.blocks:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="The resume is empty.",
            )
        try:
            return await run_in_threadpool(render_pdf, document, single_page=single_page)
        except SinglePageOverflow as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc

    async def chat(
        self, profile_id: UUID, resume_id: UUID, request: EditorChatRequest
    ) -> AsyncIterator[str]:
        """Validate the request, then return the stream of server-sent events.

        Everything that can fail with an HTTP status happens before streaming
        starts; the stream itself reports problems as error events.
        """
        await self._owned_resume(profile_id, resume_id)
        if not self.agent.configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI editing is not configured on this server.",
            )

        job_ids = list(dict.fromkeys(request.job_ids))
        jobs = await self.target_job_repository.get_jobs(job_ids, profile_id)
        if len(jobs) != len(job_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="A tagged job could not be found.",
            )
        targets = [
            TargetJob(
                id=job.id, title=job.title, company=job.company_name,
                location=job.location, description=job.description,
            )
            for job in sorted(jobs, key=lambda job: job_ids.index(job.id))
        ]
        message = request.message
        if request.single_page:
            message += (
                "\n\nLayout constraint: keep this resume to one page. Prefer concise rewrites of "
                "existing bullets. Keep facts intact and avoid adding sections unless they are essential."
            )
        allowed = await run_in_threadpool(
            self.usage_repository.reserve_chat, profile_id, settings.ai_daily_chat_limit,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily AI chat limit reached. Please try again after midnight UTC.",
            )
        events = self.agent.run(request.document, message, request.history, targets)
        return _server_sent_events(events)


async def _server_sent_events(events: AsyncIterator[Event]) -> AsyncIterator[str]:
    async with aclosing(events):
        async for event in events:
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def resume_editor_service(
    resume_repository: ResumeRepository = Depends(function_scoped_resume_repository),
    target_job_repository: TargetJobRepository = Depends(target_job_repository),
    agent: ResumeEditAgent = Depends(resume_edit_agent),
    usage_repository: AiUsageRepository = Depends(ai_usage_repository),
) -> ResumeEditorService:
    return ResumeEditorService(resume_repository, target_job_repository, agent, usage_repository)
