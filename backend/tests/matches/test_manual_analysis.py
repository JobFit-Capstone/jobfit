from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr

from auth.dependencies import get_current_profile_id
from config.settings import settings
from libraries.embeddings.text_builder import content_hash, job_text, resume_text
from libraries.embeddings.voyage_client import VoyageEmbeddingError, VoyageNotConfiguredError
from libraries.scoring.similarity import vector_cosine_similarity
from libraries.scoring.types import KEYWORD_ONLY_SCORING_VERSION, SCORING_VERSION
from routers.match_router import router
from services import manual_analysis_service as module
from services.manual_analysis_service import ManualAnalysisService, manual_analysis_service


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setattr(settings, "voyage_model", "test-model")
    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("test-key"))
    resume = SimpleNamespace(id=uuid4(), raw_text="Python SQL", resume_sections=[
        SimpleNamespace(section_type="skills", content="Python SQL"),
    ])
    vector = SimpleNamespace(model="test-model", embedding=[1.0, 0.0],
                             content_hash=content_hash(resume_text({"skills": ["Python SQL"]}), "test-model"))
    repository = MagicMock()
    repository.owned_resume.return_value = resume
    repository.resume_vector.return_value = vector
    repository.save_scores.return_value = uuid4()
    embed = MagicMock(return_value=[0.8, 0.6])
    monkeypatch.setattr(module.voyage_client, "embed_job", embed)
    embed_resume = MagicMock()
    monkeypatch.setattr(module.voyage_client, "embed_resume", embed_resume)
    return ManualAnalysisService(repository), repository, resume, vector, embed, embed_resume


@pytest.mark.parametrize("left,right,expected", [
    ([1, 0], [1, 0], 1), ([1, 0], [0, 1], 0), ([1, 0], [-1, 0], -1),
    ([2, 0], [3, 4], 0.6),
])
def test_cosine_math(left, right, expected):
    assert vector_cosine_similarity(left, right) == pytest.approx(expected)


def test_semantic_scoring_and_persistence(setup):
    service, repository, resume, _, embed, embed_resume = setup
    owner = uuid4()
    analysis_id = service.analyze_description(resume.id, owner, "Engineer", resume.raw_text)
    assert analysis_id == repository.save_scores.return_value
    job = repository.add_job.call_args.args[0]
    assert job.user_id == owner
    assert job.description == resume.raw_text
    embed.assert_called_once_with(job_text(job), model="test-model")
    embed_resume.assert_not_called()
    saved_owner, resume_id, job_id, scores, details = repository.save_scores.call_args.args
    assert (saved_owner, resume_id, job_id) == (owner, resume.id, job.id)
    assert scores["keyword_score"] == 100
    assert scores["tfidf_score"] == 100
    assert scores["semantic_score"] == 80
    assert scores["overall_score"] == 94
    assert details == {"tfidf_score": 100, "cosine_similarity": pytest.approx(0.8),
                       "embedding_model": "test-model", "scoring_version": SCORING_VERSION}


@pytest.mark.parametrize("problem", [
    "missing", "stale", "model", "no_key", "blank_key", "provider", "unconfigured",
    "zero_posting", "dimensions", "nonfinite_posting", "zero_resume", "nonfinite_resume",
    "no_sections",
])
def test_each_unavailable_vector_case_saves_keyword_only_analysis(setup, monkeypatch, problem):
    service, repository, resume, vector, embed, embed_resume = setup
    if problem == "missing":
        repository.resume_vector.return_value = None
    elif problem == "stale":
        vector.content_hash = "old"
    elif problem == "model":
        vector.model = "different-model"
    elif problem in {"no_key", "blank_key"}:
        monkeypatch.setattr(settings, "voyage_api_key", None if problem == "no_key" else SecretStr(" "))
    elif problem in {"provider", "unconfigured"}:
        embed.side_effect = (VoyageEmbeddingError if problem == "provider" else VoyageNotConfiguredError)("unavailable")
    elif problem == "zero_posting":
        embed.return_value = [0, 0]
    elif problem == "dimensions":
        embed.return_value = [1]
    elif problem == "nonfinite_posting":
        embed.return_value = [float("nan"), 1]
    elif problem == "zero_resume":
        vector.embedding = [0, 0]
    elif problem == "nonfinite_resume":
        vector.embedding = [float("inf"), 1]
    elif problem == "no_sections":
        resume.resume_sections = []
    service.analyze_description(resume.id, uuid4(), "Engineer", "Python SQL")
    scores, details = repository.save_scores.call_args.args[-2:]
    assert scores["semantic_score"] is None
    assert scores["overall_score"] == round(0.6 * scores["keyword_score"] + 0.4 * scores["tfidf_score"], 2)
    assert details["cosine_similarity"] is None
    assert details["embedding_model"] is None
    assert details["scoring_version"] == KEYWORD_ONLY_SCORING_VERSION
    assert details["semantic_fallback_reason"]
    repository.add_job.assert_called_once()
    embed_resume.assert_not_called()
    if problem not in {"provider", "unconfigured", "zero_posting", "dimensions", "nonfinite_posting"}:
        embed.assert_not_called()


