"""Router tests: no database. Service calls are monkeypatched.

Place in backend/tests/jobs/. Requires httpx (FastAPI's TestClient).
"""

import uuid
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from database.session import get_sync_db  # noqa: E402
from routers import job_router  # noqa: E402


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(job_router.router)
    app.dependency_overrides[get_sync_db] = lambda: object()
    return TestClient(app)


def test_all_job_routes_use_the_synchronous_database_dependency():
    routes = [
        route
        for route in job_router.router.routes
        if isinstance(route, APIRoute)
    ]

    assert {route.path for route in routes} == {
        "/api/jobs", "/api/jobs/search", "/api/jobs/saved", "/api/jobs/saved/{job_id}", "/api/jobs/{job_id}",
        "/api/jobs/{job_id}/skill-overlap",
    }
    for route in routes:
        uses_sync_session = any(
            dependency.call is get_sync_db
            for dependency in route.dependant.dependencies
        )
        assert uses_sync_session, route.path


def test_list_jobs_calls_service_not_itself(client, monkeypatch):
    captured = {}

    def fake_query_jobs(db, **kwargs):
        captured.update(kwargs)
        return [], 0

    monkeypatch.setattr(job_router, "query_jobs", fake_query_jobs)

    resp = client.get("/api/jobs", params={"q": "python", "remote": "true", "limit": 5})

    assert resp.status_code == 200
    assert resp.json() == {"items": [], "total": 0, "limit": 5, "offset": 0}
    assert captured == {
        "q": "python",
        "company": None,
        "remote": True,
        "limit": 5,
        "offset": 0,
    }


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_jobs_validates_paging(client, monkeypatch, params):
    monkeypatch.setattr(job_router, "query_jobs", lambda db, **kw: ([], 0))

    assert client.get("/api/jobs", params=params).status_code == 422


def test_get_job_calls_service_and_404s_when_missing(client, monkeypatch):
    seen = {}

    def fake_fetch_job(db, job_id):
        seen["job_id"] = job_id
        return None

    monkeypatch.setattr(job_router, "fetch_job", fake_fetch_job)
    job_id = uuid.uuid4()

    resp = client.get(f"/api/jobs/{job_id}")

    assert resp.status_code == 404
    assert seen["job_id"] == job_id


def test_get_job_404s_when_inactive(client, monkeypatch):
    monkeypatch.setattr(
        job_router, "fetch_job", lambda db, job_id: SimpleNamespace(is_active=False)
    )

    assert client.get(f"/api/jobs/{uuid.uuid4()}").status_code == 404


def test_get_job_rejects_non_uuid(client):
    assert client.get("/api/jobs/not-a-uuid").status_code == 422


@pytest.mark.parametrize("use_selected_resume", [False, True])
@pytest.mark.parametrize("resume_text,posting,matching,missing", [
    ("JavaScript, Python and SQL", "Java, Python and SQL", ["python", "sql"], ["java"]),
    ("JS, Python3 and Postgres", "JavaScript, Python and PostgreSQL", ["javascript", "postgresql", "python"], []),
])
def test_job_skill_overlap_uses_the_selected_or_latest_owned_resume(
    client, monkeypatch, use_selected_resume, resume_text, posting, matching, missing,
):
    from auth.dependencies import get_current_profile_id

    user_id, resume_id, job_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    client.app.dependency_overrides[get_current_profile_id] = lambda: user_id
    resume = SimpleNamespace(id=resume_id, raw_text=resume_text, file_name="resume.pdf")

    def latest_resume(self, owner):
        assert not use_selected_resume
        assert owner == user_id
        return resume

    def owned_resume(self, selected, owner):
        assert use_selected_resume
        assert (selected, owner) == (resume_id, user_id)
        return resume

    monkeypatch.setattr(job_router.MatchRepository, "latest_resume", latest_resume)
    monkeypatch.setattr(job_router.MatchRepository, "owned_resume", owned_resume)
    monkeypatch.setattr(
        job_router, "fetch_job",
        lambda db, selected: SimpleNamespace(is_active=True, description=posting)
        if selected == job_id else None,
    )

    params = {"resume_id": str(resume_id)} if use_selected_resume else {}
    response = client.get(f"/api/jobs/{job_id}/skill-overlap", params=params)
    assert response.status_code == 200
    assert response.json() == {
        "resume_id": str(resume_id),
        "resume_filename": "resume.pdf",
        "matching_skills": matching,
        "missing_skills": missing,
    }


