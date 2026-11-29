"""Text and model-based similarity measures used by the scorer."""

from __future__ import annotations

from typing import Any
from math import fsum, isfinite, sqrt

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def vector_cosine_similarity(left, right) -> float:
    """Compare stored/query vectors without a new resume embedding request."""
    if not len(left) or len(left) != len(right):
        raise ValueError("Embedding dimensions must match")
    if not all(isfinite(float(value)) for value in (*left, *right)):
        raise ValueError("Embedding values must be finite")
    left_norm = sqrt(fsum(float(value) ** 2 for value in left))
    right_norm = sqrt(fsum(float(value) ** 2 for value in right))
    if not left_norm or not right_norm:
        raise ValueError("Embeddings must be nonzero")
    similarity = fsum(float(a) * float(b) for a, b in zip(left, right)) / left_norm / right_norm
    return max(-1.0, min(1.0, similarity))


def tfidf_score(resume_text: str, job_text: str) -> float:
    """Return word/phrase overlap as cosine similarity, scaled to 0–100."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    try:
        vectors = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(
            [resume_text, job_text]
        )
    except ValueError:  # Empty vocabulary, for example punctuation-only inputs.
        return 0.0
    return round(float(cosine_similarity(vectors[0], vectors[1])[0, 0]) * 100, 2)


def semantic_score(resume_text: str, job_text: str, model: Any) -> float:
    """Compare text with an injected sentence-transformers-compatible model."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    vectors = model.encode([resume_text, job_text], normalize_embeddings=True)
    similarity = float(cosine_similarity([vectors[0]], [vectors[1]])[0, 0])
    return round(100 * max(0.0, min(1.0, similarity)), 2)
