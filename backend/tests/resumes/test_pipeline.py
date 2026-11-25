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


def test_extracted_text_is_bounded(sample_pdf, monkeypatch):
    monkeypatch.setattr("libraries.resumes.parser.MAX_EXTRACTED_CHARACTERS", 20)
    with pytest.raises(PDFParseError, match="too much extracted text"):
        extract_text(sample_pdf)


def test_pdf_deadline_terminates_worker():
    import multiprocessing
    import time
    from libraries.resumes.pdf_worker import PDFTimeoutError, run_pdf_task

    before = {child.pid for child in multiprocessing.active_children()}
    with pytest.raises(PDFTimeoutError, match="timed out"):
        run_pdf_task(time.sleep, 30, timeout=0.05)
    assert {child.pid for child in multiprocessing.active_children()} == before
