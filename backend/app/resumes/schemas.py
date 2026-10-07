from pydantic import BaseModel


class ProjectEntry(BaseModel):
    title: str
    stack_raw: str
    date: str | None = None
    bullets: list[str]


class ResumeUploadResponse(BaseModel):
    filename: str
    page_count: int
    word_count: int
    sections_detected: list[str]
    skills: dict[str, list[str]]
    projects: list[ProjectEntry]
    text: str