def test_keyword_only_weighting_with_partial_keyword_coverage(setup):
    service, repository, resume, _, _, _ = setup
    resume.raw_text = "Python"
    repository.resume_vector.return_value = None
    service.analyze_description(resume.id, uuid4(), "Engineer", "Python SQL")
    scores = repository.save_scores.call_args.args[-2]
    assert scores["keyword_score"] == 50
    assert scores["overall_score"] == round(30 + 0.4 * scores["tfidf_score"], 2)
    assert scores["semantic_score"] is None


def test_zero_cosine_is_semantic_not_a_fallback(setup):
    service, repository, resume, _, embed, _ = setup
    embed.return_value = [0, 1]
    service.analyze_description(resume.id, uuid4(), "Engineer", resume.raw_text)
    scores, details = repository.save_scores.call_args.args[-2:]
    assert scores["semantic_score"] == 0
    assert scores["overall_score"] == 70
    assert details["scoring_version"] == SCORING_VERSION


def test_other_users_resume_is_404_before_provider_or_writes(setup):
    service, repository, resume, _, embed, _ = setup
    repository.owned_resume.return_value = None
    with pytest.raises(HTTPException) as failure:
        service.analyze_description(resume.id, uuid4(), "Engineer", "Python SQL")
    assert failure.value.status_code == 404
    embed.assert_not_called()
    repository.add_job.assert_not_called()
    repository.save_scores.assert_not_called()


@pytest.mark.parametrize("empty", ["resume", "description"])
def test_empty_scoreable_text_is_422_without_provider_or_writes(setup, empty):
    service, repository, resume, _, embed, _ = setup
    if empty == "resume":
        resume.raw_text = " "
    with pytest.raises(HTTPException) as failure:
        service.analyze_description(resume.id, uuid4(), "Engineer", " " if empty == "description" else "Python SQL")
    assert failure.value.status_code == 422
    embed.assert_not_called()
    repository.add_job.assert_not_called()


def test_route_keeps_auth_validation_and_uuid_response_with_fallback(setup):
    service, repository, resume, _, embed, _ = setup
    repository.resume_vector.return_value = None
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[manual_analysis_service] = lambda: service
    client = TestClient(app)
    url = f"/api/resumes/{resume.id}/analyses"
    payload = {"title": "Engineer", "description": "Python SQL " * 12}
    assert client.post(url, json=payload).status_code == 401
    owner = uuid4()
    app.dependency_overrides[get_current_profile_id] = lambda: owner
    assert client.post(url, json={**payload, "description": "short"}).status_code == 422
    assert client.post(url, json={**payload, "title": " "}).status_code == 422
    response = client.post(url, json=payload)
    assert response.status_code == 201
    assert response.json() == str(repository.save_scores.return_value)
    repository.owned_resume.assert_called_once_with(resume.id, owner)
    embed.assert_not_called()



def test_manual_analysis_persists_spacy_aliases_and_new_version(setup):
    service, repository, resume, _, _, _ = setup
    resume.raw_text = "Python3 Postgres JS"
    repository.resume_vector.return_value = None
    service.analyze_description(resume.id, uuid4(), "Engineer", "Python PostgreSQL JavaScript Ruby")
    scores, details = repository.save_scores.call_args.args[-2:]
    assert scores["keyword_score"] == 75
    assert scores["matching_skills"] == ["javascript", "postgresql", "python"]
    assert scores["missing_skills"] == ["ruby"]
    assert details["scoring_version"] == "spacy-phrases-v1-keyword60-tfidf40-v2"
