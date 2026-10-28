from uuid import UUID
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import text, Text, ForeignKey, DateTime
from sqlalchemy.orm import mapped_column, relationship, Mapped
from sqlalchemy.dialects.postgresql import JSONB, UUID as pgUUID

from database.base import Base

if TYPE_CHECKING:
    from models.profiles import Profile
    from models.resume_sections import ResumeSections
    from models.resume_skill import ResumeSkill

class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[UUID] = mapped_column(
        pgUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    user_id: Mapped[UUID] = mapped_column(
        pgUUID(as_uuid=True),
        ForeignKey("profiles.id"),
        nullable=False
    )

    file_name: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()")
    )

    profile: Mapped["Profile"] = relationship(
        "Profile",
        back_populates="resumes"
    )

    resume_sections: Mapped[list["ResumeSections"]] = relationship(
        "ResumeSections",
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ResumeSections.sort_order"
    )

    resume_skills: Mapped[list["ResumeSkill"]] = relationship(
        "ResumeSkill",
        back_populates="resume",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
