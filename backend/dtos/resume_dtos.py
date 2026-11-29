from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from dtos.feedback_dtos import ResumeFeedback

class ProjectEntry(BaseModel):
    title: str
    stack_raw: str = ""
    date: str | None = None
    bullets: list[str] = Field(default_factory=list)


class ParsedResume(BaseModel):
    text: str
    sections: dict[str, list[str]]
    skills: dict[str, list[str]]
    projects: list[ProjectEntry]
    education: list[str]
    experience: list[str]


class ResumeUploadResponse(BaseModel):
    resume_id: UUID
    filename: str | None
    page_count: int
    word_count: int
    parsed_resume: ParsedResume
    feedback: ResumeFeedback = Field(default_factory=ResumeFeedback)


class ResumeListItem(BaseModel):
    resume_id: UUID
    filename: str | None
    created_at: datetime


class ResumeListResponse(BaseModel):
    items: list[ResumeListItem]
    # The resume used for job matching: the one chosen on the profile, else the
    # newest. None only when there are no resumes.
    active_resume_id: UUID | None = None
