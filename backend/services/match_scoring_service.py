"""Orchestrate pure scoring components for one resume/job text pair."""

from __future__ import annotations

from math import isfinite
from collections.abc import Callable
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
        keyword_scorer: Callable[[str, str], tuple[float, list[str], list[str]]] | None = None,
    ):
        self.model = model
        self.weights = weights
        self.vocabulary = vocabulary
        self.keyword_scorer = keyword_scorer

    def score(
        self, resume_text: str, job_text: str, *, cosine_similarity: float | None = None
    ) -> MatchResult:
        if cosine_similarity is not None and (
            not isfinite(cosine_similarity) or not -1 <= cosine_similarity <= 1
        ):
            raise ValueError("Cosine similarity must be a finite number between -1 and 1")
        semantic_enabled = cosine_similarity is not None or self.model is not None
        resume_text = normalize_scoring_text(resume_text, "resume_text")
        job_text = normalize_scoring_text(job_text, "job_text")
        if not resume_text or not job_text:
            raise ValueError("Resume and job description must both contain text")

        weights = self.weights
        if weights is None:
            weights = (
                ScoringWeights()
                if semantic_enabled
                else ScoringWeights(keyword=0.6, tfidf=0.4, semantic=0.0)
            )
        weights.validate(semantic_enabled=semantic_enabled)

        keywords, matching, missing = (
            self.keyword_scorer(resume_text, job_text) if self.keyword_scorer is not None
            else keyword_score(resume_text, job_text, self.vocabulary)
        )
        tfidf = tfidf_score(resume_text, job_text)
        if cosine_similarity is not None:
            semantic = round(100 * max(0.0, min(1.0, cosine_similarity)), 2)
        elif self.model is not None:
            semantic = semantic_score(resume_text, job_text, self.model)
        else:
            semantic = None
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
