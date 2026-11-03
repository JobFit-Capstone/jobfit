"""The contract between ingestion and the rest of the app."""

import hashlib
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, computed_field

SourceName = Literal["greenhouse", "lever", "ashby", "jsearch"]
DescriptionCategory = Literal[
    "overview",
    "responsibilities",
    "qualifications",
    "candidate_profile",
    "required",
    "preferred",
    "benefits",
    "about_company",
    "sponsorship",
    "funding",
    "leadership",
    "recent_news",
    "company_details",
    "other",
]


class JobDescriptionSection(BaseModel):
    """A source heading, its broad category, and the text under it."""

    heading: str | None = None
    category: DescriptionCategory
    text: str = ""


class NormalizedJob(BaseModel):
    """One posting in a source-independent shape.

    Natural key for upserts: (source, source_job_id).
    """

    source: SourceName
    source_job_id: str
    company_slug: str
    company_name: str
    title: str
    location: str | None = None
    is_remote: bool | None = None  # None = unknown
    department: str | None = None
    employment_type: str | None = None
    salary_text: str | None = None
    description_html: str | None = None
    description_text: str = ""
    description_sections: list[JobDescriptionSection] = Field(default_factory=list)
    apply_url: str
    posting_url: str | None = None
    posted_at: datetime | None = None
    updated_at: datetime | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def content_hash(self) -> str:
        """Changes when any candidate-relevant embedded field changes."""
        raw = "\n".join(
            (
                self.title,
                self.company_name,
                self.location or "",
                str(self.is_remote),
                self.department or "",
                self.employment_type or "",
                self.salary_text or "",
                self.description_text,
            )
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
