from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from repositories.profile_repository import profile_repository
from routers.profile_router import router


@pytest.fixture
def setup():
    profile_id = uuid4()
    profile = SimpleNamespace(
        id=profile_id,
        email="jane@example.com",
        full_name="Jane Doe",
        first_name="Jane",
        last_name="Doe",
        phone=None,
        location=None,
        linkedin_url=None,
        portfolio_url=None,
        created_at=datetime(2026, 11, 1, tzinfo=timezone.utc),
        updated_at=datetime(2026, 11, 1, tzinfo=timezone.utc),
    )
    profiles = {profile_id: profile}
    lookups = []
    updates = []

    class Repository:
        async def get_profile(self, requested_id):
            lookups.append(requested_id)
            return profiles.get(requested_id)

        async def update_profile(self, requested_id, values):
            updates.append((requested_id, values))
            row = profiles.get(requested_id)
            if row is not None:
                for key, value in values.items():
                    setattr(row, key, value)
            return row

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_profile_id] = lambda: profile_id
    app.dependency_overrides[profile_repository] = Repository
    return SimpleNamespace(
        client=TestClient(app), app=app, profile_id=profile_id,
        profiles=profiles, lookups=lookups, updates=updates,
    )


def test_get_profile_returns_authenticated_users_profile(setup):
    response = setup.client.get("/api/profile")

    assert response.status_code == 200
    assert setup.lookups == [setup.profile_id]
    assert response.json() == {
        "id": str(setup.profile_id),
        "email": "jane@example.com",
        "full_name": "Jane Doe",
        "first_name": "Jane",
        "last_name": "Doe",
        "phone": None,
        "location": None,
        "linkedin_url": None,
        "portfolio_url": None,
        "created_at": "2026-11-01T00:00:00Z",
        "updated_at": "2026-11-01T00:00:00Z",
    }


def test_get_profile_returns_404_when_missing(setup):
    setup.profiles.clear()

    response = setup.client.get("/api/profile")

    assert response.status_code == 404
    assert response.json() == {"detail": "Profile not found."}


def test_profile_routes_require_authentication(setup):
    del setup.app.dependency_overrides[get_current_profile_id]

    assert setup.client.get("/api/profile").status_code == 401
    assert setup.client.patch("/api/profile", json={"phone": "555-123-4567"}).status_code == 401
    assert setup.lookups == []
    assert setup.updates == []


def test_update_profile_trims_values_and_derives_full_name(setup):
    response = setup.client.patch("/api/profile", json={
        "first_name": "  Janet ",
        "last_name": "Smith",
        "phone": "+1 (555) 123-4567",
        "location": "Fullerton, CA",
        "linkedin_url": "https://www.linkedin.com/in/janet",
        "portfolio_url": "",
    })

    assert response.status_code == 200
    assert setup.updates == [(setup.profile_id, {
        "first_name": "Janet",
        "last_name": "Smith",
        "phone": "+1 (555) 123-4567",
        "location": "Fullerton, CA",
        "linkedin_url": "https://www.linkedin.com/in/janet",
        "portfolio_url": None,
        "full_name": "Janet Smith",
    })]
    body = response.json()
    assert body["full_name"] == "Janet Smith"
    assert body["portfolio_url"] is None


def test_partial_update_keeps_other_fields(setup):
    response = setup.client.patch("/api/profile", json={"phone": "555 123 4567"})

    assert response.status_code == 200
    # Names were not sent, so full_name is left alone.
    assert setup.updates == [(setup.profile_id, {"phone": "555 123 4567"})]
    assert response.json()["full_name"] == "Jane Doe"


def test_clearing_one_name_rebuilds_full_name_from_the_other(setup):
    response = setup.client.patch("/api/profile", json={"last_name": ""})

    assert response.status_code == 200
    assert setup.updates == [(setup.profile_id, {"last_name": None, "full_name": "Jane"})]


def test_empty_update_writes_nothing(setup):
    response = setup.client.patch("/api/profile", json={})

    assert response.status_code == 200
    assert setup.updates == []
    assert response.json()["first_name"] == "Jane"


def test_update_profile_returns_404_when_missing(setup):
    setup.profiles.clear()

    response = setup.client.patch("/api/profile", json={"phone": "555-123-4567"})

    assert response.status_code == 404
    assert setup.updates == []


@pytest.mark.parametrize("payload", [
    {"email": "attacker@example.com"},
    {"full_name": "Someone Else"},
    {"id": str(uuid4())},
    {"phone": "call me"},
    {"phone": "12345"},
    {"phone": "1" * 31},
    {"linkedin_url": "linkedin.com/in/jane"},
    {"portfolio_url": "javascript:alert(1)"},
    {"portfolio_url": "https://exa mple.com"},
    {"first_name": "x" * 101},
    {"location": "x" * 121},
])
def test_update_profile_rejects_invalid_or_read_only_fields(setup, payload):
    response = setup.client.patch("/api/profile", json=payload)

    assert response.status_code == 422
    assert setup.updates == []
