from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from config.settings import settings
from repositories import job_listing_repository as listings
from scripts.embed_jobs import pending_jobs_statement


def test_content_change_marks_vector_for_backfill_even_before_provider_calls(monkeypatch):
    engine = create_engine("sqlite://", hide_parameters=True)
    changed_id, current_id = uuid4(), uuid4()
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE jobs (id CHAR(32), user_id CHAR(32), is_active BOOLEAN, first_seen_at TEXT)"))
        connection.execute(text("CREATE TABLE embeddings (id CHAR(32), job_id CHAR(32), model TEXT, content_hash TEXT)"))
        for job_id in (changed_id, current_id):
            connection.execute(text("INSERT INTO jobs VALUES (:id, NULL, 1, NULL)"), {"id": job_id.hex})
            connection.execute(text("INSERT INTO embeddings VALUES (:id, :job, :model, 'old-vector-hash')"),
                               {"id": uuid4().hex, "job": job_id.hex, "model": settings.voyage_model})

    monkeypatch.setattr(listings, "_source_id", lambda *args: 1)
    monkeypatch.setattr(listings, "_company_id", lambda *args: uuid4())
    # SQLite's raw text binding needs a hex id; ORM result handling still returns UUIDs.
    monkeypatch.setattr(listings, "_find_existing", lambda *args: (changed_id.hex, "greenhouse", True, "old-job-hash"))
    monkeypatch.setattr(listings, "_update_job", lambda *args: None)
    with Session(engine) as db:
        assert list(db.scalars(pending_jobs_statement(100))) == []
        # Isolate the source-link write (PostgreSQL-specific SQL) while running
        # the actual invalidation statement and backfill selector against SQLite.
        execute = db.execute
        def execute_invalidation(statement, parameters=None, **kwargs):
            if str(statement).startswith("UPDATE embeddings"):
                return execute(statement, parameters, **kwargs)
            return None
        monkeypatch.setattr(db, "execute", execute_invalidation)
        result = listings.upsert_listing(db, {
            "source": "greenhouse", "external_id": "1", "company_name": "Test", "title": "Engineer",
            "apply_url": "https://example.test/job", "description_text": "Updated Python", "content_hash": "new-job-hash",
        })
        monkeypatch.setattr(db, "execute", execute)
        assert result.content_changed and not result.created
        db.commit()
        assert list(db.scalars(pending_jobs_statement(100))) == [changed_id]
        # The deferred marker survives the transaction even without an API key.
        assert db.scalar(text("SELECT content_hash FROM embeddings WHERE job_id = :id"), {"id": changed_id.hex}) is None
    engine.dispose()
