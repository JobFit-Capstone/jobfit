from uuid import UUID
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import text, Text, ForeignKey, Integer, DateTime, Table, Column
from sqlalchemy.orm import mapped_column, Mapped, relationship
from sqlalchemy.dialects.postgresql import UUID as pgUUID

from database.base import Base

if TYPE_CHECKING:
    from models.resume import Resume

# Supabase owns auth.users; declare just its key so the profiles.id foreign key resolves
auth_users = Table(
    "users",
    Base.metadata,
    Column("id", pgUUID(as_uuid=True), primary_key=True),
    schema="auth"
)

class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[UUID] = mapped_column(
        pgUUID(as_uuid=True),
        ForeignKey("auth.users.id"),
        primary_key=True
    )

    full_name: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    email: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )

    first_name: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    last_name: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    phone: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    location: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    linkedin_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    portfolio_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # The migration's composite foreign key to resumes(user_id, id) is left out
    # here: declaring it would make the profile/resumes relationship ambiguous.
    active_resume_id: Mapped[UUID | None] = mapped_column(
        pgUUID(as_uuid=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()")
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()")
    )

    resumes: Mapped[list["Resume"]] = relationship(
        "Resume",
        back_populates="profile"
    )
