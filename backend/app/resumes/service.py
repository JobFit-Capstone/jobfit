from dataclasses import dataclass

from app.resumes import parser
from app.resumes.sections import parse_projects, parse_skills, split_sections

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
    projects: list[dict]


def process_resume(contents: bytes) -> ProcessedResume:
    if len(contents) > MAX_UPLOAD_BYTES:
        raise InvalidUploadError("File exceeds the 5 MB limit.", 413)
    # content_type comes from the client and can be spoofed,
    # so also check the PDF magic bytes
    if not contents.startswith(b"%PDF-"):
        raise InvalidUploadError("File is not a valid PDF.")

    parsed = parser.extract_text(contents)  # raises parser.PDFParseError subclasses
    sections = split_sections(parsed.text)

    return ProcessedResume(
        page_count=parsed.page_count,
        word_count=parsed.word_count,
        text=parsed.text,
        sections=sections,
        skills=parse_skills(sections.get("skills", [])),
        projects=parse_projects(sections.get("projects", [])),
    )
