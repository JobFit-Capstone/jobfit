"""Text and model-based similarity measures used by the scorer."""

from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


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