def test_job_skill_overlap_handles_missing_resumes(client, monkeypatch):
    from auth.dependencies import get_current_profile_id

    client.app.dependency_overrides[get_current_profile_id] = uuid.uuid4
    monkeypatch.setattr(job_router, "fetch_job", lambda db, job_id: SimpleNamespace(is_active=True))
    monkeypatch.setattr(job_router.MatchRepository, "latest_resume", lambda self, user_id: None)
    monkeypatch.setattr(job_router.MatchRepository, "owned_resume", lambda self, resume_id, user_id: None)
    path = f"/api/jobs/{uuid.uuid4()}/skill-overlap"

    response = client.get(path)
    assert response.status_code == 200
    assert response.json() is None
    assert client.get(path, params={"resume_id": str(uuid.uuid4())}).status_code == 404


@pytest.mark.parametrize("live_status", ["error", "provider_rate_limited", "provider_unconfigured", "quota_exhausted"])
def test_search_preserves_provider_failure_notice(client, monkeypatch, live_status):
    from auth.dependencies import get_current_profile_id
    from services.job_search_service import SearchOutcome

    client.app.dependency_overrides[get_current_profile_id] = uuid.uuid4
    captured = {}

    def search(db, params, **kwargs):
        captured.update(kwargs)
        return SearchOutcome([], 0, params.page, False, None, live_status)

    monkeypatch.setattr(job_router, "perform_search", search)
    response = client.get("/api/jobs/search", params={"q": "python", "live": True})

    assert response.status_code == 200
    assert response.json()["live_status"] == live_status
    assert response.json()["quota_exhausted"] == (live_status == "quota_exhausted")
    assert captured["live"] is True


def test_search_includes_salary_when_available(client, monkeypatch):
    from auth.dependencies import get_current_profile_id
    from services.job_search_service import SearchOutcome

    client.app.dependency_overrides[get_current_profile_id] = uuid.uuid4
    row = {
        "id": uuid.uuid4(), "title": "Developer", "company_name": "Acme",
        "location": None, "remote": None, "employment_type": None,
        "posted_at": None, "apply_url": "https://example.com/jobs",
        "source": "greenhouse", "salary_text": "$90,000–$110,000 per year",
    }
    monkeypatch.setattr(job_router, "perform_search", lambda *_args, **_kwargs:
                        SearchOutcome([row], 1, 1, True, None, "cached"))

    response = client.get("/api/jobs/search", params={"q": "developer"})

    assert response.status_code == 200
    assert response.json()["results"][0]["salary_text"] == row["salary_text"]


def test_search_requires_authentication(client, monkeypatch):
    def unexpected_search(*args, **kwargs):
        pytest.fail("Unauthenticated search reached the service")

    monkeypatch.setattr(job_router, "perform_search", unexpected_search)
    assert client.get("/api/jobs/search", params={"q": "python"}).status_code == 401


def test_saved_routes_require_authentication(client):
    path = f"/api/jobs/saved/{uuid.uuid4()}"
    for method, route in [("GET", "/api/jobs/saved"), ("PUT", path), ("DELETE", path)]:
        assert client.request(method, route).status_code in (401, 403)


def test_save_job_rejects_unavailable_listing(client, monkeypatch):
    from auth.dependencies import get_current_profile_id

    client.app.dependency_overrides[get_current_profile_id] = uuid.uuid4
    monkeypatch.setattr(job_router, "fetch_job", lambda db, job_id: None)

    assert client.put(f"/api/jobs/saved/{uuid.uuid4()}").status_code == 404
