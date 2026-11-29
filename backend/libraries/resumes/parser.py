import re
from dataclasses import dataclass

import pymupdf

MAX_PAGES = 10
MAX_EXTRACTED_CHARACTERS = 200_000


class PDFParseError(Exception):
    """The file could not be read as a PDF."""


class EncryptedPDFError(PDFParseError):
    """The PDF is protected."""


class NoTextFoundError(PDFParseError):
    """No extraction text, e.g. a scanned or image-only PDF."""


@dataclass
class ParsedResume:
    text: str
    pages: list[str]
    page_count: int
    word_count: int


def _clean(text: str) -> str:
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(pdf_bytes: bytes) -> ParsedResume:
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFParseError("Could not open file as a PDF") from exc

    with doc:
        if doc.needs_pass:
            raise EncryptedPDFError("PDF is protected.")
        if doc.page_count > MAX_PAGES:
            raise PDFParseError(f"PDF has more than {MAX_PAGES} pages.")
        # Expand ligatures ("ﬃ" -> "ffi") so keywords like "efficient" match.
        flags = pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_PRESERVE_LIGATURES
        pages = []
        characters = 0
        for page in doc:
            text = page.get_text("text", sort=True, flags=flags)
            characters += len(text)
            if characters > MAX_EXTRACTED_CHARACTERS:
                raise PDFParseError("PDF contains too much extracted text.")
            pages.append(_clean(text))
        page_count = doc.page_count

    text = "\n\n".join(p for p in pages if p)
    if not text:
        raise NoTextFoundError("No extractable text found (scanned PDF?).")

    return ParsedResume(
        text=text, pages=pages, page_count=page_count, word_count=len(text.split())
    )
