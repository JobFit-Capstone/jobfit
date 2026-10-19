"""Clean job description markup and preserve its section structure."""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser

from .schemas import DescriptionCategory, JobDescriptionSection

_BLOCK_TAGS = {
    "p", "div", "br", "li", "ul", "ol", "tr",
    "h1", "h2", "h3", "h4", "h5", "h6",
}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.parts.append("\n- ")
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in _BLOCK_TAGS and tag != "br":
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(raw: str | None) -> str:
    """Convert HTML or plain text into readable paragraphs and list items."""
    if not raw:
        return ""
    if "<" not in raw and "&lt;" in raw:
        raw = html.unescape(raw)
    parser = _TextExtractor()
    parser.feed(raw)
    parser.close()
    text = "".join(parser.parts).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


_ALIASES: dict[str, DescriptionCategory] = {
    "the opportunity": "overview",
    "overview": "overview",
    "job summary": "overview",
    "about the role": "overview",
    "what you'll do": "responsibilities",
    "responsibilities": "responsibilities",
    "key responsibilities": "responsibilities",
    "duties": "responsibilities",
    "what you need to succeed": "qualifications",
    "qualifications": "qualifications",
    "qualification": "qualifications",
    "requirements": "qualifications",
    "who you are": "qualifications",
    "what you'll bring": "qualifications",
    "candidate profile": "candidate_profile",
    "who we're looking for": "candidate_profile",
    "ideal candidate": "candidate_profile",
    "required": "required",
    "required qualifications": "required",
    "minimum qualifications": "required",
    "preferred": "preferred",
    "preferred qualifications": "preferred",
    "nice to have": "preferred",
    "bonus qualifications": "preferred",
    "benefits": "benefits",
    "perks": "benefits",
    "what we offer": "benefits",
    "additional information": "other",
    "h1b sponsorship": "sponsorship",
    "h-1b sponsorship": "sponsorship",
    "visa sponsorship": "sponsorship",
    "funding": "funding",
    "leadership team": "leadership",
    "leadership": "leadership",
    "recent news": "recent_news",
    "company news": "recent_news",
    "company details": "company_details",
}


def _classify_heading(heading: str) -> DescriptionCategory | None:
    value = heading.strip()
    if re.search(r"[.!?]$", value):
        return None
    key = value.rstrip(":").lower().replace("’", "'")
    if key in _ALIASES:
        return _ALIASES[key]
    if key.startswith("about ") and key not in {"about the role"}:
        return "about_company"
    if key.startswith(("funding", "investment")) and _looks_like_unknown_heading(value):
        return "funding"
    if key.startswith("leadership") and _looks_like_unknown_heading(value):
        return "leadership"
    if key.startswith(("recent news", "news")) and _looks_like_unknown_heading(value):
        return "recent_news"
    if key.startswith(("h1b", "h-1b", "visa sponsorship")) and _looks_like_unknown_heading(value):
        return "sponsorship"
    return None


def _looks_like_unknown_heading(block: str) -> bool:
    """Recognize standalone short headings while avoiding sentence fragments."""
    value = block.strip()
    if value.startswith("- "):
        return False
    if value.endswith(":"):
        return len(value) <= 100
    if len(value) > 65 or re.search(r"[.!?]$", value):
        return False
    words = value.split()
    return 2 <= len(words) <= 8 and all(
        word[:1].isupper() or word.lower() in {"and", "or", "of", "for", "to", "the", "a"}
        for word in words
    )


def parse_job_description(raw: str | None) -> tuple[str, list[JobDescriptionSection]]:
    """Return display-ready text and structured sections without dropping text."""
    cleaned = html_to_text(raw)
    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in cleaned.replace("\r\n", "\n").splitlines()
        if line.strip()
    ]
    if not lines:
        return "", []

    sections: list[JobDescriptionSection] = []
    current_heading: str | None = None
    current_category: DescriptionCategory = "overview"
    content: list[str] = []

    def finish() -> None:
        value = "\n".join(content).strip()
        if current_heading is not None or value:
            sections.append(
                JobDescriptionSection(
                    heading=current_heading, category=current_category, text=value
                )
            )

    for block in lines:
        category = _classify_heading(block)
        is_heading = category is not None or _looks_like_unknown_heading(block)
        if is_heading:
            finish()
            content = []
            if category is None:
                category = "other"
            current_heading = block.strip().rstrip(":")
            current_category = category
        else:
            content.append(block)

    finish()

    rendered = [
        f"{section.heading}\n{section.text}".rstrip()
        if section.heading
        else section.text
        for section in sections
    ]
    return "\n\n".join(part for part in rendered if part), sections
