"""
Scoring for JobFit.
Pure Python service: no API, database, or PDF dependency.
The caller provides text extracted by the resume-parsing component.
Skill extraction is handled by nlp_analyzer.py.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.analysis.nlp_analyzer import extract_skills


def _normalize(text: str) -> str:
    """Remove repeated whitespace and validate text input."""
    # Ensure both resume and job description inputs are strings.
    if not isinstance(text, str):
        raise TypeError("resume_text and job_text must be strings")

    # Replace repeated spaces and line breaks with single spaces.
    return re.sub(r"\s+", " ", text).strip()


def keyword_score(
    resume_text: str,
    job_text: str,
) -> tuple[float, list[str], list[str]]:
    """Return job skill coverage, matching skills, and missing skills.

    The NLP analyzer identifies skills in both documents. This function
    compares those results; it does not maintain its own skill vocabulary.
    """
    # Extract standardized skills using nlp_analyzer.py.
    resume_skills = set(extract_skills(resume_text))
    required_skills = set(extract_skills(job_text))

    # Find job skills present in the resume, and those still missing.
    matching = sorted(required_skills & resume_skills)
    missing = sorted(required_skills - resume_skills)

    # Avoid reporting a perfect match if no job skills were recognized.
    score = (
        100.0 * len(matching) / len(required_skills)
        if required_skills else 0.0
    )
    return round(score, 2), matching, missing


def tfidf_score(resume_text: str, job_text: str) -> float:
    """Calculate TF-IDF cosine similarity, scaled from 0 to 100."""
    # Empty documents cannot be meaningfully compared.
    if not resume_text.strip() or not job_text.strip():
        return 0.0

    try:
        # Compare individual terms and adjacent two-word phrases.
        vectors = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(
            [resume_text, job_text]
        )
    except ValueError:
        # Handle text that contains no usable terms (e.g., punctuation).
        return 0.0

    # Convert cosine similarity to a percentage-like score.
    similarity = float(cosine_similarity(vectors[0], vectors[1])[0, 0])
    return round(similarity * 100, 2)


def semantic_score(resume_text: str, job_text: str, model) -> float:
    """Calculate semantic similarity using a supplied embedding model.

    The caller loads the sentence-transformers-compatible model once
    and passes it to this function rather than loading it per request.
    """
    if not resume_text.strip() or not job_text.strip():
        return 0.0

    # Encode both documents as normalized semantic vectors.
    embeddings = model.encode(
        [resume_text, job_text], normalize_embeddings=True
    )

    # Compare meaning rather than only exact word overlap.
    similarity = float(
        cosine_similarity([embeddings[0]], [embeddings[1]])[0, 0]
    )

    # Restrict the final score to the 0-100 range.
    return round(100 * max(0.0, min(1.0, similarity)), 2)


@dataclass(frozen=True)
class ScoringWeights:
    """Control each scoring method's contribution to the overall score."""
    keyword: float = 0.4
    tfidf: float = 0.3
    semantic: float = 0.3

    def validate(self, semantic_enabled: bool) -> None:
        """Check that weights are valid for the available methods."""
        vals = (self.keyword, self.tfidf, self.semantic)

        # Weights must be nonnegative and total 100%.
        if any(v < 0 for v in vals) or abs(sum(vals) - 1.0) > 1e-9:
            raise ValueError("Scoring weights must be nonnegative and sum to 1")

        # Without an embedding model, semantic scoring cannot contribute.
        if not semantic_enabled and self.semantic != 0:
            raise ValueError(
                "Use semantic=0 and weights summing to 1 without a model"
            )


@dataclass(frozen=True)
class MatchResult:
    """Hold overall and individual scores plus identified skill gaps."""
    overall_score: float
    keyword_score: float
    tfidf_score: float
    semantic_score: Optional[float]
    matching_skills: list[str]
    missing_skills: list[str]

    def to_dict(self) -> dict:
        """Convert scoring results to a dictionary for other components."""
        return asdict(self)


def score_resume(
    resume_text: str,
    job_text: str,
    *,
    model=None,
    weights: Optional[ScoringWeights] = None,
) -> MatchResult:
    """Calculate a resume-to-job match score and skill comparison.

    Defaults without an embedding model: 60% keyword, 40% TF-IDF.
    Defaults with an embedding model: 40% keyword, 30% TF-IDF,
    and 30% semantic. Weights are provisional and should be evaluated.
    """
    # Normalize inputs and reject empty documents.
    resume_text = _normalize(resume_text)
    job_text = _normalize(job_text)
    if not resume_text or not job_text:
        raise ValueError("Resume and job description must both contain text")

    # Select defaults based on whether semantic analysis is available.
    if weights is None:
        weights = (
            ScoringWeights()
            if model is not None
            else ScoringWeights(0.6, 0.4, 0.0)
        )
    weights.validate(semantic_enabled=model is not None)

    # NLP skill extraction happens inside keyword_score().
    keywords, matching, missing = keyword_score(resume_text, job_text)

    # Calculate document-level textual similarity.
    tfidf = tfidf_score(resume_text, job_text)

    # Optionally calculate embedding-based semantic similarity.
    semantic = (
        semantic_score(resume_text, job_text, model)
        if model is not None else None
    )

    # Combine available scores using the configured weights.
    overall = weights.keyword * keywords + weights.tfidf * tfidf
    if semantic is not None:
        overall += weights.semantic * semantic

    # Return a structured result for the backend or feedback service.
    return MatchResult(
        overall_score=round(overall, 2),
        keyword_score=keywords,
        tfidf_score=tfidf,
        semantic_score=semantic,
        matching_skills=matching,
        missing_skills=missing,
    )
