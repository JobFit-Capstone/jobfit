"""Thin adapter around Voyage's embeddings API.

This module is the only application module that imports ``voyageai``. The
client is created lazily so importing the API does not require an API key.
"""

from functools import lru_cache
from math import isfinite
import time

from voyageai.error import APIConnectionError, RateLimitError, ServiceUnavailableError, Timeout

import voyageai

from config.settings import settings


class VoyageNotConfiguredError(RuntimeError):
    """Raised when embedding is requested without a configured Voyage key."""


class VoyageEmbeddingError(RuntimeError):
    """Safe metadata only; provider bodies must not propagate to server logs."""

    def __init__(self, message, *, status_code=None, retryable=False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


REQUEST_TIMEOUT_SECONDS = 10
MAX_ATTEMPTS = 3
MAX_RETRY_DELAY_SECONDS = 8


def _request(texts, input_type, model):
    for attempt in range(MAX_ATTEMPTS):
        try:
            return _client().embed(texts, model=model, input_type=input_type,
                                   output_dimension=settings.embedding_dim)
        except VoyageNotConfiguredError:
            raise
        except Exception as exc:
            status = getattr(exc, "http_status", None)
            status = status if isinstance(status, int) else None
            retryable = status == 429 or (status is not None and 500 <= status < 600) or isinstance(
                exc, (APIConnectionError, RateLimitError, ServiceUnavailableError, Timeout)
            )
            wait = float(2 ** attempt)
            retry_after = (getattr(exc, "headers", None) or {}).get("Retry-After")
            if retry_after is not None:
                try:
                    wait = max(wait, float(retry_after))
                except (TypeError, ValueError):
                    # An unrecognized provider cooldown is not permission to retry early.
                    wait = MAX_RETRY_DELAY_SECONDS + 1
            if (retryable and attempt + 1 < MAX_ATTEMPTS
                    and isfinite(wait) and wait <= MAX_RETRY_DELAY_SECONDS):
                time.sleep(wait)
                continue
            raise VoyageEmbeddingError("Voyage embedding request failed",
                                       status_code=status, retryable=retryable) from None


@lru_cache(maxsize=1)
def _client() -> voyageai.Client:
    api_key = settings.voyage_api_key
    if api_key is None or not api_key.get_secret_value().strip():
        raise VoyageNotConfiguredError("VOYAGE_API_KEY is not configured")
    return voyageai.Client(api_key=api_key.get_secret_value(),
                           timeout=REQUEST_TIMEOUT_SECONDS, max_retries=0)


def embed_texts(texts: list[str], *, input_type: str, model: str | None = None) -> list[list[float]]:
    """Embed a batch of texts with the requested retrieval input type."""
    if not texts:
        return []
    result = _request(texts, input_type, model or settings.voyage_model)
    try:
        vectors = [[float(value) for value in vector] for vector in result.embeddings]
        if len(vectors) != len(texts) or any(
            len(vector) != settings.embedding_dim
            or not all(isfinite(value) for value in vector) or not any(vector)
            for vector in vectors
        ):
            raise ValueError("Voyage returned an invalid number or size of vectors")
    except (AttributeError, IndexError, TypeError, ValueError):
        raise VoyageEmbeddingError("Voyage returned invalid embedding vectors") from None
    return vectors


def embed_resume(text: str) -> list[float]:
    """Embed a resume as a retrieval query using the configured Voyage model."""
    return embed_texts([text], input_type="query")[0]


def embed_job(text: str, *, model: str | None = None) -> list[float]:
    """Embed a job posting as a retrieval document."""
    return embed_texts([text], input_type="document", model=model)[0]
