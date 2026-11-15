"""Read candidate vectors and append scored results to the existing history table."""

from uuid import UUID

from sqlalchemy import Float, bindparam, func, or_, select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session, joinedload, selectinload

from dtos.match_dtos import JobMatch
from models.embedding import Embedding
from models.job import Job
from models.resume import Resume


class MatchRepository:
    def __init__(self, db: Session):
        self.db = db

    def owned_resume(self, resume_id: UUID, user_id: UUID) -> Resume | None:
        return self.db.scalar(select(Resume).where(
            Resume.id == resume_id, Resume.user_id == user_id
        ).options(selectinload(Resume.resume_sections)))

    def resume_vector(self, resume_id: UUID) -> Embedding | None:
        return self.db.scalar(select(Embedding).where(Embedding.resume_id == resume_id))

    def latest_resume(self, user_id: UUID) -> Resume | None:
        return self.db.scalar(
            select(Resume).where(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc(), Resume.id).limit(1)
        )

    def candidates(self, vector: Embedding, limit: int, job_id: UUID | None = None):
        # The migration installs pgvector in extensions. Qualify the operator so
        # matching works even when the connection search_path is only public.
        distance = Embedding.embedding.op(
            "OPERATOR(extensions.<=>)", return_type=Float
        )(vector.embedding)
        statement = (
            select(Job, Embedding, (1 - distance).label("similarity"))
            .join(Embedding, Embedding.job_id == Job.id)
            .options(joinedload(Job.company))
            .where(
                Job.user_id.is_(None), Job.is_active.is_(True),
                or_(Job.expires_at.is_(None), Job.expires_at > func.now()),
                Embedding.model == vector.model,
            )
        )
        if job_id is not None:
            statement = statement.where(Job.id == job_id)
        return self.db.execute(
            statement.order_by(distance, Job.id).limit(limit)
        ).all()

    def active_job(self, job_id: UUID) -> Job | None:
        return self.db.scalar(select(Job).where(
            Job.id == job_id, Job.user_id.is_(None), Job.is_active.is_(True),
            or_(Job.expires_at.is_(None), Job.expires_at > func.now()),
        ))

    def save(self, user_id: UUID, result: JobMatch) -> UUID:
        return self.save_scores(user_id, result.resume_id, result.job_id, result.model_dump(), result.model_dump(mode="json", include={
            "tfidf_score", "cosine_similarity", "embedding_model", "scoring_version",
        }))

    def save_scores(self, user_id: UUID, resume_id: UUID, job_id: UUID, scores: dict, details: dict) -> UUID:
        # Extra score details fit in the existing JSONB column; no schema change
        # or destructive deduplication of earlier match history is needed.
        statement = text("""
            INSERT INTO match_results (
                user_id, resume_id, job_id, overall_score, keyword_score,
                semantic_score, matched_keywords, missing_keywords, recommendations
            ) VALUES (
                :user_id, :resume_id, :job_id, :overall_score, :keyword_score,
                :semantic_score, :matching_skills, :missing_skills, :details
            ) RETURNING id
        """).bindparams(bindparam("details", type_=JSONB))
        return self.db.scalar(statement, {
            "user_id": user_id,
            "resume_id": resume_id,
            "job_id": job_id,
            "overall_score": scores["overall_score"],
            "keyword_score": scores["keyword_score"],
            "semantic_score": scores["semantic_score"],
            "matching_skills": scores["matching_skills"],
            "missing_skills": scores["missing_skills"],
            "details": details,
        })
