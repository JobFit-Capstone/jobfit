"""Turn a resume PDF (or its extracted text) into an editable block document.

With a PDF, font size, weight, style, and position tell headings, entries,
and bullets apart. With text only, the same rules run on wording alone.
"""

import re
import statistics
from dataclasses import dataclass, field

import pymupdf
from libraries.resumes.parser import MAX_EXTRACTED_CHARACTERS

from dtos.resume_editor_dtos import (
    MAX_BLOCK_TEXT,
    MAX_BLOCKS,
    MAX_META_TEXT,
    BlockKind,
    ResumeBlock,
    ResumeDocument,
)
from libraries.resumes.parser import MAX_PAGES, EncryptedPDFError, NoTextFoundError, PDFParseError
from libraries.resumes.sections import BULLETS, DATE_RE, match_heading, merge_bullets

_BULLET_CHARS = "".join(BULLETS) + "▪•‣◦⁃ "
_BULLET_START = re.compile(rf"^[{re.escape(_BULLET_CHARS.strip())}]\s*")
_DATE_RANGE = rf"{DATE_RE}(?:\s*[-–—]+\s*(?:{DATE_RE}|Present|Current|Now))?"
_TRAILING_DATES = re.compile(rf"(?<!\S)({_DATE_RANGE})\s*$", re.I)
# "Expected May 2026" and similar read as one phrase, not a dates column.
_DATE_PHRASE = re.compile(r"(expected|anticipated|graduat\w*|since|in|of|by|until)\s*,?\s*$", re.I)
LABEL_LINE = re.compile(r"^[^:]{1,40}:\s")
_SMALL_CAPS_GAP = re.compile(r"\b([A-Z]) (?=[A-Z]{2,})")


class DocumentTooLargeError(ValueError):
    """The resume has more content than the editor supports."""


@dataclass
class Line:
    text: str
    size: float = 0.0
    bold: bool = False
    italic: bool = False
    x0: float = 0.0
    top: float = 0.0
    page: int = 0
    meta: str = ""


@dataclass
class _Piece:
    text: str
    x0: float
    x1: float
    top: float
    bottom: float
    size: float
    bold_chars: int
    italic_chars: int


def _is_bold(span: dict) -> bool:
    font = span.get("font", "").lower()
    return bool(span.get("flags", 0) & 16) or any(w in font for w in ("bold", "black", "heavy", "semibold"))


def _is_italic(span: dict) -> bool:
    font = span.get("font", "").lower()
    return bool(span.get("flags", 0) & 2) or "italic" in font or "oblique" in font


