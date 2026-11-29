"""Scores describe text similarity, not a probability of being hired."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from dtos.feedback_dtos import RequirementFinding, ResumeFeedback
from dtos.job_dtos import JobOut
from libraries.scoring.types import SCORING_VERSION


class JobMatch(BaseModel):
    match_id: UUID | None = None
    resume_id: UUID
    job_id: UUID
    title: str
    company: str | None
    salary_text: str | None = None
    overall_score: float = Field(ge=0, le=100)
    keyword_score: float = Field(ge=0, le=100)
    tfidf_score: float = Field(ge=0, le=100)
    semantic_score: float = Field(ge=0, le=100)
    cosine_similarity: float = Field(ge=-1, le=1)
    matching_skills: list[str]
    missing_skills: list[str]
    embedding_model: str
    scoring_version: str = SCORING_VERSION


class RecommendationsResponse(BaseModel):
    resume_id: UUID
    items: list[JobMatch]
    candidate_limit: int
    skipped_candidates: int


class JobSkillOverlap(BaseModel):
    resume_id: UUID
    resume_filename: str | None
    matching_skills: list[str]
    missing_skills: list[str]


class ManualAnalysisInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=100, max_length=20_000)

    model_config = {"str_strip_whitespace": True}


class AnalysisHistoryItem(BaseModel):
    id: UUID
    title: str
    filename: str | None
    overall_score: float
    keyword_score: float | None
    semantic_score: float | None
    matched_keywords: list[str] | None
    missing_keywords: list[str] | None
    created_at: datetime


class KeywordEvidence(BaseModel):
    keyword: str
    posting_excerpt: str | None
    resume_excerpt: str | None


class PostingTermEvidence(BaseModel):
    term: str
    posting_excerpt: str


class AnalysisDetail(AnalysisHistoryItem):
    resume_id: UUID
    keyword_evidence: list[KeywordEvidence]
    resume_feedback: ResumeFeedback
    requirements: list[RequirementFinding]
    tfidf_score: float | None = None
    scoring_version: str | None = None
    semantic_fallback_reason: str | None = None
    posting_terms: list[PostingTermEvidence] = Field(default_factory=list)
    target_job: JobOut | None = None
