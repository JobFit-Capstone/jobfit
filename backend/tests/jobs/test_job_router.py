"""Router tests: no database. Service calls are monkeypatched.

Place in backend/tests/jobs/. Requires httpx (FastAPI's TestClient).
"""

import sys
import types
import uuid
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

# database.session builds engines from settings at import time. If it can't be
# imported here, stub the synchronous dependency: these tests never touch a DB.
try:
    import database.session  # noqa: F401
except Exception:
    _stub = types.ModuleType("database.session")
    _stub.get_sync_db = lambda: None
    sys.modules["database.session"] = _stub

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

    assert {route.path for route in routes} == {"/api/jobs", "/api/jobs/{job_id}"}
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
