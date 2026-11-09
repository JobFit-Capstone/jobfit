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
