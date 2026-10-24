from dataclasses import dataclass

from libraries.resumes import parser
from dtos.resume_dtos import ProjectEntry
from libraries.resumes.sections import parse_projects, parse_skills, split_sections

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class InvalidUploadError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


@dataclass
class ProcessedResume:
    page_count: int
    word_count: int
    text: str
    sections: dict[str, list[str]]
    skills: dict[str, list[str]]
    projects: list[ProjectEntry]
    education: list[str]
    experience: list[str]


def process_resume(contents: bytes) -> ProcessedResume:
    if len(contents) > MAX_UPLOAD_BYTES:
        raise InvalidUploadError("File exceeds the 5 MB limit.", 413)

    if not contents.startswith(b"%PDF-"):
        raise InvalidUploadError("File is not a valid PDF.")

    parsed = parser.extract_text(contents)
    sections = split_sections(parsed.text)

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
