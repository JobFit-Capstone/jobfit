import pytest

from libraries.resumes.parser import NoTextFoundError, PDFParseError, extract_text
from libraries.resumes.sections import parse_projects, parse_skills, split_sections


def test_pdf_to_structured_resume(sample_pdf):
    parsed = extract_text(sample_pdf)
    assert parsed.page_count == 1
    assert "FastAPI" in parsed.text

    sections = split_sections(parsed.text)
    assert {"education", "skills", "projects"} <= set(sections)

    skills = parse_skills(sections["skills"])
    assert "Python" in skills["Languages"]

    projects = parse_projects(sections["projects"])
    assert len(projects) == 2
    assert projects[0].bullets


def test_blank_pdf_raises(make_pdf):
    with pytest.raises(NoTextFoundError):
        extract_text(make_pdf(None))


def test_garbage_bytes_raise():
    with pytest.raises(PDFParseError):
        extract_text(b"not a pdf")
