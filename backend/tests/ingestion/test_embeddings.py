from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from pydantic import SecretStr
from voyageai.error import RateLimitError, ServiceUnavailableError

from config.settings import settings
from libraries.embeddings import voyage_client
from libraries.embeddings.voyage_client import VoyageEmbeddingError
from services.job_embedding_service import JobEmbeddingService


@pytest.mark.parametrize("error", [RateLimitError(http_status=429, headers={"Retry-After": "2"}),
                                   ServiceUnavailableError(http_status=503)])
def test_transient_failure_recovers_with_bounded_backoff(monkeypatch, error):
    client = MagicMock()
    client.embed.side_effect = [error, SimpleNamespace(embeddings=[[0.1] * 1024])]
    monkeypatch.setattr(voyage_client, "_client", lambda: client)
    sleep = MagicMock()
    monkeypatch.setattr(voyage_client.time, "sleep", sleep)
    assert len(voyage_client.embed_texts(["Python"], input_type="document")) == 1
    assert client.embed.call_count == 2
    sleep.assert_called_once_with(2.0 if error.http_status == 429 else 1.0)


def test_retries_stop_and_never_expose_provider_body(monkeypatch):
    client = MagicMock()
    client.embed.side_effect = ServiceUnavailableError("Private Resume pii@example.test", http_status=503)
    monkeypatch.setattr(voyage_client, "_client", lambda: client)
    sleep = MagicMock()
    monkeypatch.setattr(voyage_client.time, "sleep", sleep)
    with pytest.raises(VoyageEmbeddingError) as caught:
        voyage_client.embed_texts(["resume"], input_type="query")
    assert client.embed.call_count == voyage_client.MAX_ATTEMPTS
    assert sleep.call_count == voyage_client.MAX_ATTEMPTS - 1
    assert caught.value.retryable and caught.value.status_code == 503
    assert "Private Resume" not in str(caught.value)
    assert caught.value.__suppress_context__


def test_long_provider_cooldown_defers_instead_of_retrying_early(monkeypatch):
    client = MagicMock()
    client.embed.side_effect = RateLimitError(http_status=429, headers={"Retry-After": "120"})
    monkeypatch.setattr(voyage_client, "_client", lambda: client)
    sleep = MagicMock()
    monkeypatch.setattr(voyage_client.time, "sleep", sleep)
    with pytest.raises(VoyageEmbeddingError):
        voyage_client.embed_texts(["resume"], input_type="query")
    assert client.embed.call_count == 1
    sleep.assert_not_called()


def test_client_has_explicit_deadline_and_no_nested_retries(monkeypatch):
    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("test"))
    constructor = MagicMock()
    monkeypatch.setattr(voyage_client.voyageai, "Client", constructor)
    voyage_client._client.__wrapped__()
    assert constructor.call_args.kwargs == {"api_key": "test", "timeout": 10, "max_retries": 0}


def repository_with_jobs(count):
    repository = MagicMock()
    jobs = [SimpleNamespace(id=uuid4(), title="bad" if i == 2 else f"good {i}", description="Python")
            for i in range(count)]
    repository.db.scalars.return_value.all.return_value = jobs
    repository.get_for_jobs.return_value = {}
    return repository, jobs


def test_bad_job_is_quarantined_and_following_batches_continue(monkeypatch):
    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("test"))
    repository, jobs = repository_with_jobs(35)
    def embed(texts, **kwargs):
        if any("Title:\nbad\n" in text for text in texts):
            raise VoyageEmbeddingError("Invalid input", status_code=400)
        return [[0.1] * 1024 for text in texts]
    monkeypatch.setattr(voyage_client, "embed_texts", embed)
    assert JobEmbeddingService(repository).embed_jobs([job.id for job in jobs]) == 34
    stored = {call.kwargs["job_id"] for call in repository.upsert_job.call_args_list}
    assert stored == {job.id for i, job in enumerate(jobs) if i != 2}


def test_provider_outage_does_not_trigger_bisection_and_keeps_stale_hash_invalid(monkeypatch):
    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("test"))
    repository, jobs = repository_with_jobs(35)
    stale = SimpleNamespace(model=settings.voyage_model, content_hash="old")
    repository.get_for_jobs.return_value = {jobs[0].id: stale}
    embed = MagicMock(side_effect=VoyageEmbeddingError("Unavailable", status_code=503, retryable=True))
    monkeypatch.setattr(voyage_client, "embed_texts", embed)
    assert JobEmbeddingService(repository).embed_jobs([job.id for job in jobs]) == 0
    assert embed.call_count == 2
    assert stale.content_hash is None
    repository.upsert_job.assert_not_called()


@pytest.mark.parametrize("vector", [[float("nan")] * 1024, [0.0] * 1024, ["bad"] * 1024])
def test_invalid_provider_vectors_are_rejected_before_persistence(monkeypatch, vector):
    client = MagicMock()
    client.embed.return_value = SimpleNamespace(embeddings=[vector])
    monkeypatch.setattr(voyage_client, "_client", lambda: client)
    with pytest.raises(VoyageEmbeddingError, match="invalid embedding"):
        voyage_client.embed_texts(["Python"], input_type="document")
