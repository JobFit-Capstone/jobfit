"""Orchestrate pure scoring components for one resume/job text pair."""

from __future__ import annotations

from typing import Any

from libraries.scoring.skills import DEFAULT_SKILLS, keyword_score
from libraries.scoring.similarity import semantic_score, tfidf_score
from libraries.scoring.text import normalize_scoring_text
from libraries.scoring.types import MatchResult, ScoringWeights


class MatchScoringService:
    """Combine keyword, TF-IDF, and optional semantic scores."""

    def __init__(
        self,
        *,
        model: Any | None = None,
        weights: ScoringWeights | None = None,
        vocabulary: tuple[str, ...] = DEFAULT_SKILLS,
    ):
        self.model = model
        self.weights = weights
        self.vocabulary = vocabulary

    def score(self, resume_text: str, job_text: str) -> MatchResult:
        resume_text = normalize_scoring_text(resume_text, "resume_text")
        job_text = normalize_scoring_text(job_text, "job_text")
        if not resume_text or not job_text:
            raise ValueError("Resume and job description must both contain text")

        weights = self.weights
        if weights is None:
            weights = (
                ScoringWeights()
                if self.model is not None
                else ScoringWeights(keyword=0.6, tfidf=0.4, semantic=0.0)
            )
        weights.validate(semantic_enabled=self.model is not None)

        keywords, matching, missing = keyword_score(
            resume_text, job_text, self.vocabulary
        )
        tfidf = tfidf_score(resume_text, job_text)
        semantic = (
            semantic_score(resume_text, job_text, self.model)
            if self.model is not None
            else None
        )
        overall = weights.keyword * keywords + weights.tfidf * tfidf
        if semantic is not None:
            overall += weights.semantic * semantic

        return MatchResult(
            overall_score=round(overall, 2),
            keyword_score=keywords,
            tfidf_score=tfidf,
            semantic_score=semantic,
            matching_skills=matching,
            missing_skills=missing,
        )


def score_resume(
    resume_text: str,
    job_text: str,
    *,
    model: Any | None = None,
    weights: ScoringWeights | None = None,
    vocabulary: tuple[str, ...] = DEFAULT_SKILLS,
) -> MatchResult:
    """Functional entry point retained for callers that don't need DI."""
    return MatchScoringService(
        model=model, weights=weights, vocabulary=vocabulary
    ).score(resume_text, job_text)
