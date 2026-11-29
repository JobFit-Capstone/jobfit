import pymupdf
import pytest

# Mirrors what PyMuPDF typically extracts from a compiled LaTeX resume.
SAMPLE_RESUME_LINES = [
    "Jane Doe",
    "jane.doe@email.com | (555) 123-4567 | github.com/janedoe",
    "EDUCATION",
    "California State University, Fullerton",
    "B.S. Computer Science, Expected December 2026",
    "TECHNICAL SKILLS",
    "Languages: Python, C++, Java, JavaScript, SQL",
    "Frameworks & Libraries: React.js, FastAPI, spaCy, scikit-learn",
    "Databases: PostgreSQL, MySQL, MongoDB",
    "PROJECTS",
    "JobFit - Resume Scoring Platform | React.js, Python, PostgreSQL 2026",
    "• Built REST endpoints that connect NLP models to a React front end.",
    "• Designed the PostgreSQL schema for resumes and job postings.",
    "Movie Watchlist App | Node.js, Express, MongoDB",
    "May 2026",
    "• Engineered JWT authentication with bcrypt password hashing and",
    "protected CRUD routes.",
    "EXTRACURRICULAR ACTIVITIES",
    "Member, ACM Student Chapter",
]


@pytest.fixture
def sample_text() -> str:
    return "\n".join(SAMPLE_RESUME_LINES)


@pytest.fixture
def make_pdf():
    """Build a PDF in memory from a list of lines (no fixture file needed)."""

    def _make(lines: list[str] | None) -> bytes:
        doc = pymupdf.open()
        page = doc.new_page()
        y = 72
        for line in lines or []:
            page.insert_text((60, y), line, fontsize=10)
            y += 16
        return doc.tobytes()

    return _make


@pytest.fixture
def sample_pdf(make_pdf) -> bytes:
    return make_pdf(SAMPLE_RESUME_LINES)
