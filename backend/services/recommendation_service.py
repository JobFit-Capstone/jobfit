"""Score indexed jobs using stored vectors without new embedding requests."""

from math import isfinite
from uuid import UUID

from fastapi import HTTPException

from dtos.match_dtos import JobMatch, RecommendationsResponse
from libraries.embeddings.text_builder import content_hash, job_text, resume_text
from libraries.jobs.compensation import display_salary
from libraries.request_timing import timed_stage
from models.embedding import Embedding
from models.job import Job
from models.resume import Resume
from repositories.match_repository import MatchRepository
from services.match_scoring_service import MatchScoringService

CANDIDATE_LIMIT = 100


class RecommendationService:
    def __init__(self, repository: MatchRepository):
        self.repository = repository
        self.scorer = MatchScoringService()

    def _resume(self, resume_id: UUID, user_id: UUID) -> tuple[Resume, Embedding]:
        resume = self.repository.owned_resume(resume_id, user_id)
        if resume is None:
            raise HTTPException(404, "Resume not found")
        if not resume.raw_text.strip():
            raise HTTPException(409, "Resume has no text available for matching.")
        vector = self.repository.resume_vector(resume_id)
        if vector is None:
            raise HTTPException(
                409, "Resume embedding is unavailable. Enable embeddings and upload the resume again."
            )
        sections = {
            section.section_type: section.content.splitlines()
            for section in resume.resume_sections
        }
        try:
            expected = content_hash(resume_text(sections), vector.model)
        except ValueError:
            raise HTTPException(409, "Resume has no content available for matching.")
        if expected != vector.content_hash or not any(vector.embedding):
            raise HTTPException(
                409, "Resume embedding is stale or invalid. Upload the resume again."
            )
        return resume, vector

    def _score(
        self, resume: Resume, job: Job, vector: Embedding, similarity: float
    ) -> JobMatch | None:
        if not job.description.strip():
            return None
        expected = content_hash(job_text(job), vector.model, "document")
        if expected != vector.content_hash or not isfinite(similarity):
            return None
        # Floating point error can put otherwise valid cosine values just outside [-1, 1].
        similarity = max(-1.0, min(1.0, float(similarity)))
        try:
            scores = self.scorer.score(
                resume.raw_text, job.description, cosine_similarity=similarity
            )
        except ValueError:
            # spaCy rejects documents over its tokenizer limit. One oversized
            # provider record must not abort the other recommendation candidates.
            return None
        return JobMatch(
            resume_id=resume.id, job_id=job.id, title=job.title,
            company=job.company_name,
            salary_text=display_salary(job.salary_text, job.description),
            cosine_similarity=similarity,
            embedding_model=vector.model, **scores.to_dict(),
        )

    def recommend(
        self, resume_id: UUID, user_id: UUID, limit: int, *, save: bool = False
    ) -> RecommendationsResponse:
        with timed_stage("resume_validation"):
            resume, vector = self._resume(resume_id, user_id)
        with timed_stage("candidate_retrieval"):
            candidates = self.repository.candidates(vector, CANDIDATE_LIMIT)
        with timed_stage("scoring_and_sorting"):
            items = []
            for job, job_vector, similarity in candidates:
                result = self._score(resume, job, job_vector, similarity)
                if result is not None:
                    items.append(result)
            items.sort(key=lambda item: (-item.overall_score, str(item.job_id)))
            skipped = len(candidates) - len(items)
            items = items[:limit]
        if save:
            with timed_stage("save_results"):
                for result in items:
                    result.match_id = self.repository.save(user_id, result)
        return RecommendationsResponse(
            resume_id=resume_id, items=items,
            candidate_limit=CANDIDATE_LIMIT, skipped_candidates=skipped,
        )

    def match(self, resume_id: UUID, job_id: UUID, user_id: UUID) -> JobMatch:
        resume, vector = self._resume(resume_id, user_id)
        if self.repository.active_job(job_id) is None:
            raise HTTPException(404, "Job not found")
        candidates = self.repository.candidates(vector, 1, job_id)
        if not candidates:
            raise HTTPException(
                409, "A compatible job embedding is unavailable. Generate job embeddings and retry."
            )
        job, job_vector, similarity = candidates[0]
        result = self._score(resume, job, job_vector, similarity)
        if result is None:
            raise HTTPException(
                409, "Job embedding is stale or invalid. Refresh job embeddings and retry."
            )
        result.match_id = self.repository.save(user_id, result)
        return result
