from typing import TYPE_CHECKING

from sqlalchemy import Text, Integer
from sqlalchemy.orm import mapped_column, relationship, Mapped

from database.base import Base

if TYPE_CHECKING:
    from models.resume_skill import ResumeSkill

class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        unique=True
    )

    resume_skills: Mapped[list["ResumeSkill"]] = relationship(
        "ResumeSkill",
        back_populates="skill",
        cascade="all, delete-orphan",
        passive_deletes=True
    )