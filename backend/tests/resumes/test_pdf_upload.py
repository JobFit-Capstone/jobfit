import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from libraries.resume_pdf_storage import StorageUploadError, resume_pdf_storage
from libraries.uploads import UploadBoundaryMiddleware
from repositories.resume_repository import function_scoped_resume_repository
from routers.resume_router import router
from services.resume_pdf_service import ResumePdfService


@pytest.fixture
def setup(sample_text, monkeypatch):
    user_id, resume_id = uuid4(), uuid4()
    repository = AsyncMock()
    resume = SimpleNamespace(id=resume_id, raw_text=sample_text)
    repository.lock_owned_resume_for_upload.return_value = resume
    repository.get_resume.return_value = resume
    storage = MagicMock()
    # Parser boundaries/deadlines have their own real-PDF tests.
    monkeypatch.setattr("services.resume_pdf_service.run_pdf_task", lambda *args: SimpleNamespace(text=sample_text))
    app = FastAPI()
    app.add_middleware(UploadBoundaryMiddleware)
    app.include_router(router)
    app.dependency_overrides[get_current_profile_id] = lambda: user_id
    app.dependency_overrides[function_scoped_resume_repository] = lambda: repository
    app.dependency_overrides[resume_pdf_storage] = lambda: storage
    return SimpleNamespace(app=app, client=TestClient(app), user=user_id, resume=resume_id,
                           repository=repository, storage=storage, url=f"/api/resumes/{resume_id}/pdf")


def upload(setup, data=b"%PDF-synthetic", mime="application/pdf"):
    return setup.client.post(setup.url, files={"file": ("resume.pdf", data, mime)})


def test_server_upload_uses_authenticated_owner_and_checks_after_storage(setup):
    events = []
    setup.storage.upload_pdf.side_effect = lambda *args: events.append("storage")
    async def after(*args):
        events.append("recheck")
        return SimpleNamespace()
    setup.repository.get_resume.side_effect = after
    assert upload(setup).status_code == 204
    assert events == ["storage", "recheck"]
    setup.repository.lock_owned_resume_for_upload.assert_awaited_once_with(setup.resume, setup.user)
    setup.storage.upload_pdf.assert_called_once_with(setup.user, setup.resume, b"%PDF-synthetic")


def test_delayed_upload_after_deletion_never_contacts_storage(setup):
    setup.repository.lock_owned_resume_for_upload.return_value = None
    assert upload(setup).status_code == 404
    setup.storage.upload_pdf.assert_not_called()


def test_object_is_removed_if_resume_disappears_while_upload_finishes(setup):
    setup.repository.get_resume.return_value = None
    assert upload(setup).status_code == 404
    setup.storage.upload_pdf.assert_called_once()
    setup.storage.delete_pdf.assert_called_once_with(setup.user, setup.resume)


def test_another_accounts_resume_cannot_be_uploaded(setup):
    setup.repository.lock_owned_resume_for_upload.return_value = None
    setup.app.dependency_overrides[get_current_profile_id] = uuid4
    assert upload(setup).status_code == 404
    setup.storage.upload_pdf.assert_not_called()


def test_unauthenticated_upload_cannot_parse_multipart(setup, monkeypatch):
    from starlette.formparsers import MultiPartParser
    del setup.app.dependency_overrides[get_current_profile_id]
    def unexpected(*args):
        raise AssertionError("Multipart parsed before auth")
    monkeypatch.setattr(MultiPartParser, "parse", unexpected)
    assert upload(setup).status_code == 401
    setup.storage.upload_pdf.assert_not_called()


@pytest.mark.parametrize("data,mime,status", [(b"text", "text/plain", 400),
    (b"text", "application/pdf", 400), (b"x" * (6 * 1024 * 1024), "application/pdf", 413)])
def test_pdf_storage_upload_retains_type_signature_and_body_limits(setup, data, mime, status):
    assert upload(setup, data, mime).status_code == status
    setup.storage.upload_pdf.assert_not_called()


def test_storage_outage_returns_retryable_error_without_deleting_resume(setup):
    setup.storage.upload_pdf.side_effect = StorageUploadError(status_code=503)
    assert upload(setup).status_code == 503
    setup.repository.delete_resume.assert_not_awaited()


def test_pdf_must_match_the_saved_resume(setup, monkeypatch):
    monkeypatch.setattr("services.resume_pdf_service.run_pdf_task", lambda *args: SimpleNamespace(text="different resume"))
    assert upload(setup).status_code == 409
    setup.storage.upload_pdf.assert_not_called()


def test_upload_and_delete_serialize_on_the_same_resume(monkeypatch):
    from services.resume_deletion_service import ResumeDeletionService
    monkeypatch.setattr("services.resume_pdf_service.run_pdf_task", lambda *args: SimpleNamespace(text="Python"))
    async def scenario():
        lock = asyncio.Lock()
        entered, finish = asyncio.Event(), asyncio.Event()
        state = {"resume": True, "pdf": False}
        user, resume_id = uuid4(), uuid4()
        class Repository:
            async def lock_owned_resume_for_upload(self, *args):
                await lock.acquire()
                return SimpleNamespace(raw_text="Python") if state["resume"] else None
            lock_owned_resume = lock_owned_resume_for_upload
            async def get_resume(self, *args):
                return SimpleNamespace() if state["resume"] else None
            async def delete_resume(self, *args):
                state["resume"] = False
        storage = MagicMock()
        async def threadpool(fn, *args):
            if fn is storage.upload_pdf:
                entered.set()
                await finish.wait()
                state["pdf"] = True
            else:
                state["pdf"] = False
        monkeypatch.setattr("services.resume_pdf_service.run_in_threadpool", threadpool)
        monkeypatch.setattr("services.resume_deletion_service.run_in_threadpool", threadpool)
        # Parsing uses the same threadpool helper; handle that separately.
        async def upload_threadpool(fn, *args):
            if fn is storage.upload_pdf:
                return await threadpool(fn, *args)
            if fn is storage.delete_pdf:
                state["pdf"] = False
                return
            return SimpleNamespace(text="Python")
        monkeypatch.setattr("services.resume_pdf_service.run_in_threadpool", upload_threadpool)
        repository = Repository()
        async def store():
            try:
                await ResumePdfService(repository, storage).store(resume_id, user, b"%PDF-synthetic")
            finally:
                lock.release()  # transaction completes before response
        async def delete():
            try:
                await ResumeDeletionService(repository, storage).delete(resume_id, user)
            finally:
                lock.release()
        writer = asyncio.create_task(store())
        await entered.wait()
        deleter = asyncio.create_task(delete())
        await asyncio.sleep(0)
        assert not deleter.done()
        finish.set()
        await asyncio.wait_for(asyncio.gather(writer, deleter), 1)
        assert state == {"resume": False, "pdf": False}
    asyncio.run(scenario())
