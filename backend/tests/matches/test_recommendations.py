from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from libraries.embeddings.text_builder import content_hash, job_text, resume_text
from libraries.request_timing import RecommendationTimingMiddleware, request_id
from routers.match_router import recommendation_service, router
from services.match_scoring_service import MatchScoringService
from services.recommendation_service import RecommendationService


@pytest.fixture
def setup():
    resume = SimpleNamespace(
        id=uuid4(), raw_text="Python SQL", resume_sections=[
            SimpleNamespace(section_type="skills", content="Python SQL"),
        ],
    )
    model = "test-model"
    vector = SimpleNamespace(
        model=model, embedding=[1.0, 0.0],
        content_hash=content_hash(resume_text({"skills": ["Python SQL"]}), model),
    )
    job = SimpleNamespace(
        id=uuid4(), title="Python developer", company_name="Acme",
        description="Python SQL", is_remote=None, salary_text="$45–$55/hr",
    )
    job_vector = SimpleNamespace(
        model=model, content_hash=content_hash(job_text(job), model, "document"),
    )
    repository = MagicMock()
    repository.owned_resume.return_value = resume
    repository.resume_vector.return_value = vector
    repository.active_job.return_value = job
    repository.candidates.return_value = [(job, job_vector, 0.8)]
    repository.save.return_value = uuid4()
    return RecommendationService(repository), repository, resume, vector, job, job_vector


def test_matching_uses_stored_cosine_and_saves_result(setup):
    service, repository, resume, _, job, _ = setup
    user_id = uuid4()
    result = service.match(resume.id, job.id, user_id)
    assert result.cosine_similarity == 0.8
    assert result.semantic_score == 80
    assert result.overall_score == 94  # 40% skills + 30% TF-IDF + 30% semantic
    assert result.matching_skills == ["python", "sql"]
    assert result.match_id == repository.save.return_value
    repository.owned_resume.assert_called_once_with(resume.id, user_id)
    repository.save.assert_called_once_with(user_id, result)


def test_other_users_resume_is_not_found(setup):
    service, repository, resume, _, job, _ = setup
    repository.owned_resume.return_value = None
    with pytest.raises(HTTPException) as error:
        service.match(resume.id, job.id, uuid4())
    assert error.value.status_code == 404
    repository.resume_vector.assert_not_called()
    repository.save.assert_not_called()


@pytest.mark.parametrize("problem", ["missing", "stale", "zero"])
def test_unusable_resume_embedding_is_explicit(setup, problem):
    service, repository, resume, vector, _, _ = setup
    if problem == "missing":
        repository.resume_vector.return_value = None
    elif problem == "stale":
        vector.content_hash = "old"
    else:
        vector.embedding = [0.0, 0.0]
    with pytest.raises(HTTPException) as error:
        service.recommend(resume.id, uuid4(), 20)
    assert error.value.status_code == 409
    repository.candidates.assert_not_called()


@pytest.mark.parametrize("problem", ["missing", "stale", "invalid"])
def test_unusable_selected_job_embedding_is_explicit(setup, problem):
    service, repository, resume, _, job, vector = setup
    if problem == "missing":
        repository.candidates.return_value = []
    elif problem == "stale":
        vector.content_hash = "old"
    else:
        repository.candidates.return_value = [(job, vector, float("nan"))]
    with pytest.raises(HTTPException) as error:
        service.match(resume.id, job.id, uuid4())
    assert error.value.status_code == 409
    repository.save.assert_not_called()


def test_inactive_or_private_job_is_not_found(setup):
    service, repository, resume, _, job, _ = setup
    repository.active_job.return_value = None
    with pytest.raises(HTTPException) as error:
        service.match(resume.id, job.id, uuid4())
    assert error.value.status_code == 404


def test_recommendations_sort_scores_and_get_does_not_write(setup):
    service, repository, resume, _, job, vector = setup
    second = SimpleNamespace(**{**vars(job), "id": uuid4()})
    stale = SimpleNamespace(model=vector.model, content_hash="old")
    repository.candidates.return_value = [
        (job, vector, 0.2), (second, vector, 0.9), (job, stale, 1.0),
    ]
    result = service.recommend(resume.id, uuid4(), 1)
    assert result.items[0].job_id == second.id
    assert result.skipped_candidates == 1
    repository.save.assert_not_called()


