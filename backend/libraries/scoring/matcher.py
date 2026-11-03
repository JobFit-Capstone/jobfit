"""Compatibility exports for the modular scoring implementation.

New application code should call ``MatchScoringService`` from
``services.match_scoring_service``. These imports preserve the standalone
functions from the original matcher module for existing callers.
"""

from libraries.scoring.types import MatchResult, ScoringWeights
from libraries.scoring.skills import DEFAULT_SKILLS, extract_skills, keyword_score
from libraries.scoring.similarity import semantic_score, tfidf_score
from services.match_scoring_service import score_resume

__all__ = [
    "DEFAULT_SKILLS",
    "MatchResult",
    "ScoringWeights",
    "extract_skills",
    "keyword_score",
    "score_resume",
    "semantic_score",
    "tfidf_score",
]
