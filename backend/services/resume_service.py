from uuid import UUID

from fastapi import Depends, HTTPException, status

from sqlalchemy.exc import IntegrityError

from models.resume import Resume
from models.resume_sections import ResumeSections

from dtos.resume_dtos import ProcessedResume

from repositories.resume_repository import (
    ResumeRepository,
    resume_repository
)

from repositories.resume_sections_repository import (
    ResumeSectionsRepository,
    resume_sections_repository
)

from libraries.resumes import parser
from libraries.resumes.sections import parse_projects, parse_skills, split_sections

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
class InvalidUploadError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code

class ResumeService:
    def __init__(
            self,
            resume_repository: ResumeRepository,
            resume_sections_repository: ResumeSectionsRepository
        ):
        self.resume_repository = resume_repository
        self.resume_sections_repository = resume_sections_repository

    def process_resume(self, contents: bytes) -> ProcessedResume:
        if len(contents) > MAX_UPLOAD_BYTES:
            raise InvalidUploadError("File exceeds the 5 MB limit.", 413)

        if not contents.startswith(b"%PDF-"):
            raise InvalidUploadError("File is not a valid PDF.")

        # get profile id

        parsed = parser.extract_text(contents)

        # Insert into Resume Table
        '''
        resume = await self.resume_repository.insert_resume(
            Resume(
                user_id=profile_id,
                file_name="resume.pdf",
                raw_text=parsed.text
            )
        )
        '''
        
        sections = split_sections(parsed.text)

        # Insert into Resume Sections Table
        # We need section type + content tuples from split_sections

        return ProcessedResume(
            page_count=parsed.page_count,
            word_count=parsed.word_count,
            text=parsed.text,
            sections=sections,
            skills=parse_skills(sections.get("skills", [])),
            projects=parse_projects(sections.get("projects", [])),
            education=sections.get("education", []),
            experience=sections.get("experience", []),
        )

def resume_service(
    resume_repository: ResumeRepository = Depends(resume_repository),
    resume_sections_repository: ResumeSectionsRepository = Depends(resume_sections_repository)
) -> ResumeService:
    return ResumeService(
        resume_repository,
        resume_sections_repository
    )