from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from database.session import get_db
from libraries.resume_pdf_storage import StorageDeletionError, resume_pdf_storage
from repositories.resume_repository import function_scoped_resume_repository
from routers.resume_router import router


@pytest.fixture
def setup():
    user_id, resume_id = uuid4(), uuid4()
    events = []
    repository = AsyncMock()
    repository.lock_owned_resume.return_value = SimpleNamespace(id=resume_id)
    async def remove(*args):
        events.append("database_delete")
        return True
    repository.delete_resume.side_effect = remove
    storage = MagicMock()
    storage.delete_pdf.side_effect = lambda *args: events.append("storage_delete")
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_profile_id] = lambda: user_id
    app.dependency_overrides[function_scoped_resume_repository] = lambda: repository
    app.dependency_overrides[resume_pdf_storage] = lambda: storage
    return SimpleNamespace(app=app, client=TestClient(app), user=user_id, resume=resume_id,
                           repository=repository, storage=storage, events=events,
                           url=f"/api/resumes/{resume_id}")


def test_delete_api_removes_pdf_before_owned_database_record(setup):
    response = setup.client.delete(setup.url, params={"profile_id": str(uuid4())})
    assert response.status_code == 204
    assert setup.events == ["storage_delete", "database_delete"]
    setup.repository.lock_owned_resume.assert_awaited_once_with(setup.resume, setup.user)
    setup.storage.delete_pdf.assert_called_once_with(setup.user, setup.resume)
    setup.repository.delete_resume.assert_awaited_once_with(setup.resume, setup.user)


def test_storage_failure_retains_record_for_successful_retry(setup, caplog):
    setup.storage.delete_pdf.side_effect = StorageDeletionError(status_code=503)
    assert setup.client.delete(setup.url).status_code == 503
    setup.repository.delete_resume.assert_not_awaited()
    setup.storage.delete_pdf.side_effect = None
    assert setup.client.delete(setup.url).status_code == 204
    setup.repository.delete_resume.assert_awaited_once()
    assert all(record.exc_info is None for record in caplog.records)


def test_missing_or_foreign_resume_does_not_invoke_privileged_storage(setup):
    setup.repository.lock_owned_resume.return_value = None
    assert setup.client.delete(setup.url).status_code == 204
    setup.storage.delete_pdf.assert_not_called()
    setup.repository.delete_resume.assert_not_awaited()


def test_missing_token_does_not_reach_storage_or_database(setup):
    del setup.app.dependency_overrides[get_current_profile_id]
    assert setup.client.delete(setup.url).status_code == 401
    setup.repository.lock_owned_resume.assert_not_awaited()
    setup.storage.delete_pdf.assert_not_called()


def test_database_failure_after_storage_delete_can_retry_idempotently(setup):
    setup.repository.delete_resume.side_effect = [RuntimeError("commit failed"), True]
    with pytest.raises(RuntimeError, match="commit failed"):
        setup.client.delete(setup.url)
    assert setup.client.delete(setup.url).status_code == 204
    assert setup.storage.delete_pdf.call_count == 2


def test_database_commit_failure_does_not_send_success_before_retry(setup):
    # Use the real function-scoped session dependency to check its transaction
    # completes before a 204 response is sent.
    from repositories.resume_repository import ResumeRepository
    setup.app.dependency_overrides.pop(function_scoped_resume_repository)
    db = AsyncMock()
    db.commit.side_effect = [RuntimeError("commit failed"), None]
    async def session():
        try:
            yield db
            await db.commit()
        except Exception:
            await db.rollback()
            raise
    setup.app.dependency_overrides[get_db] = session
    from unittest.mock import patch
    with patch.object(ResumeRepository, "lock_owned_resume", AsyncMock(return_value=SimpleNamespace())), \
         patch.object(ResumeRepository, "delete_resume", AsyncMock(return_value=True)):
        with pytest.raises(RuntimeError, match="commit failed"):
            setup.client.delete(setup.url)
        db.rollback.assert_awaited_once()
        assert setup.client.delete(setup.url).status_code == 204
    assert setup.storage.delete_pdf.call_count == 2
