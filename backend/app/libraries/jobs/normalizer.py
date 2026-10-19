"""Raw provider payloads -> NormalizedJob.

Shared helpers on top, one normalize_<source>() per ATS below.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .description_parser import parse_job_description
from .schemas import NormalizedJob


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
        description_html=content or None,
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
    if raw.get("additional"):
        parts.append(f"<h3>Additional Information</h3>{raw['additional']}")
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
        description_text="",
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
        description_text=raw.get("descriptionPlain") or "",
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
    """Adapt an ATS payload, then apply the shared description parser."""
    job = NORMALIZERS[source](raw, token, company_name)
    raw_description = job.description_text or job.description_html
    description_text, description_sections = parse_job_description(raw_description)
    return job.model_copy(
        update={
            "description_text": description_text,
            "description_sections": description_sections,
        }
    )
