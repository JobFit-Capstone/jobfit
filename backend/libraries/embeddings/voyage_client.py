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


def embed_texts(texts: list[str], *, input_type: str, model: str | None = None) -> list[list[float]]:
    """Embed a batch of texts with the requested retrieval input type."""
    if not texts:
        return []
    try:
        result = _client().embed(
            texts,
            model=model or settings.voyage_model,
            input_type=input_type,
            output_dimension=settings.embedding_dim,
        )
    except VoyageNotConfiguredError:
        raise
    except Exception as exc:
        raise VoyageEmbeddingError("Voyage could not embed the supplied text") from exc
    try:
        vectors = [list(vector) for vector in result.embeddings]
        if len(vectors) != len(texts) or any(
            len(vector) != settings.embedding_dim for vector in vectors
        ):
            raise ValueError("Voyage returned an invalid number or size of vectors")
    except (IndexError, ValueError) as exc:
        raise VoyageEmbeddingError("Voyage returned invalid embedding vectors") from exc
    return vectors


def embed_resume(text: str) -> list[float]:
    """Embed a resume as a retrieval query using the configured Voyage model."""
    return embed_texts([text], input_type="query")[0]


def embed_job(text: str, *, model: str | None = None) -> list[float]:
    """Embed a job posting as a retrieval document."""
    return embed_texts([text], input_type="document", model=model)[0]
