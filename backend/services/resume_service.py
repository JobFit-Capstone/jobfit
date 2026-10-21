from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool

from models.resume import Resume
from models.resume_sections import ResumeSections

from dtos.resume_dtos import ParsedResume, ResumeUploadResponse

from repositories.resume_repository import (
    ResumeRepository,
    resume_repository
)

from repositories.resume_sections_repository import (
    ResumeSectionsRepository,
    resume_sections_repository
)

from repositories.profile_repository import (
    ProfileRepository,
    profile_repository
)

from libraries.resumes import parser
from libraries.resumes.sections import parse_projects, parse_skills, split_sections

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

class ResumeService:
    def __init__(
            self,
            resume_repository: ResumeRepository,
            resume_sections_repository: ResumeSectionsRepository,
            profile_repository: ProfileRepository
        ):
        self.resume_repository = resume_repository
        self.resume_sections_repository = resume_sections_repository
        self.profile_repository = profile_repository

    async def upload_resume(
            self,
            profile_id: UUID,
            file_name: str | None,
            contents: bytes
        ) -> ResumeUploadResponse:
        if len(contents) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="File exceeds the 5 MB limit."
            )

        if not contents.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is not a valid PDF."
            )

        profile = await self.profile_repository.get_profile(profile_id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID '{profile_id}' not found."
            )

        try:
            # PyMuPDF is synchronous and CPU-bound, so run it off the event loop
            parsed = await run_in_threadpool(parser.extract_text, contents)
        except parser.PDFParseError as exc:
            # covers encrypted, empty/scanned, too-long and corrupt PDFs
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc)
            )

        sections = split_sections(parsed.text)

        resume = await self.resume_repository.insert_resume(
            Resume(
                user_id=profile_id,
                file_name=file_name,
                raw_text=parsed.text
            )
        )

        # split_sections preserves document order, so its index is the sort order
        await self.resume_sections_repository.insert_resume_sections([
            ResumeSections(
                resume_id=resume.id,
                section_type=section_type,
                content="\n".join(lines),
                sort_order=sort_order
            )
            for sort_order, (section_type, lines) in enumerate(sections.items())
        ])

        return ResumeUploadResponse(
            resume_id=resume.id,
            filename=file_name,
            page_count=parsed.page_count,
            word_count=parsed.word_count,
            parsed_resume=ParsedResume(
                text=parsed.text,
                sections=sections,
                skills=parse_skills(sections.get("skills", [])),
                projects=parse_projects(sections.get("projects", [])),
                education=sections.get("education", []),
                experience=sections.get("experience", []),
            ),
        )

def resume_service(
    resume_repository: ResumeRepository = Depends(resume_repository),
    resume_sections_repository: ResumeSectionsRepository = Depends(resume_sections_repository),
    profile_repository: ProfileRepository = Depends(profile_repository)
) -> ResumeService:
    return ResumeService(
        resume_repository,
        resume_sections_repository,
        profile_repository
    )
