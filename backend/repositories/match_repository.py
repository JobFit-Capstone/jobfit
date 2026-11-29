"""Read candidate vectors and append scored results to the existing history table."""

from uuid import UUID

from sqlalchemy import Float, bindparam, func, literal_column, or_, select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session, joinedload, load_only

from dtos.match_dtos import JobMatch
from config.settings import settings
from models.embedding import Embedding
from models.job import Company, Job
from models.profiles import Profile
from models.resume import Resume
from libraries.request_timing import log, request_id, timed_stage


def candidate_statement(
    vector: Embedding, limit: int, job_id: UUID | None = None, *,
    full_payload: bool = False, approximate: bool = False,
):
    """Shared by the request path and the read-only query profiler."""
    distance = Embedding.embedding.op(
        "OPERATOR(extensions.<=>)", return_type=Float
    )(vector.embedding)
    # Adding zero deliberately prevents the exact branch from using an ANN
    # ordering index, even after HNSW is installed. Similarity stays unchanged.
    ordering = distance if approximate and job_id is None else distance + literal_column("0")
    filters = [
        Job.user_id.is_(None), Job.is_active.is_(True),
        or_(Job.expires_at.is_(None), Job.expires_at > func.now()),
        Embedding.model == vector.model,
        Embedding.job_id.is_not(None),
    ]
    if job_id is not None:
        filters.append(Job.id == job_id)
    eligible = (
        select(Embedding.job_id.label("job_id"), distance.label("distance"))
        .select_from(Job)
        .join(Embedding, Embedding.job_id == Job.id)
        .where(*filters)
    )
    if full_payload:
        # Original query retained only for before/after profiling.
        return (
            select(Job, Embedding, (1 - distance).label("similarity"))
            .join(Embedding, Embedding.job_id == Job.id)
            .options(joinedload(Job.company))
            .where(*filters)
            .order_by(ordering, Job.id).limit(limit)
        )
    nearest = eligible.order_by(ordering, Job.id).limit(limit).subquery()
    # Rank narrow rows first; load descriptions and company data for only the
    # selected jobs. Python scoring uses cosine similarity, not the job vector.
    return (
        select(Job, Embedding, (1 - nearest.c.distance).label("similarity"))
        .select_from(nearest)
        .join(Job, Job.id == nearest.c.job_id)
        .join(Embedding, Embedding.job_id == Job.id)
        .options(
            load_only(
                Job.id, Job.title, Job.description, Job.location, Job.is_remote,
                Job.department, Job.employment_type, Job.salary_text, Job.company_id,
                raiseload=True,
            ),
            joinedload(Job.company).load_only(Company.id, Company.name, raiseload=True),
            load_only(Embedding.id, Embedding.model, Embedding.content_hash, raiseload=True),
        )
        .order_by(nearest.c.distance, Job.id)
    )


class MatchRepository:
    def __init__(self, db: Session):
        self.db = db

    def owned_resume(self, resume_id: UUID, user_id: UUID) -> Resume | None:
        with timed_stage("resume_load"):
            return self.db.execute(select(Resume).where(
                Resume.id == resume_id, Resume.user_id == user_id
            ).options(joinedload(Resume.resume_sections))).unique().scalar_one_or_none()

    def resume_vector(self, resume_id: UUID) -> Embedding | None:
        with timed_stage("resume_embedding_load"):
            return self.db.scalar(select(Embedding).where(Embedding.resume_id == resume_id))

    def active_resume(self, user_id: UUID) -> Resume | None:
        # The resume chosen on the profile, else the newest one.
        chosen = select(Profile.active_resume_id).where(Profile.id == user_id).scalar_subquery()
        return self.db.scalar(
            select(Resume).where(Resume.user_id == user_id)
            .order_by((Resume.id == chosen).desc().nulls_last(), Resume.created_at.desc(), Resume.id)
            .limit(1)
        )

    def candidates(self, vector: Embedding, limit: int, job_id: UUID | None = None):
        # The migration installs pgvector in extensions. Qualify the operator so
        # matching works even when the connection search_path is only public.
        # psycopg normally buffers network results during execute. The second
        # timer captures remaining fetch/type conversion/ORM materialization.
        approximate = settings.recommendation_search_mode == "hnsw" and job_id is None
        with timed_stage("candidate_search_settings"):
            if approximate:
                self.db.execute(text("""
                    SELECT set_config('hnsw.ef_search', :ef_search, true),
                           set_config('hnsw.iterative_scan', 'strict_order', true)
                """), {"ef_search": str(settings.recommendation_hnsw_ef_search)})
        with timed_stage("candidate_execute"):
            result = self.db.execute(candidate_statement(vector, limit, job_id, approximate=approximate))
        with timed_stage("candidate_fetch_and_materialize"):
            rows = result.all()
        fallback = approximate and len(rows) < limit
        if fallback:
            # ANN filters or scan limits can underfill a shortlist. Exact search
            # preserves available results, including on small job inventories.
            with timed_stage("candidate_exact_fallback"):
                rows = self.db.execute(candidate_statement(vector, limit, job_id)).all()
        log.info(
            "recommendation_candidates request_id=%s mode=%s count=%d fallback=%s",
            request_id.get() or "-", "hnsw" if approximate else "exact", len(rows), fallback,
        )
        return rows

    def active_job(self, job_id: UUID) -> Job | None:
        return self.db.scalar(select(Job).where(
            Job.id == job_id, Job.user_id.is_(None), Job.is_active.is_(True),
            or_(Job.expires_at.is_(None), Job.expires_at > func.now()),
        ))

    def save(self, user_id: UUID, result: JobMatch) -> UUID:
        return self.save_scores(user_id, result.resume_id, result.job_id, result.model_dump(), result.model_dump(mode="json", include={
            "tfidf_score", "cosine_similarity", "embedding_model", "scoring_version",
        }))

    def add_job(self, job: Job) -> None:
        self.db.add(job)
        self.db.flush()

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
