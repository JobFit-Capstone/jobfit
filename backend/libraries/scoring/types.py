"""Scoring value objects, independent of persistence and HTTP DTOs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from app.analysis.nlp_analyzer import EXTRACTOR_VERSION

SCORING_VERSION = f"{EXTRACTOR_VERSION}-keyword40-tfidf30-semantic30-v2"
KEYWORD_ONLY_SCORING_VERSION = f"{EXTRACTOR_VERSION}-keyword60-tfidf40-v2"


@dataclass(frozen=True)
class ScoringWeights:
    keyword: float = 0.4
    tfidf: float = 0.3
    semantic: float = 0.3

    def validate(self, semantic_enabled: bool) -> None:
        values = (self.keyword, self.tfidf, self.semantic)
        if any(value < 0 for value in values) or abs(sum(values) - 1.0) > 1e-9:
            raise ValueError("Scoring weights must be nonnegative and sum to 1")
        if not semantic_enabled and self.semantic != 0:
            raise ValueError(
                "Set semantic=0 and provide weights summing to 1 when no model is used"
            )


@dataclass(frozen=True)
class MatchResult:
    overall_score: float
    keyword_score: float
    tfidf_score: float
    semantic_score: float | None
    matching_skills: list[str]
    missing_skills: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
