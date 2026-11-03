"""Build a stable, readable input string from parsed resume content."""

import hashlib
import re

_EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
_US_PHONE = re.compile(
    r"(?<!\w)(?:\+?1[ .-]?)?(?:\(?\d{3}\)?[ .-]?)\d{3}[ .-]?\d{4}(?!\w)"
)
_URL = re.compile(r"\bhttps?://\S+", re.IGNORECASE)


def resume_text(sections: dict[str, list[str]]) -> str:
    """Return the resume text sent to the embedding model.

    The contact/header section is excluded to avoid sending names and contact
    details to the embedding provider. Email, phone, and URL strings in body
    sections are redacted as an additional safeguard.
    """
    blocks = [
        f"{name.replace('_', ' ').title()}:\n" + "\n".join(lines)
        for name, lines in sections.items()
        if lines and name != "header"
    ]
    text = "\n\n".join(blocks)
    text = _EMAIL.sub("[email]", text)
    text = _US_PHONE.sub("[phone]", text)
    text = _URL.sub("[link]", text)
    text = text.strip()
    if not text:
        raise ValueError("No non-header resume content is available to embed")
    return f"Resume\n{text}"


def content_hash(text: str, model: str) -> str:
    """Hash both the exact text and model so changed inputs are re-embedded."""
    payload = f"{model}\0query\0{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
