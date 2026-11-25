import io
import json
from unittest.mock import MagicMock
from urllib.error import HTTPError
from uuid import uuid4

import jwt
import pytest

from libraries import resume_pdf_storage as storage


def error(status, headers=None):
    return HTTPError("https://example.test/storage", status, "Private body", headers or {}, None)


def test_storage_delete_uses_server_credentials_and_canonical_owned_path(monkeypatch):
    owner, resume = uuid4(), uuid4()
    sent = []
    def request(value, **kwargs):
        sent.append((value, kwargs))
        return io.BytesIO(b"[]")
    monkeypatch.setattr(storage, "urlopen", request)
    storage.ResumePdfStorage("https://example.test/", "sb_secret_test").delete_pdf(owner, resume)
    request, kwargs = sent[0]
    assert request.method == "DELETE"
    assert request.full_url == "https://example.test/storage/v1/object/resume-pdfs"
    assert json.loads(request.data) == {"prefixes": [f"{owner}/{resume}.pdf"]}
    assert request.get_header("Authorization") == "Bearer sb_secret_test"
    assert kwargs["timeout"] == storage.TIMEOUT_SECONDS


@pytest.mark.parametrize("status", [429, 503])
def test_storage_transient_failure_retries_and_recovers(monkeypatch, status):
    request = MagicMock(side_effect=[error(status, {"Retry-After": "2"}), io.BytesIO(b"[]")])
    monkeypatch.setattr(storage, "urlopen", request)
    sleep = MagicMock()
    monkeypatch.setattr(storage.time, "sleep", sleep)
    storage.ResumePdfStorage("https://example.test", "sb_secret_test").delete_pdf(uuid4(), uuid4())
    assert request.call_count == 2
    sleep.assert_called_once_with(2)


@pytest.mark.parametrize("status,attempts", [(403, 1), (404, 1), (503, 3)])
def test_storage_failure_is_bounded_and_does_not_expose_response_body(monkeypatch, status, attempts):
    request = MagicMock(side_effect=lambda *args, **kwargs: (_ for _ in ()).throw(error(status)))
    monkeypatch.setattr(storage, "urlopen", request)
    monkeypatch.setattr(storage.time, "sleep", lambda value: None)
    with pytest.raises(storage.StorageDeletionError) as caught:
        storage.ResumePdfStorage("https://example.test", "sb_secret_test").delete_pdf(uuid4(), uuid4())
    assert request.call_count == attempts
    assert caught.value.status_code == status
    assert "Private body" not in str(caught.value)


@pytest.mark.parametrize("key", ["", "sb_publishable_test", jwt.encode({"role": "anon"}, "x" * 32, algorithm="HS256")])
def test_storage_refuses_missing_or_public_credentials(monkeypatch, key):
    request = MagicMock()
    monkeypatch.setattr(storage, "urlopen", request)
    with pytest.raises(storage.StorageDeletionError):
        storage.ResumePdfStorage("https://example.test", key).delete_pdf(uuid4(), uuid4())
    request.assert_not_called()


def test_unexpected_success_body_is_not_treated_as_deletion(monkeypatch):
    monkeypatch.setattr(storage, "urlopen", lambda *args, **kwargs: io.BytesIO(b'{"error":"denied"}'))
    with pytest.raises(storage.StorageDeletionError):
        storage.ResumePdfStorage("https://example.test", "sb_secret_test").delete_pdf(uuid4(), uuid4())


def test_legacy_service_role_key_is_supported(monkeypatch):
    request = MagicMock(return_value=io.BytesIO(b"[]"))
    monkeypatch.setattr(storage, "urlopen", request)
    key = jwt.encode({"role": "service_role"}, "x" * 32, algorithm="HS256")
    storage.ResumePdfStorage("https://example.test", key).delete_pdf(uuid4(), uuid4())
    request.assert_called_once()


def test_server_upload_is_create_only_and_has_bounded_timeout(monkeypatch):
    send = MagicMock(return_value=io.BytesIO(b'{"Key":"resume-pdfs/test"}'))
    monkeypatch.setattr(storage, "urlopen", send)
    owner, resume = uuid4(), uuid4()
    storage.ResumePdfStorage("https://example.test", "sb_secret_test").upload_pdf(owner, resume, b"%PDF-synthetic")
    request = send.call_args.args[0]
    assert request.full_url.endswith(f"/resume-pdfs/{owner}/{resume}.pdf")
    assert request.method == "POST" and request.data == b"%PDF-synthetic"
    assert request.get_header("X-upsert") == "false"
    assert send.call_args.kwargs["timeout"] == storage.TIMEOUT_SECONDS


@pytest.mark.parametrize("status,body", [(409, b""), (400, b'{"statusCode":"409","error":"Duplicate"}')])
def test_server_upload_retry_is_idempotent_after_lost_response(monkeypatch, status, body):
    send = MagicMock(side_effect=HTTPError("https://example.test", status, "duplicate", {}, io.BytesIO(body)))
    monkeypatch.setattr(storage, "urlopen", send)
    storage.ResumePdfStorage("https://example.test", "sb_secret_test").upload_pdf(uuid4(), uuid4(), b"%PDF-test")
    assert send.call_count == 1


def test_server_upload_retries_transient_errors_without_logging_body(monkeypatch):
    send = MagicMock(side_effect=[error(503), io.BytesIO(b'{"Key":"ok"}')])
    monkeypatch.setattr(storage, "urlopen", send)
    monkeypatch.setattr(storage.time, "sleep", lambda value: None)
    storage.ResumePdfStorage("https://example.test", "sb_secret_test").upload_pdf(uuid4(), uuid4(), b"%PDF-test")
    assert send.call_count == 2
