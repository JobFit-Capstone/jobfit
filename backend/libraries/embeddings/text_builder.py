"""Build stable, readable inputs for resume and job embeddings."""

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


def job_text(job: object) -> str:
    """Build a job document from its searchable, candidate-relevant fields."""
    def value(name: str) -> str:
        raw = getattr(job, name, None)
        return str(raw).strip() if raw is not None and str(raw).strip() else ""

    fields = [
        ("Title", value("title")),
        ("Company", value("company_name")),
        ("Location", value("location")),
        (
            "Work arrangement",
            "Remote"
            if getattr(job, "is_remote", None) is True
            else "On-site or hybrid"
            if getattr(job, "is_remote", None) is False
            else "",
        ),
        ("Department", value("department")),
        ("Employment type", value("employment_type")),
        ("Compensation", value("salary_text")),
        ("Description", value("description")),
    ]
    text = "\n\n".join(f"{label}:\n{content}" for label, content in fields if content)
    if not text:
        raise ValueError("No job content is available to embed")
    return f"Job posting\n{text}"


def content_hash(text: str, model: str, input_type: str = "query") -> str:
    """Hash content, model, and Voyage input mode to detect stale vectors."""
    payload = f"{model}\0{input_type}\0{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
