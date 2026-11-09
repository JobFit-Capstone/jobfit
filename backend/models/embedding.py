"""SQLAlchemy mapping for the existing pgvector embeddings table."""

from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Index, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Embedding(Base):
    __tablename__ = "embeddings"
    __table_args__ = (
        Index(
            "uq_embeddings_resume_id",
            "resume_id",
            unique=True,
            postgresql_where=text("resume_id IS NOT NULL"),
        ),
        Index(
            "uq_embeddings_job_id",
            "job_id",
            unique=True,
            postgresql_where=text("job_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    # Each row belongs to either a resume or a job, enforced by the database.
    resume_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("resumes.id", ondelete="CASCADE")
    )
    job_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("jobs.id", ondelete="CASCADE")
    )
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    embedding: Mapped[list[float]] = mapped_column(Vector(1024), nullable=False)
