from uuid import UUID

from pydantic import BaseModel, Field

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