def test_post_recommendations_saves_only_returned_results(setup):
    service, repository, resume, _, _, _ = setup
    result = service.recommend(resume.id, uuid4(), 20, save=True)
    assert result.items[0].match_id == repository.save.return_value
    assert repository.save.call_count == 1


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 1.1, -1.1])
def test_scorer_rejects_invalid_cosine(value):
    with pytest.raises(ValueError):
        MatchScoringService().score("Python", "Python", cosine_similarity=value)


def test_stored_similarity_does_not_reencode_text():
    model = MagicMock()
    result = MatchScoringService(model=model).score("Python", "Python", cosine_similarity=-0.2)
    assert result.semantic_score == 0
    model.encode.assert_not_called()


def test_routes_authenticate_and_use_authenticated_owner(setup):
    service, repository, resume, _, job, _ = setup
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[recommendation_service] = lambda: service
    client = TestClient(app)
    url = f"/api/resumes/{resume.id}"
    assert client.get(f"{url}/recommendations").status_code == 401
    assert client.post(f"{url}/matches/{job.id}").status_code == 401
    user_id = uuid4()
    app.dependency_overrides[get_current_profile_id] = lambda: user_id
    assert client.get(f"{url}/recommendations?limit=0").status_code == 422
    response = client.get(f"{url}/recommendations?user_id={uuid4()}")
    assert response.status_code == 200
    assert response.json()["items"][0]["salary_text"] == "$45–$55/hr"
    repository.owned_resume.assert_called_once_with(resume.id, user_id)
    assert client.post(f"{url}/matches/{job.id}").status_code == 200


def test_recommendation_timings_are_correlated_and_include_failures(setup, caplog):
    service, repository, resume, _, _, _ = setup
    app = FastAPI()
    app.add_middleware(RecommendationTimingMiddleware)
    app.include_router(router)
    app.dependency_overrides[recommendation_service] = lambda: service
    app.dependency_overrides[get_current_profile_id] = lambda: uuid4()
    client = TestClient(app)
    url = f"/api/resumes/{resume.id}/recommendations"

    with caplog.at_level("INFO", logger="uvicorn.error.recommendation_timing"):
        response = client.get(url)
        assert response.status_code == 200
        correlation_id = response.headers["x-request-id"]
        messages = [record.getMessage() for record in caplog.records]
        for stage in ("resume_validation", "candidate_retrieval", "scoring_and_sorting", "request_total"):
            assert any(f"request_id={correlation_id} stage={stage} duration_ms=" in message for message in messages)
        assert request_id.get() is None

        caplog.clear()
        repository.owned_resume.return_value = None
        response = client.get(url)
        assert response.status_code == 404
        assert response.headers["x-request-id"] != correlation_id
        assert "outcome=error" in caplog.text
        assert "status=404" in caplog.text
        assert request_id.get() is None



def test_indexed_matches_and_recommendations_share_spacy_aliases_and_version(setup):
    service, repository, resume, resume_vector, job, vector = setup
    resume.raw_text = "Python3 Postgres"
    resume.resume_sections[0].content = resume.raw_text
    resume_vector.content_hash = content_hash(resume_text({"skills": [resume.raw_text]}), resume_vector.model)
    job.description = "Python PostgreSQL Ruby"
    vector.content_hash = content_hash(job_text(job), vector.model, "document")
    selected = service.match(resume.id, job.id, uuid4())
    recommended = service.recommend(resume.id, uuid4(), 20).items[0]
    for result in (selected, recommended):
        assert result.matching_skills == ["postgresql", "python"]
        assert result.missing_skills == ["ruby"]
        assert result.keyword_score == 66.67
        assert result.scoring_version == "spacy-phrases-v1-keyword40-tfidf30-semantic30-v2"



def test_oversized_tokenizer_input_does_not_abort_valid_recommendations(setup):
    service, repository, resume, _, job, vector = setup
    oversized = SimpleNamespace(**{**vars(job), "id": uuid4(), "description": "x" * 1_000_001})
    oversized_vector = SimpleNamespace(model=vector.model,
        content_hash=content_hash(job_text(oversized), vector.model, "document"))
    repository.candidates.return_value = [(oversized, oversized_vector, 0.9), (job, vector, 0.8)]
    response = service.recommend(resume.id, uuid4(), 20)
    assert response.skipped_candidates == 1
    assert [item.job_id for item in response.items] == [job.id]
