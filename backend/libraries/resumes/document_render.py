"""Render a resume document to PDF with PyMuPDF's HTML layout engine.

The frontend preview (ResumeDocumentView.tsx) mirrors these styles so the
saved PDF matches what the user approved. Keep the two in sync.
"""

import io
from html import escape

import pymupdf

from dtos.resume_editor_dtos import ResumeBlock, ResumeDocument
from libraries.resumes.document_import import LABEL_LINE

PAGE = pymupdf.paper_rect("letter")
MARGIN = 36  # 0.5 in

RESUME_CSS = """
* { font-family: sans-serif; }
body { font-size: 10.5pt; line-height: 1.25; color: #111111; }
.name { font-size: 20pt; font-weight: bold; text-align: center; margin: 0 0 2pt 0; }
.contact { font-size: 9.5pt; text-align: center; color: #333333; margin: 0; }
.section { font-size: 11pt; font-weight: bold; border-bottom: 0.75pt solid #111111;
  margin: 10pt 0 4pt 0; padding-bottom: 1pt; }
table.row { width: 100%; border-collapse: collapse; margin: 6pt 0 0 0; }
table.row td { padding: 0; vertical-align: top; }
td.meta { text-align: right; white-space: nowrap; padding-left: 8pt; }
table.entry td { font-weight: bold; }
table.entry td.meta { font-weight: normal; }
table.subentry { margin: 0; }
table.subentry td { font-style: italic; font-size: 10pt; }
.bullet { margin: 1pt 0 0 14pt; text-indent: -9pt; }
.text { margin: 2pt 0 0 0; }
"""


def _row(block: ResumeBlock) -> str:
    meta = f'<td class="meta">{escape(block.meta)}</td>' if block.meta else ""
    return f'<table class="row {block.kind}"><tr><td>{escape(block.text)}</td>{meta}</tr></table>'


def _text(block: ResumeBlock) -> str:
    # "Languages: Python, SQL" renders with a bold label, like the preview.
    if LABEL_LINE.match(block.text):
        label, _, rest = block.text.partition(":")
        return f'<p class="text"><b>{escape(label)}:</b>{escape(rest)}</p>'
    return f'<p class="text">{escape(block.text)}</p>'


def block_html(block: ResumeBlock) -> str:
    match block.kind:
        case "name":
            return f'<div class="name">{escape(block.text)}</div>'
        case "contact":
            return f'<div class="contact">{escape(block.text)}</div>'
        case "section":
            return f'<div class="section">{escape(block.text.upper())}</div>'
        case "entry" | "subentry":
            return _row(block)
        case "bullet":
            return f'<p class="bullet">• {escape(block.text)}</p>'
        case _:
            return _text(block)


def document_html(document: ResumeDocument) -> str:
    return "\n".join(block_html(block) for block in document.blocks)


def render_pdf(document: ResumeDocument) -> bytes:
    story = pymupdf.Story(html=document_html(document), user_css=RESUME_CSS)
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    frame = PAGE + (MARGIN, MARGIN, -MARGIN, -MARGIN)
    more = True
    while more:
        device = writer.begin_page(PAGE)
        more, _ = story.place(frame)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()
