from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from repositories.resume_repository import resume_repository, function_scoped_resume_repository
from libraries.resume_pdf_storage import resume_pdf_storage
from routers.resume_router import router


@pytest.fixture
def setup():
    profile_id = uuid4()
    calls = []
    rows = []

    class Repository:
        async def lock_owned_resume(self, resume_id, user_id):
            return SimpleNamespace(id=resume_id)

        async def delete_resume(self, resume_id, user_id):
            calls.append((resume_id, user_id))
            return False

        async def get_resumes_by_user(self, user_id):
            calls.append(user_id)
            return rows

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_profile_id] = lambda: profile_id
    app.dependency_overrides[resume_repository] = Repository
    app.dependency_overrides[function_scoped_resume_repository] = Repository
    app.dependency_overrides[resume_pdf_storage] = lambda: SimpleNamespace(delete_pdf=lambda *args: None)
    return app, profile_id, calls, rows


def test_list_resumes_returns_metadata_for_authenticated_user(setup):
    app, profile_id, calls, rows = setup
    resume_id = uuid4()
    rows.append(SimpleNamespace(
        id=resume_id,
        file_name=None,
        created_at=datetime(2026, 11, 5, tzinfo=timezone.utc),
        raw_text='Private resume contents',
    ))

    # A supplied profile ID must not override the authenticated identity.
    response = TestClient(app).get('/api/resumes', params={'profile_id': str(uuid4())})

    assert response.status_code == 200
    assert calls == [profile_id]
    assert response.json() == {'items': [{
        'resume_id': str(resume_id),
        'filename': None,
        'created_at': '2026-11-05T00:00:00Z',
    }]}


def test_list_resumes_returns_empty_list_for_new_user(setup):
    app, profile_id, calls, _ = setup
    response = TestClient(app).get('/api/resumes')

    assert response.status_code == 200
    assert response.json() == {'items': []}
    assert calls == [profile_id]


def test_list_resumes_requires_authentication(setup):
    app, _, calls, _ = setup
    del app.dependency_overrides[get_current_profile_id]

    assert TestClient(app).get('/api/resumes').status_code == 401
    assert calls == []


def test_delete_resume_is_scoped_and_idempotent(setup):
    app, profile_id, calls, _ = setup
    resume_id = uuid4()
    response = TestClient(app).delete(
        f"/api/resumes/{resume_id}", params={"profile_id": str(uuid4())}
    )
    assert response.status_code == 204
    assert calls == [(resume_id, profile_id)]


def test_delete_resume_requires_authentication(setup):
    app, _, calls, _ = setup
    del app.dependency_overrides[get_current_profile_id]
    assert TestClient(app).delete(f"/api/resumes/{uuid4()}").status_code == 401
    assert calls == []
