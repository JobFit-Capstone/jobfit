from uuid import UUID
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import text, Text, Integer, ForeignKey, DateTime
from sqlalchemy.orm import mapped_column, relationship, Mapped
from sqlalchemy.dialects.postgresql import JSONB, UUID as pgUUID

from database.base import Base

if TYPE_CHECKING:
  from models.resume import Resume
  from models.skill import Skill

class ResumeSkill(Base):
  __tablename__ = "resume_skills"

  resume_id: Mapped[UUID] = mapped_column(
    pgUUID(as_uuid=True),
    ForeignKey("resumes.id"),
    primary_key=True
  )

  skill_id: Mapped[int] = mapped_column(
    Integer,
    ForeignKey("skills.id"),
    primary_key=True
  )

  resume: Mapped["Resume"] = relationship(
    "Resume",
    back_populates="resume_skills"
  )

  skill: Mapped["Skill"] = relationship(
    "Skill",
    back_populates="resume_skills"
  )