from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from database.session import get_sync_db
from routers.match_router import history_router


@pytest.fixture
def setup():
    profile_id = uuid4()
    calls = []
    row = {
        "id": uuid4(), "title": "Frontend Engineer", "filename": "resume.pdf",
        "overall_score": 72.5, "keyword_score": 60.0, "semantic_score": None,
        "matched_keywords": ["react"], "missing_keywords": ["graphql"],
        "created_at": datetime(2026, 11, 9, tzinfo=timezone.utc),
    }

    class Result:
        def mappings(self):
            return self

        def all(self):
            return [row]

        def one_or_none(self):
            return {
                **row,
                "resume_id": uuid4(),
                "job_id": uuid4(),
                "posting_text": "Build interfaces with React.\nExperience with GraphQL.",
                "resume_text": "Used Reactivity in a tutorial.\nBuilt a React dashboard.",
                "score_details": {"tfidf_score": 31.85, "scoring_version": "keyword60-tfidf40-v1", "semantic_fallback_reason": "voyage_unconfigured"},
            }

    class Session:
        def execute(self, statement, params):
            calls.append((str(statement), params))
            return Result()

    app = FastAPI()
    app.include_router(history_router)
    app.dependency_overrides[get_current_profile_id] = lambda: profile_id
    app.dependency_overrides[get_sync_db] = Session
    return TestClient(app), profile_id, calls


def test_history_without_limit_returns_every_analysis(setup):
    client, profile_id, calls = setup

    response = client.get("/api/analyses")

    assert response.status_code == 200
    assert [item["title"] for item in response.json()] == ["Frontend Engineer"]
    sql, params = calls[0]
    assert "LIMIT" not in sql
    assert params == {"user_id": profile_id}


def test_history_limit_returns_only_the_newest(setup):
    client, profile_id, calls = setup

    response = client.get("/api/analyses", params={"limit": 5})

    assert response.status_code == 200
    sql, params = calls[0]
    assert sql.rstrip().endswith("ORDER BY matches.created_at DESC, matches.id LIMIT :limit")
    assert params == {"user_id": profile_id, "limit": 5}


@pytest.mark.parametrize("limit", [0, -1, 101, "five"])
def test_history_rejects_out_of_range_limit(setup, limit):
    client, _, calls = setup

    assert client.get("/api/analyses", params={"limit": limit}).status_code == 422
    assert calls == []


def test_detail_returns_keyword_evidence_from_owned_analysis(setup):
    client, profile_id, calls = setup
    analysis_id = uuid4()

    response = client.get(f"/api/analyses/{analysis_id}")

    assert response.status_code == 200
    assert response.json()["keyword_evidence"] == [
        {
            "keyword": "react",
            "posting_excerpt": "Build interfaces with React.",
            "resume_excerpt": "Built a React dashboard.",
        },
        {
            "keyword": "graphql",
            "posting_excerpt": "Experience with GraphQL.",
            "resume_excerpt": None,
        },
    ]
    assert calls[0][1] == {"user_id": profile_id, "analysis_id": analysis_id}
    assert response.json()["tfidf_score"] == 31.85
    assert response.json()["scoring_version"] == "keyword60-tfidf40-v1"
    assert response.json()["overall_score"] == 72.5
    assert response.json()["keyword_score"] == 60.0
    assert response.json()["semantic_fallback_reason"] == "voyage_unconfigured"
    assert response.json()["target_job"]["title"] == "Frontend Engineer"
    assert response.json()["posting_terms"] == []
    assert [(item["label"], item["status"]) for item in response.json()["requirements"]] == [
        ("react", "limited"),
        ("graphql", "unverified"),
    ]


def test_analysis_handoff_cannot_override_authenticated_owner_with_query_parameter(setup):
    client, owner, calls = setup
    other_user = uuid4()
    client.app.dependency_overrides[get_current_profile_id] = lambda: other_user

    class EmptyResult:
        def mappings(self):
            return self

        def one_or_none(self):
            return None

    class RestrictedSession:
        def execute(self, statement, params):
            calls.append((str(statement), params))
            return EmptyResult()

    client.app.dependency_overrides[get_sync_db] = RestrictedSession
    response = client.get(f"/api/analyses/{uuid4()}?user_id={owner}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Analysis not found"}
    sql, params = calls[-1]
    assert "WHERE matches.user_id = :user_id" in sql
    assert "AND matches.id = :analysis_id" in sql
    assert params["user_id"] == other_user
