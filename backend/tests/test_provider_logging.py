import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from config.settings import settings
from libraries.embeddings.voyage_client import VoyageEmbeddingError
from services.embedding_service import ResumeEmbeddingService


def test_resume_provider_error_does_not_log_body_or_traceback(monkeypatch, caplog):
    pii = "PRIVATE RESUME pii@example.test 555-123-4567"
    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("test"))
    repository = AsyncMock()
    repository.get_for_resume.return_value = None
    def fail(*args):
        try:
            raise ValueError(pii)
        except ValueError as exc:
            raise VoyageEmbeddingError(pii) from exc
    monkeypatch.setattr("services.embedding_service.voyage_client.embed_resume", fail)
    with pytest.raises(HTTPException) as caught:
        asyncio.run(ResumeEmbeddingService(repository).embed_resume(uuid4(), {"skills": ["Python"]}))
    assert caught.value.status_code == 503
    assert pii not in caplog.text
    assert "VoyageEmbeddingError" in caplog.text
    assert all(record.exc_info is None for record in caplog.records)
