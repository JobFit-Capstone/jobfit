"""Thin adapter around Voyage's embeddings API.

This module is the only application module that imports ``voyageai``. The
client is created lazily so importing the API does not require an API key.
"""

from functools import lru_cache

import voyageai

from config.settings import settings


class VoyageNotConfiguredError(RuntimeError):
    """Raised when embedding is requested without a configured Voyage key."""


class VoyageEmbeddingError(RuntimeError):
    """Raised when Voyage rejects or cannot process an embedding request."""


@lru_cache(maxsize=1)
def _client() -> voyageai.Client:
    api_key = settings.voyage_api_key
    if api_key is None or not api_key.get_secret_value().strip():
        raise VoyageNotConfiguredError("VOYAGE_API_KEY is not configured")
    return voyageai.Client(api_key=api_key.get_secret_value())


def embed_resume(text: str) -> list[float]:
    """Embed a resume as a retrieval query using the configured Voyage model."""
    try:
        result = _client().embed(
            [text],
            model=settings.voyage_model,
            input_type="query",
            output_dimension=settings.embedding_dim,
        )
    except VoyageNotConfiguredError:
        raise
    except Exception as exc:
        raise VoyageEmbeddingError("Voyage could not embed the resume") from exc
    try:
        vector = result.embeddings[0]
        if len(vector) != settings.embedding_dim:
            raise ValueError(
                f"Expected {settings.embedding_dim} embedding dimensions, got {len(vector)}"
            )
    except (IndexError, ValueError) as exc:
        raise VoyageEmbeddingError("Voyage returned an invalid embedding vector") from exc
    return vector
