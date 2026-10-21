from uuid import UUID
from typing import TYPE_CHECKING

from sqlalchemy import text, Text, ForeignKey, Integer
from sqlalchemy.orm import mapped_column, relationship, Mapped
from sqlalchemy.dialects.postgresql import JSONB, UUID as pgUUID

from database.base import Base

if TYPE_CHECKING:
    from models.resume import Resume

class ResumeSections(Base):
    __tablename__ = "resume_sections"

    id: Mapped[UUID] = mapped_column(
        pgUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    resume_id: Mapped[UUID] = mapped_column(
        pgUUID(as_uuid=True),
        ForeignKey("resumes.id"),
        nullable=False
    )

    # Section type should be its own table, this should be a foreign key
    section_type: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    resume: Mapped["Resume"] = relationship(
        "Resume",
        back_populates="resume_sections"
    )
