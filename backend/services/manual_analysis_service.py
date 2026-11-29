"""Pasted-job comparison with optional semantic scoring and a 60/40 fallback."""

from uuid import UUID, uuid4

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from config.settings import settings
from database.session import get_sync_db
from libraries.embeddings import voyage_client
from libraries.embeddings.text_builder import content_hash, job_text, resume_text
from libraries.embeddings.voyage_client import VoyageEmbeddingError, VoyageNotConfiguredError
from libraries.scoring.similarity import vector_cosine_similarity
from libraries.scoring.types import KEYWORD_ONLY_SCORING_VERSION, SCORING_VERSION
from models.job import Job
from models.resume import Resume
from repositories.match_repository import MatchRepository
from services.match_scoring_service import MatchScoringService


class ManualAnalysisService:
    def __init__(self, repository: MatchRepository):
        self.repository = repository
        self.scorer = MatchScoringService()

    def _cosine(self, resume: Resume, job: Job) -> tuple[float | None, str | None]:
        vector = self.repository.resume_vector(resume.id)
        if vector is None:
            return None, "resume_embedding_missing"
        if vector.model != settings.voyage_model:
            return None, "resume_model_mismatch"
        try:
            sections = {section.section_type: section.content.splitlines() for section in resume.resume_sections}
            expected = content_hash(resume_text(sections), vector.model)
            if vector.content_hash != expected:
                return None, "resume_embedding_stale"
            # Validate the stored vector before making any paid provider call.
            vector_cosine_similarity(vector.embedding, vector.embedding)
        except ValueError:
            return None, "resume_embedding_invalid"
        key = settings.voyage_api_key
        if key is None or not key.get_secret_value().strip():
            return None, "voyage_unconfigured"
        try:
            # Only the pasted posting goes to Voyage. The resume vector is reused.
            posting_vector = voyage_client.embed_job(job_text(job), model=vector.model)
        except (VoyageEmbeddingError, VoyageNotConfiguredError):
            return None, "voyage_unavailable"
        try:
            return vector_cosine_similarity(vector.embedding, posting_vector), None
        except ValueError:
            return None, "posting_embedding_invalid"

    def analyze_description(
        self, resume_id: UUID, user_id: UUID, title: str, description: str
    ) -> UUID:
        resume = self.repository.owned_resume(resume_id, user_id)
        if resume is None:
            raise HTTPException(404, "Resume not found")
        # Validate scoreable text before contacting Voyage or persisting anything.
        try:
            scores = self.scorer.score(resume.raw_text, description)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        job = Job(id=uuid4(), user_id=user_id, source_id=1, company=None,
                  title=title, description=description)
        cosine, reason = self._cosine(resume, job)
        if cosine is not None:
            scores = self.scorer.score(resume.raw_text, description, cosine_similarity=cosine)
        details = {
            "tfidf_score": scores.tfidf_score,
            "cosine_similarity": cosine,
            "embedding_model": settings.voyage_model if cosine is not None else None,
            "scoring_version": SCORING_VERSION if cosine is not None else KEYWORD_ONLY_SCORING_VERSION,
        }
        if reason is not None:
            details["semantic_fallback_reason"] = reason
        self.repository.add_job(job)
        return self.repository.save_scores(user_id, resume_id, job.id, scores.to_dict(), details)


def manual_analysis_service(db: Session = Depends(get_sync_db)) -> ManualAnalysisService:
    return ManualAnalysisService(MatchRepository(db))
