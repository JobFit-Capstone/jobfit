from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from config.settings import settings
from libraries.embeddings.text_builder import content_hash, job_text
from repositories import job_listing_repository as listings
from scripts.embed_jobs import pending_job_ids
from services.job_embedding_service import JobEmbeddingService


@pytest.fixture
def database():
    engine = create_engine("sqlite://", hide_parameters=True)
    with engine.begin() as db:
        db.execute(text("""CREATE TABLE jobs (
            id CHAR(32), user_id CHAR(32), is_active BOOLEAN, title TEXT, description TEXT,
            location TEXT, is_remote BOOLEAN, department TEXT, employment_type TEXT,
            salary_text TEXT, company_id CHAR(32))"""))
        db.execute(text("CREATE TABLE companies (id CHAR(32), name TEXT)"))
        db.execute(text("CREATE TABLE embeddings (id CHAR(32), job_id CHAR(32), model TEXT, content_hash TEXT)"))
    with Session(engine) as session:
        yield session
    engine.dispose()


def add_job(db, number, *, description="Current Python description", stored_description=None,
            model=None, missing=False, private=False, active=True):
    job = SimpleNamespace(id=UUID(int=number), title="Engineer", description=description,
                          company_name=None, location=None, is_remote=None, department=None,
                          employment_type=None, salary_text=None)
    db.execute(text("""INSERT INTO jobs VALUES
        (:id, :user, :active, :title, :description, NULL, NULL, NULL, NULL, NULL, NULL)
    """), {"id": job.id.hex, "user": uuid4().hex if private else None,
           "active": active, "title": job.title, "description": description})
    stamped_model = model or settings.voyage_model
    old = SimpleNamespace(**{**vars(job), "description": stored_description or description})
    digest = content_hash(job_text(old), stamped_model, "document")
    if not missing:
        db.execute(text("INSERT INTO embeddings VALUES (:id, :job, :model, :hash)"),
                   {"id": uuid4().hex, "job": job.id.hex, "model": stamped_model, "hash": digest})
    return job, digest


def test_legacy_non_null_hash_is_selected_and_reembedded_from_current_content(database, monkeypatch):
    job, old_hash = add_job(database, 1, stored_description="Older Java description")
    assert old_hash is not None
    selected = pending_job_ids(database, 100)
    assert selected == [job.id]

    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("test"))
    repository = MagicMock()
    repository.db.scalars.return_value.all.return_value = [job]
    repository.get_for_jobs.return_value = {
        job.id: SimpleNamespace(model=settings.voyage_model, content_hash=old_hash),
    }
    provider = MagicMock(return_value=[[0.1] * 1024])
    monkeypatch.setattr("services.job_embedding_service.voyage_client.embed_texts", provider)
    def persist(**values):
        database.execute(text("UPDATE embeddings SET content_hash = :hash WHERE job_id = :id"),
                         {"hash": values["content_hash"], "id": values["job_id"].hex})
    repository.upsert_job.side_effect = persist
    assert JobEmbeddingService(repository).embed_jobs(selected) == 1
    provider.assert_called_once_with([job_text(job)], input_type="document")
    expected = content_hash(job_text(job), settings.voyage_model, "document")
    assert expected != old_hash
    assert repository.upsert_job.call_args.kwargs["content_hash"] == expected
    assert pending_job_ids(database, 100) == []


def test_scan_advances_past_current_rows_and_excludes_private_inactive_jobs(database):
    current, _ = add_job(database, 1)
    stale, _ = add_job(database, 2, stored_description="Old description")
    missing, _ = add_job(database, 3, missing=True)
    add_job(database, 4, stored_description="Old description", private=True)
    add_job(database, 5, stored_description="Old description", active=False)
    assert pending_job_ids(database, 1, page_size=1) == [stale.id]
    assert pending_job_ids(database, 20, page_size=1) == [stale.id, missing.id]
    assert current.id not in pending_job_ids(database, 20)


def test_model_mismatch_and_null_hash_are_also_pending(database):
    changed_model, _ = add_job(database, 1, model="retired-model")
    invalidated, _ = add_job(database, 2)
    database.execute(text("UPDATE embeddings SET content_hash = NULL WHERE job_id = :id"),
                     {"id": invalidated.id.hex})
    assert pending_job_ids(database, 100) == [changed_model.id, invalidated.id]


def test_future_content_change_marks_vector_pending_before_provider_calls(database, monkeypatch):
    changed, _ = add_job(database, 1)
    add_job(database, 2)
    assert pending_job_ids(database, 100) == []
    monkeypatch.setattr(listings, "_source_id", lambda *args: 1)
    monkeypatch.setattr(listings, "_company_id", lambda *args: uuid4())
    monkeypatch.setattr(listings, "_find_existing", lambda *args: (changed.id.hex, "greenhouse", True, "old-job-hash"))
    monkeypatch.setattr(listings, "_update_job", lambda *args: None)
    execute = database.execute
    def execute_invalidation(statement, parameters=None, **kwargs):
        if str(statement).startswith("UPDATE embeddings"):
            return execute(statement, parameters, **kwargs)
        return None
    monkeypatch.setattr(database, "execute", execute_invalidation)
    result = listings.upsert_listing(database, {
        "source": "greenhouse", "external_id": "1", "company_name": "Test", "title": "Engineer",
        "apply_url": "https://example.test/job", "description_text": "Updated Python", "content_hash": "new-job-hash",
    })
    monkeypatch.setattr(database, "execute", execute)
    assert result.content_changed and not result.created
    database.commit()
    assert pending_job_ids(database, 100) == [changed.id]


def test_unhashable_job_does_not_abort_scan(database):
    empty, _ = add_job(database, 1)
    stale, _ = add_job(database, 2, stored_description="Old description")
    database.execute(text("UPDATE jobs SET title = '', description = '' WHERE id = :id"), {"id": empty.id.hex})
    assert pending_job_ids(database, 100) == [stale.id]
