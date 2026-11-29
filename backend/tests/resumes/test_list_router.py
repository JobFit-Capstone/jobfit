from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from repositories.profile_repository import profile_repository
from repositories.resume_repository import resume_repository, function_scoped_resume_repository
from libraries.resume_pdf_storage import resume_pdf_storage
from routers.resume_router import router


@pytest.fixture
def setup():
    profile_id = uuid4()
    calls = []
    rows = []
    profile = SimpleNamespace(active_resume_id=None)

    class Repository:
        async def lock_owned_resume(self, resume_id, user_id):
            return SimpleNamespace(id=resume_id)

        async def share_lock_owned_resume(self, resume_id, user_id):
            calls.append(('lock', resume_id, user_id))
            return next((row for row in rows if row.id == resume_id), None)

        async def delete_resume(self, resume_id, user_id):
            calls.append((resume_id, user_id))
            return False

        async def get_resumes_by_user(self, user_id):
            calls.append(user_id)
            return rows

    class Profiles:
        async def get_profile(self, requested_id):
            return profile if requested_id == profile_id else None

        async def set_active_resume(self, requested_id, resume_id):
            calls.append(('set', requested_id, resume_id))
            profile.active_resume_id = resume_id
            return requested_id == profile_id

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_profile_id] = lambda: profile_id
    app.dependency_overrides[resume_repository] = Repository
    app.dependency_overrides[function_scoped_resume_repository] = Repository
    app.dependency_overrides[profile_repository] = Profiles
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
    }], 'active_resume_id': str(resume_id)}


def test_list_resumes_returns_empty_list_for_new_user(setup):
    app, profile_id, calls, _ = setup
    response = TestClient(app).get('/api/resumes')

    assert response.status_code == 200
    assert response.json() == {'items': [], 'active_resume_id': None}
    assert calls == [profile_id]


def test_list_resumes_requires_authentication(setup):
    app, _, calls, _ = setup
    del app.dependency_overrides[get_current_profile_id]

    assert TestClient(app).get('/api/resumes').status_code == 401
    assert calls == []


def _resume(day):
    return SimpleNamespace(id=uuid4(), file_name=f'{day}.pdf',
                           created_at=datetime(2026, 11, day, tzinfo=timezone.utc))


@pytest.fixture
def two_resumes(setup):
    # The repository returns resumes newest first.
    newest, older = _resume(20), _resume(10)
    setup[3].extend([newest, older])
    return newest, older


def test_newest_resume_is_active_until_the_user_chooses_one(setup, two_resumes):
    app = setup[0]
    newest, _ = two_resumes

    response = TestClient(app).get('/api/resumes')

    assert response.json()['active_resume_id'] == str(newest.id)


def test_chosen_resume_stays_active_after_a_newer_upload(setup, two_resumes):
    app, profile_id, calls, _ = setup
    _, older = two_resumes
    client = TestClient(app)

    assert client.put(f'/api/resumes/{older.id}/active').status_code == 204
    assert calls == [('lock', older.id, profile_id), ('set', profile_id, older.id)]
    assert client.get('/api/resumes').json()['active_resume_id'] == str(older.id)


def test_choice_of_a_resume_no_longer_listed_falls_back_to_newest(setup, two_resumes):
    app, _, _, rows = setup
    newest, older = two_resumes
    client = TestClient(app)
    client.put(f'/api/resumes/{older.id}/active')
    rows.remove(older)

    assert client.get('/api/resumes').json()['active_resume_id'] == str(newest.id)


def test_choosing_an_unowned_resume_returns_404_without_writing(setup):
    app, profile_id, calls, _ = setup
    other = uuid4()

    response = TestClient(app).put(f'/api/resumes/{other}/active')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Resume not found.'}
    assert calls == [('lock', other, profile_id)]


def test_choosing_an_active_resume_requires_authentication(setup):
    app, _, calls, _ = setup
    del app.dependency_overrides[get_current_profile_id]

    assert TestClient(app).put(f'/api/resumes/{uuid4()}/active').status_code == 401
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