def _pieces(page: pymupdf.Page) -> list[_Piece]:
    pieces = []
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_LIGATURES
    for block in page.get_text("dict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            spans = [span for span in line["spans"] if span["text"].strip()]
            if not spans:
                continue
            text = "".join(span["text"] for span in line["spans"]).strip()
            x0, top, x1, bottom = line["bbox"]
            pieces.append(_Piece(
                text=text, x0=x0, x1=x1, top=top, bottom=bottom,
                size=max(span["size"] for span in spans),
                bold_chars=sum(len(s["text"].strip()) for s in spans if _is_bold(s)),
                italic_chars=sum(len(s["text"].strip()) for s in spans if _is_italic(s)),
            ))
    return pieces


def _rows(pieces: list[_Piece]) -> list[list[_Piece]]:
    """Group pieces that sit on the same baseline, e.g. a title and its dates."""
    rows: list[list[_Piece]] = []
    for piece in sorted(pieces, key=lambda p: (p.top, p.x0)):
        middle = (piece.top + piece.bottom) / 2
        if rows:
            last = rows[-1]
            top = min(p.top for p in last)
            bottom = max(p.bottom for p in last)
            if top <= middle <= bottom:
                last.append(piece)
                continue
        rows.append([piece])
    return [sorted(row, key=lambda p: p.x0) for row in rows]


def _read_pdf(pdf_bytes: bytes) -> tuple[list[Line], int]:
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFParseError("Could not open file as a PDF") from exc

    lines: list[Line] = []
    characters = 0
    with doc:
        if doc.needs_pass:
            raise EncryptedPDFError("PDF is protected.")
        page_count = doc.page_count
        if page_count > MAX_PAGES:
            raise PDFParseError(f"PDF has more than {MAX_PAGES} pages.")
        for page_number, page in enumerate(doc):
            width = page.rect.width
            pieces = _pieces(page)
            characters += sum(len(piece.text) for piece in pieces)
            if characters > MAX_EXTRACTED_CHARACTERS:
                raise DocumentTooLargeError("PDF contains too much extracted text.")
            for row in _rows(pieces):
                # Text that starts right of center after a gap begins a right-aligned column.
                split = next(
                    (i for i in range(1, len(row))
                     if row[i].x0 > width * 0.55 and row[i].x0 - row[i - 1].x1 > 12),
                    len(row),
                )
                main, side = row[:split], row[split:]
                chars = sum(len(p.text) for p in main) or 1
                lines.append(Line(
                    text=" ".join(p.text for p in main),
                    size=max(p.size for p in main),
                    bold=sum(p.bold_chars for p in main) / chars > 0.6,
                    italic=sum(p.italic_chars for p in main) / chars > 0.6,
                    x0=row[0].x0,
                    top=row[0].top,
                    page=page_number,
                    meta=" ".join(p.text for p in side),
                ))
    if not any(line.text.strip() for line in lines):
        raise NoTextFoundError("No extractable text found (scanned PDF?).")
    return lines, page_count


def lines_from_text(text: str) -> list[Line]:
    raw = [line.strip() for line in text.splitlines() if line.strip()]
    return [Line(text=line) for line in merge_bullets(raw)]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _heading_text(text: str) -> str:
    text = _SMALL_CAPS_GAP.sub(r"\1", _clean(text))
    return text.title() if text.isupper() else text


def _split_dates(text: str) -> tuple[str, str]:
    match = _TRAILING_DATES.search(text)
    if not match or match.start() == 0:
        return text, ""
    head = text[: match.start()].rstrip(" ,|–—-")
    if not head or _DATE_PHRASE.search(head):
        return text, ""
    return head, match.group(1)


def _chunks(text: str, limit: int) -> list[str]:
    """Split text that exceeds a block's limit at word boundaries."""
    chunks, current = [], ""
    for word in text.split(" "):
        if current and len(current) + 1 + len(word) > limit:
            chunks.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    return [*chunks, current[:limit]] if current else chunks


class _Builder:
    def __init__(self, has_fonts: bool, body_size: float):
        self.has_fonts = has_fonts
        self.body_size = body_size
        self.blocks: list[ResumeBlock] = []
        self.last_line: Line | None = None
        self.bullet_x0 = 0.0

    def add(self, kind: BlockKind, text: str, meta: str = "") -> None:
        text, meta = _clean(text), _clean(meta)
        # Only entry lines have a right-aligned column.
        if meta and (kind not in ("entry", "subentry") or len(meta) > MAX_META_TEXT):
            text, meta = f"{text} {meta}", ""
        for chunk in _chunks(text, MAX_BLOCK_TEXT):
            if len(self.blocks) >= MAX_BLOCKS:
                raise DocumentTooLargeError(
                    f"This resume has more than {MAX_BLOCKS} lines, which is more than the editor supports."
                )
            self.blocks.append(ResumeBlock(id=f"b{len(self.blocks) + 1}", kind=kind, text=chunk, meta=meta))
            meta = ""

    def extend_last(self, text: str) -> bool:
        last = self.blocks[-1]
        joined = f"{last.text} {_clean(text)}"
        if len(joined) > MAX_BLOCK_TEXT:
            return False
        self.blocks[-1] = last.model_copy(update={"text": joined})
        return True

    def looks_like_heading(self, line: Line, *, by_style: bool = True) -> bool:
        if match_heading(line.text):
            return True
        # Unrecognized headings: short, all caps, and set apart by weight or size,
        # but not as large as a name.
        letters = re.sub(r"[^A-Za-z]", "", line.text)
        return (
            by_style and self.has_fonts and not line.meta and 2 < len(letters)
            and len(line.text) <= 40 and line.text.isupper()
            and (line.bold or line.size > self.body_size + 0.5)
            and line.size < self.body_size * 1.5
        )

    def continues_previous(self, line: Line) -> bool:
        """Whether the line is the wrapped remainder of the previous block."""
        if not self.blocks or line.meta or self.last_line is None:
            return False
        previous = self.blocks[-1]
        if self.has_fonts:
            same_style = line.bold == self.last_line.bold and line.italic == self.last_line.italic
            gap = line.top - self.last_line.top if line.page == self.last_line.page else float("inf")
            size = max(line.size, self.last_line.size)
            if previous.kind == "bullet":
                # Wrapped bullet lines are indented past the bullet glyph.
                return same_style and gap < size * 2 and line.x0 > self.bullet_x0 + 1
            if previous.kind == "text":
                return same_style and gap < size * 1.6 and not LABEL_LINE.match(line.text)
            return False
        # Without layout, only merge lines that clearly continue a sentence.
        if " | " in line.text or _split_dates(line.text)[1]:
            return False
        if previous.kind == "bullet":
            return line.text[:1].islower() or not previous.text.endswith((".", "!", "?", ";"))
        if previous.kind == "text":
            return line.text[:1].islower() and not LABEL_LINE.match(line.text)
        return False

    def take(self, line: Line, in_header: bool) -> None:
        text = line.text.strip()
        bullet = _BULLET_START.match(text)
        previous = self.blocks[-1] if self.blocks else None

        if in_header:
            if not self.blocks:
                self.add("name", text, line.meta)
            else:
                self.add("contact", " ".join(filter(None, (text, line.meta))))
        elif bullet:
            self.add("bullet", text[bullet.end():], line.meta)
            self.bullet_x0 = line.x0
        elif self.continues_previous(line) and self.extend_last(text):
            pass
        elif line.bold or (self.has_fonts and line.meta and not line.italic) or (
            not self.has_fonts and (" | " in text or _split_dates(text)[1])
            and (previous is None or previous.kind != "entry")
        ):
            self.add("entry", *(_split_dates(text) if not line.meta else (text, line.meta)))
        elif previous is not None and previous.kind in ("entry", "subentry") and (
            line.italic or (self.has_fonts and line.meta) or (not self.has_fonts and len(text) <= 90)
        ):
            self.add("subentry", *(_split_dates(text) if not line.meta else (text, line.meta)))
        else:
            self.add("text", text, line.meta)
        self.last_line = line


def build_document(lines: list[Line], *, has_fonts: bool) -> ResumeDocument:
    lines = [line for line in lines if line.text.strip()]
    sizes = [line.size for line in lines for _ in line.text] if has_fonts else []
    body_size = statistics.median(sizes) if sizes else 0.0
    builder = _Builder(has_fonts, body_size)

    # The first line is never a heading by style alone: names are often bold caps.
    first_heading = next(
        (i for i, line in enumerate(lines) if builder.looks_like_heading(line, by_style=i > 0)),
        None,
    )
    # Without any heading, keep the header to the name and a contact line.
    header_end = first_heading if first_heading is not None else min(len(lines), 2)
    header = lines[:header_end]
    # With font data, the name is the largest line above the first heading.
    if has_fonts and header:
        name_index = max(range(len(header)), key=lambda i: header[i].size)
        header = [header[name_index]] + header[:name_index] + header[name_index + 1:]

    for line in header:
        builder.take(line, in_header=True)
    for line in lines[header_end:]:
        if builder.looks_like_heading(line):
            builder.add("section", _heading_text(line.text))
            builder.last_line = line
        else:
            builder.take(line, in_header=False)
    return ResumeDocument(blocks=builder.blocks)


def document_from_pdf(pdf_bytes: bytes) -> ResumeDocument:
    document, _ = document_with_page_count_from_pdf(pdf_bytes)
    return document


def document_with_page_count_from_pdf(pdf_bytes: bytes) -> tuple[ResumeDocument, int]:
    lines, page_count = _read_pdf(pdf_bytes)
    return build_document(lines, has_fonts=True), page_count


def document_from_text(text: str) -> ResumeDocument:
    return build_document(lines_from_text(text), has_fonts=False)
