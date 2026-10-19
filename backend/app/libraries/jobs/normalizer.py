"""Raw provider payloads -> NormalizedJob.

Shared helpers on top, one normalize_<source>() per ATS below.
"""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from html.parser import HTMLParser

from .schemas import NormalizedJob

# ---------------------------------------------------------------- helpers

_BLOCK_TAGS = {
    "p",
    "div",
    "br",
    "li",
    "ul",
    "ol",
    "tr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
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
    """HTML -> clean plain text. Greenhouse sends entity-escaped HTML, so
    unescape first when there are no real tags."""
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


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def from_epoch_ms(value: int | float | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromtimestamp(value / 1000, tz=timezone.utc)


def infer_remote(*texts: str | None) -> bool | None:
    """True if any text mentions remote; None (unknown) otherwise."""
    joined = " ".join(t for t in texts if t).lower()
    return True if "remote" in joined else None


# ---------------------------------------------------------------- per source


def normalize_greenhouse(
    raw: dict, token: str, company_name: str | None
) -> NormalizedJob:
    content = raw.get("content") or ""
    location = (raw.get("location") or {}).get("name")
    departments = [d["name"] for d in raw.get("departments") or [] if d.get("name")]
    url = raw["absolute_url"]
    return NormalizedJob(
        source="greenhouse",
        source_job_id=str(raw["id"]),
        company_slug=token,
        company_name=company_name or raw.get("company_name") or token,
        title=raw["title"].strip(),
        location=location,
        is_remote=infer_remote(location, raw["title"]),
        department=", ".join(departments) or None,
        description_html=html.unescape(content) if content else None,
        description_text=html_to_text(content),
        apply_url=url,
        posting_url=url,
        posted_at=parse_iso(raw.get("first_published")),
        updated_at=parse_iso(raw.get("updated_at")),
    )


def normalize_lever(raw: dict, token: str, company_name: str | None) -> NormalizedJob:
    cats = raw.get("categories") or {}
    location = cats.get("location") or ", ".join(cats.get("allLocations") or []) or None

    # Lever splits the description across several fields; stitch them together.
    parts = [raw.get("description") or ""]
    for section in raw.get("lists") or []:
        parts.append(
            f"<h3>{section.get('text', '')}</h3><ul>{section.get('content', '')}</ul>"
        )
    parts.append(raw.get("additional") or "")
    full_html = "".join(parts)

    workplace = (raw.get("workplaceType") or "").lower()
    if workplace == "remote":
        is_remote: bool | None = True
    elif workplace in {"on-site", "hybrid"}:
        is_remote = False
    else:
        is_remote = infer_remote(location)

    return NormalizedJob(
        source="lever",
        source_job_id=raw["id"],
        company_slug=token,
        company_name=company_name or token,
        title=raw["text"].strip(),
        location=location,
        is_remote=is_remote,
        department=cats.get("department") or cats.get("team"),
        employment_type=cats.get("commitment"),
        description_html=full_html or None,
        description_text=html_to_text(full_html),
        apply_url=raw.get("applyUrl") or raw["hostedUrl"],
        posting_url=raw["hostedUrl"],
        posted_at=from_epoch_ms(raw.get("createdAt")),
    )


def normalize_ashby(raw: dict, token: str, company_name: str | None) -> NormalizedJob:
    location = raw.get("location")

    # Ashby sets isRemote=True on many Hybrid roles, so workplaceType wins when present.
    workplace = (raw.get("workplaceType") or "").lower()
    if workplace == "remote":
        is_remote: bool | None = True
    elif workplace in {"hybrid", "onsite", "on-site"}:
        is_remote = False
    else:
        is_remote = raw.get("isRemote")
        if is_remote is None:
            is_remote = infer_remote(location)

    desc_html = raw.get("descriptionHtml")
    comp = raw.get("compensation") or {}
    return NormalizedJob(
        source="ashby",
        source_job_id=str(raw["id"]),
        company_slug=token,
        company_name=company_name or token,  # Ashby doesn't return the org name
        title=raw["title"].strip(),
        location=location,
        is_remote=is_remote,
        department=raw.get("department") or raw.get("team"),
        employment_type=raw.get("employmentType"),
        salary_text=comp.get("compensationTierSummary"),
        description_html=desc_html,
        description_text=raw.get("descriptionPlain") or html_to_text(desc_html),
        apply_url=raw.get("applyUrl") or raw["jobUrl"],
        posting_url=raw.get("jobUrl"),
        posted_at=parse_iso(raw.get("publishedAt")),
    )


NORMALIZERS = {
    "greenhouse": normalize_greenhouse,
    "lever": normalize_lever,
    "ashby": normalize_ashby,
}


def normalize(
    source: str, raw: dict, token: str, company_name: str | None
) -> NormalizedJob:
    return NORMALIZERS[source](raw, token, company_name)
