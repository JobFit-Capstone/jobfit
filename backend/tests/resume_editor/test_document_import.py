import pymupdf
import pytest

from dtos.resume_editor_dtos import ResumeBlock, ResumeDocument
from libraries.resumes.document_import import (
    DocumentTooLargeError,
    document_from_pdf,
    document_from_text,
)
from libraries.resumes.document_render import document_html, render_pdf
from libraries.resumes.parser import extract_text


def shape(document: ResumeDocument) -> list[tuple[str, str, str]]:
    return [(block.kind, block.text, block.meta) for block in document.blocks]


def test_rendered_pdf_imports_back_to_the_same_document(sample_document):
    pdf = render_pdf(sample_document)

    assert shape(document_from_pdf(pdf)) == shape(sample_document)


def test_rendered_pdf_text_has_no_ligature_glyphs(sample_document):
    # The parser feeds keyword matching, so "efficient" must not come back as "eﬃcient".
    text = extract_text(render_pdf(sample_document)).text
    assert "efficient" in text and "traffic" in text
    assert not any("ﬀ" <= char <= "ﬆ" for char in text)


def test_long_documents_render_onto_more_pages(sample_document):
    blocks = list(sample_document.blocks) + [
        ResumeBlock(id=f"x{index}", kind="bullet", text="Shipped a feature that customers asked for. " * 3)
        for index in range(80)
    ]
    pdf = render_pdf(ResumeDocument(blocks=blocks))
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        assert doc.page_count >= 2


def test_html_escapes_user_text():
    document = ResumeDocument(blocks=[ResumeBlock(id="b1", kind="text", text="<script>x</script> & co")])
    assert "<script>" not in document_html(document)
    assert "&lt;script&gt;" in document_html(document)


def test_text_label_renders_bold():
    document = ResumeDocument(blocks=[ResumeBlock(id="b1", kind="text", text="Languages: Python")])
    assert "<b>Languages:</b> Python" in document_html(document)


def make_pdf(rows: list[list[tuple[float, str, str, float]]]) -> bytes:
    """Rows of (x, text, font, size) pieces drawn on one baseline each."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for row in rows:
        for x, text, font, size in row:
            page.insert_text((x, y), text, fontname=font, fontsize=size)
        y += max(size for *_, size in row) * 1.3
    return doc.tobytes()


def test_pdf_import_uses_fonts_and_positions():
    pdf = make_pdf([
        [(200, "JANE DOE", "hebo", 20)],
        [(180, "jane@example.com | 555-0100", "helv", 10)],
        [(60, "WORK HISTORY", "hebo", 12)],
        [(60, "Data Analyst, Initech", "hebo", 10), (430, "Jan 2024 -", "helv", 10), (485, "Present", "helv", 10)],
        [(60, "Austin, TX", "heit", 10)],
        [(60, "•", "helv", 10), (70, "Automated weekly reporting in Python and", "helv", 10)],
        [(70, "cut prep time by half.", "helv", 10)],
    ])

    blocks = shape(document_from_pdf(pdf))

    assert blocks == [
        ("name", "JANE DOE", ""),
        ("contact", "jane@example.com | 555-0100", ""),
        ("section", "Work History", ""),
        ("entry", "Data Analyst, Initech", "Jan 2024 - Present"),
        ("subentry", "Austin, TX", ""),
        ("bullet", "Automated weekly reporting in Python and cut prep time by half.", ""),
    ]


def test_text_import_finds_sections_entries_and_wrapped_bullets(sample_text):
    blocks = shape(document_from_text(sample_text))

    assert blocks[0] == ("name", "Jane Doe", "")
    assert blocks[1][0] == "contact"
    assert ("section", "Technical Skills", "") in blocks
    assert ("text", "Languages: Python, C++, Java, JavaScript, SQL", "") in blocks
    assert ("entry", "JobFit - Resume Scoring Platform | React.js, Python, PostgreSQL", "2026") in blocks
    assert (
        "bullet",
        "Engineered JWT authentication with bcrypt password hashing and protected CRUD routes.",
        "",
    ) in blocks


def test_too_many_lines_is_rejected():
    with pytest.raises(DocumentTooLargeError):
        document_from_text("\n".join(f"• Bullet {index}" for index in range(500)))
