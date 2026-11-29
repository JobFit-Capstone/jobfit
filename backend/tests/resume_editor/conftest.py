import pytest

from dtos.resume_editor_dtos import ResumeBlock, ResumeDocument
from tests.resumes.conftest import SAMPLE_RESUME_LINES

SAMPLE_BLOCKS = [
    ("name", "Jane Doe", ""),
    ("contact", "jane.doe@email.com | (555) 123-4567 | github.com/janedoe", ""),
    ("section", "Summary", ""),
    ("text", "Backend-leaning engineer who builds data-heavy web applications with Python and "
             "React, turning messy requirements into reliable, well-tested, efficient services.", ""),
    ("section", "Experience", ""),
    ("entry", "Software Engineer Intern, Acme Corp", "Jun 2025 – Aug 2025"),
    ("subentry", "Platform Team", "San Francisco, CA"),
    ("bullet", "Built REST endpoints that connect NLP models to a React front end, cutting "
               "p95 latency by 40% across production traffic.", ""),
    ("bullet", "Designed the PostgreSQL schema for resumes and job postings.", ""),
    ("section", "Education", ""),
    ("entry", "California State University, Fullerton", "Expected Dec 2026"),
    ("subentry", "B.S. Computer Science", ""),
    ("section", "Technical Skills", ""),
    ("text", "Languages: Python, C++, Java, JavaScript, SQL", ""),
    ("text", "Frameworks: React.js, FastAPI, spaCy, scikit-learn", ""),
]


@pytest.fixture
def sample_text() -> str:
    """Text as PyMuPDF extracts it from a compiled LaTeX resume."""
    return "\n".join(SAMPLE_RESUME_LINES)


@pytest.fixture
def sample_document() -> ResumeDocument:
    return ResumeDocument(blocks=[
        ResumeBlock(id=f"b{index}", kind=kind, text=text, meta=meta)
        for index, (kind, text, meta) in enumerate(SAMPLE_BLOCKS, start=1)
    ])
