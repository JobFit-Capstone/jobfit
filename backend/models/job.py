"""SQLAlchemy mirrors of the tables in supabase/migrations/.

The SQL migrations own the schema; keep these in sync with them.
`user_id` deliberately has no ForeignKey here (profiles is managed by Supabase auth).
"""

import uuid
from datetime import datetime

from database.base import Base
from libraries.jobs.compensation import display_salary
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB


class JobSource(Base):
    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)


class Company(Base):
    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint("ats", "board_token", name="companies_ats_board_token_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text)
    ats: Mapped[str] = mapped_column(Text)
    board_token: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    jobs: Mapped[list["Job"]] = relationship(back_populates="company")


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_id", "source_job_id", name="jobs_source_posting_key"),
        Index("ix_jobs_active_posted", "is_active", "posted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # NULL = shared (ingested) job; set = a user's own pasted job
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    source_id: Mapped[int] = mapped_column(ForeignKey("job_sources.id"))
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("companies.id"), index=True
    )
    source_job_id: Mapped[str | None] = mapped_column(Text)

    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)  # plain text
    description_html: Mapped[str | None] = mapped_column(Text)
    description_sections: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    location: Mapped[str | None] = mapped_column(Text)
    is_remote: Mapped[bool | None] = mapped_column(Boolean)
    department: Mapped[str | None] = mapped_column(Text)
    employment_type: Mapped[str | None] = mapped_column(Text)
    salary_text: Mapped[str | None] = mapped_column(Text)
    apply_url: Mapped[str | None] = mapped_column(Text)
    posting_url: Mapped[str | None] = mapped_column(Text)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    content_hash: Mapped[str | None] = mapped_column(String(64))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    company: Mapped[Company | None] = relationship(back_populates="jobs")
    job_source: Mapped[JobSource] = relationship()

    @property
    def display_salary(self) -> str | None:
        return display_salary(self.salary_text, self.description)

    @property
    def company_name(self) -> str | None:
        return self.company.name if self.company else None
