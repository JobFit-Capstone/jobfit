"""Requires TEST_DATABASE_URL pointing to a dedicated, migrated Supabase test DB."""

import os
from uuid import uuid4

import pymupdf
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

import main
from auth.dependencies import get_current_profile_id
from config.settings import settings
from database.session import _database_url_for_driver, get_db, get_sync_db, make_engine
from libraries.embeddings import voyage_client
from libraries.embeddings.voyage_client import VoyageEmbeddingError

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set")


@pytest.fixture
def database():
    engine = make_engine(TEST_DATABASE_URL)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def client(database, monkeypatch):
    profile_id = uuid4()
    with database.begin() as connection:
        # The initial migration's auth trigger creates the profile.
        connection.execute(text("""
            INSERT INTO auth.users (id, email, raw_user_meta_data)
            VALUES (:id, 'integration@example.test', '{"full_name":"Test User"}')
        """), {"id": profile_id})

    async def test_db():
        # One engine per request avoids sharing asyncpg connections across the
        # separate event loops used by TestClient requests.
        engine = create_async_engine(_database_url_for_driver("asyncpg", TEST_DATABASE_URL))
        try:
            async with async_sessionmaker(engine)() as session:
                try:
                    yield session
                    await session.commit()
                except Exception:
                    await session.rollback()
                    raise
        finally:
            await engine.dispose()

    def sync_db():
        with Session(database) as session:
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    monkeypatch.setattr(main, "sync_engine", database)
    monkeypatch.setattr(settings, "voyage_api_key", SecretStr("integration-test-only"))
    monkeypatch.setattr(voyage_client, "embed_resume", lambda value: [0.1] * 1024)
    main.app.dependency_overrides[get_db] = test_db
    main.app.dependency_overrides[get_sync_db] = sync_db
    main.app.dependency_overrides[get_current_profile_id] = lambda: profile_id
    try:
        with TestClient(main.app) as test_client:
            yield test_client, profile_id
    finally:
        main.app.dependency_overrides.clear()
        with database.begin() as connection:
            connection.execute(text("DELETE FROM auth.users WHERE id = :id"), {"id": profile_id})


def test_health_and_cached_search_use_migrated_schema(client):
    http, _ = client
    assert http.get("/health").json()["status"] == "healthy"
    response = http.get("/api/jobs/search", params={"q": "python", "live": False})
    assert response.status_code == 200
    assert response.json()["live_status"] == "local_only"


def test_health_rejects_missing_active_resume_column(database, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace

    with database.connect() as connection:
        transaction = connection.begin()
        try:
            connection.execute(text('ALTER TABLE profiles DROP COLUMN active_resume_id'))
            monkeypatch.setattr(main, 'sync_engine', SimpleNamespace(
                connect=lambda: nullcontext(connection)))
            response = TestClient(main.app).get('/health')
            assert response.status_code == 503
            assert response.json()['database'] == 'ok'
            assert response.json()['schema'] == 'unavailable'
        finally:
            transaction.rollback()


@pytest.fixture
def selection_rows(client, database):
    http, owner = client
    other, own_old, own_new, foreign = (uuid4() for _ in range(4))
    with database.begin() as db:
        db.execute(text("INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES (:id, :email, '{}')"),
                   {"id": other, "email": f"{other}@example.test"})
        for resume, user, created in ((own_old, owner, "2026-11-01"),
                                      (own_new, owner, "2026-11-02"),
                                      (foreign, other, "2026-11-03")):
            db.execute(text("INSERT INTO resumes (id, user_id, raw_text, created_at) VALUES (:id, :user, 'Synthetic resume', :created)"),
                       {"id": resume, "user": user, "created": created})
    try:
        yield http, owner, other, own_old, own_new, foreign
    finally:
        with database.begin() as db:
            db.execute(text("DELETE FROM auth.users WHERE id = :id"), {"id": other})


def test_active_resume_api_ownership(selection_rows, database):
    http, owner, _, own_old, own_new, foreign = selection_rows
    assert http.get('/api/resumes').json()['active_resume_id'] == str(own_new)
    assert http.put(f'/api/resumes/{own_old}/active').status_code == 204
    assert http.put(f'/api/resumes/{foreign}/active').status_code == 404
    assert http.get('/api/resumes').json()['active_resume_id'] == str(own_old)
    with database.connect() as db:
        assert db.scalar(text('SELECT active_resume_id FROM profiles WHERE id = :id'), {'id': owner}) == own_old


def test_active_resume_direct_authenticated_write(selection_rows, database):
    from sqlalchemy.exc import IntegrityError

    _, owner, other, own_old, _, foreign = selection_rows
    with database.connect() as db, db.begin():
        db.execute(text('SET LOCAL ROLE authenticated'))
        db.execute(text("SELECT set_config('request.jwt.claim.sub', :sub, true)"), {'sub': str(owner)})
        db.execute(text("SELECT set_config('request.jwt.claims', :claims, true)"),
                   {'claims': '{"sub":"' + str(owner) + '","role":"authenticated"}'})
        assert db.execute(text('UPDATE profiles SET active_resume_id = :resume WHERE id = :owner'),
                          {'resume': own_old, 'owner': owner}).rowcount == 1
        with db.begin_nested() as savepoint:
            with pytest.raises(IntegrityError) as denied:
                db.execute(text('UPDATE profiles SET active_resume_id = :resume WHERE id = :owner'),
                           {'resume': foreign, 'owner': owner})
            assert denied.value.orig.sqlstate == '23503'
            savepoint.rollback()
        assert db.execute(text('UPDATE profiles SET active_resume_id = :resume WHERE id = :owner'),
                          {'resume': foreign, 'owner': other}).rowcount == 0


def test_delete_active_resume_clears_choice_and_falls_back(selection_rows, database):
    from types import SimpleNamespace
    from libraries.resume_pdf_storage import resume_pdf_storage

    http, owner, _, own_old, own_new, _ = selection_rows
    deleted = []
    main.app.dependency_overrides[resume_pdf_storage] = lambda: SimpleNamespace(
        delete_pdf=lambda user, resume: deleted.append((user, resume)))
    assert http.put(f'/api/resumes/{own_old}/active').status_code == 204
    assert http.delete(f'/api/resumes/{own_old}').status_code == 204
    assert deleted == [(owner, own_old)]
    with database.connect() as db:
        row = db.execute(text('SELECT id, active_resume_id FROM profiles WHERE id = :id'), {'id': owner}).one()
        assert row.id == owner and row.active_resume_id is None
    assert http.get('/api/resumes').json()['active_resume_id'] == str(own_new)
    assert http.put(f'/api/resumes/{own_new}/active').status_code == 204
    assert http.delete(f'/api/resumes/{own_new}').status_code == 204
    assert http.get('/api/resumes').json() == {'items': [], 'active_resume_id': None}


def test_failed_storage_delete_keeps_active_resume(selection_rows, database):
    from types import SimpleNamespace
    from libraries.resume_pdf_storage import StorageDeletionError, resume_pdf_storage

    http, owner, _, own_old, _, _ = selection_rows
    def fail(*args):
        raise StorageDeletionError(status_code=503)
    main.app.dependency_overrides[resume_pdf_storage] = lambda: SimpleNamespace(delete_pdf=fail)
    assert http.put(f'/api/resumes/{own_old}/active').status_code == 204
    assert http.delete(f'/api/resumes/{own_old}').status_code == 503
    with database.connect() as db:
        assert db.scalar(text('SELECT active_resume_id FROM profiles WHERE id = :id'), {'id': owner}) == own_old
        assert db.scalar(text('SELECT count(*) FROM resumes WHERE id = :id'), {'id': own_old}) == 1


def test_active_resume_migration_preserves_existing_data(database):
    from pathlib import Path
    migration = Path(__file__).resolve().parents[2] / 'supabase/migrations/20261127000000_active_resume.sql'
    owner, resume = uuid4(), uuid4()
    with database.connect() as db:
        transaction = db.begin()
        try:
            db.execute(text('ALTER TABLE profiles DROP CONSTRAINT profiles_active_resume_fkey'))
            db.execute(text('ALTER TABLE profiles DROP COLUMN active_resume_id'))
            db.execute(text('ALTER TABLE resumes DROP CONSTRAINT resumes_user_id_id_key'))
            db.execute(text("INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES (:id, :email, '{}')"),
                       {'id': owner, 'email': f'{owner}@example.test'})
            db.execute(text("INSERT INTO resumes (id, user_id, raw_text) VALUES (:id, :user, 'Existing resume')"),
                       {'id': resume, 'user': owner})
            for statement in migration.read_text().split(';'):
                if statement.strip():
                    db.execute(text(statement))
            assert db.scalar(text('SELECT active_resume_id FROM profiles WHERE id = :id'), {'id': owner}) is None
            assert db.scalar(text('SELECT raw_text FROM resumes WHERE id = :id'), {'id': resume}) == 'Existing resume'
            db.execute(text('UPDATE profiles SET active_resume_id = :resume WHERE id = :owner'), {'resume': resume, 'owner': owner})
            db.execute(text('DELETE FROM resumes WHERE id = :id'), {'id': resume})
            assert db.scalar(text('SELECT active_resume_id FROM profiles WHERE id = :id'), {'id': owner}) is None
        finally:
            transaction.rollback()


@pytest.fixture
def resume_pdf():
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((72, 72), "Test User\nTECHNICAL SKILLS\nLanguages: Python, SQL")
        return document.tobytes()


def test_upload_stores_resume_sections_skills_and_vector(client, database, resume_pdf):
    http, profile_id = client
    assert http.get("/api/resumes").json() == {"items": [], "active_resume_id": None}
    response = http.post("/api/resumes/upload", files={"file": ("resume.pdf", resume_pdf, "application/pdf")})
    assert response.status_code == 200
    resume_id = response.json()["resume_id"]
    assert http.get("/api/resumes").json()["items"][0]["resume_id"] == resume_id
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM resume_sections WHERE resume_id = :id"), {"id": resume_id}) > 0
        assert connection.scalar(text("SELECT count(*) FROM resume_skills WHERE resume_id = :id"), {"id": resume_id}) == 2
        row = connection.execute(text("""
            SELECT e.content_hash, extensions.vector_dims(e.embedding) AS dimensions
            FROM embeddings e JOIN resumes r ON r.id = e.resume_id
            WHERE r.id = :id AND r.user_id = :user_id
        """), {"id": resume_id, "user_id": profile_id}).one()
        assert row.dimensions == 1024
        assert len(row.content_hash) == 64


def test_embedding_failure_rolls_back_upload_and_allows_retry(
    client, database, monkeypatch, resume_pdf
):
    http, profile_id = client

    def unavailable(value):
        raise VoyageEmbeddingError("Provider unavailable")

    monkeypatch.setattr(voyage_client, "embed_resume", unavailable)
    response = http.post("/api/resumes/upload", files={"file": ("resume.pdf", resume_pdf, "application/pdf")})
    assert response.status_code == 503
    assert http.get("/api/resumes").json() == {"items": [], "active_resume_id": None}
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM resumes WHERE user_id = :id"), {"id": profile_id}) == 0

    monkeypatch.setattr(voyage_client, "embed_resume", lambda value: [0.1] * 1024)
    response = http.post(
        "/api/resumes/upload",
        files={"file": ("resume.pdf", resume_pdf, "application/pdf")},
    )
    assert response.status_code == 200
    assert len(http.get("/api/resumes").json()["items"]) == 1


@pytest.fixture
def matching_jobs(database):
    from libraries.embeddings.text_builder import content_hash, job_text
    from models.embedding import Embedding
    from models.job import Job

    ids = []
    try:
        with Session(database) as session:
            for title, active, model in [
                ("Python SQL developer", True, settings.voyage_model),
                ("Closed Python role", False, settings.voyage_model),
                ("Different model", True, "incompatible-model"),
            ]:
                job = Job(
                    title=title, description="Python SQL", source_id=1,
                    user_id=None, is_active=active,
                )
                session.add(job)
                session.flush()
                ids.append(job.id)
                session.add(Embedding(
                    job_id=job.id, model=model, embedding=[0.1] * 1024,
                    content_hash=content_hash(job_text(job), model, "document"),
                ))
            session.commit()
        yield ids
    finally:
        with database.begin() as connection:
            for job_id in ids:
                connection.execute(text("DELETE FROM jobs WHERE id = :id"), {"id": job_id})


def test_recommendations_and_clicked_match_use_database_vectors(
    client, database, matching_jobs, resume_pdf
):
    http, profile_id = client
    response = http.post(
        "/api/resumes/upload", files={"file": ("resume.pdf", resume_pdf, "application/pdf")}
    )
    resume_id = response.json()["resume_id"]
    base = f"/api/resumes/{resume_id}"
    response = http.get(f"{base}/recommendations")
    assert response.status_code == 200
    assert [item["job_id"] for item in response.json()["items"]] == [str(matching_jobs[0])]
    result = response.json()["items"][0]
    assert result["cosine_similarity"] == pytest.approx(1, abs=1e-5)
    assert result["semantic_score"] == 100
    with database.connect() as connection:
        assert connection.scalar(text(
            "SELECT count(*) FROM match_results WHERE resume_id = :id"
        ), {"id": resume_id}) == 0  # GET is read-only.

    response = http.post(f"{base}/matches/{matching_jobs[0]}")
    assert response.status_code == 200
    assert response.json()["match_id"]
    with database.connect() as connection:
        row = connection.execute(text("""
            SELECT user_id, overall_score, recommendations
            FROM match_results WHERE id = :id
        """), {"id": response.json()["match_id"]}).one()
        assert row.user_id == profile_id
        assert row.overall_score == pytest.approx(result["overall_score"])
        assert row.recommendations["cosine_similarity"] == pytest.approx(1, abs=1e-5)
    assert http.post(f"{base}/matches/{matching_jobs[1]}").status_code == 404
    assert http.post(f"{base}/matches/{matching_jobs[2]}").status_code == 409
    assert http.post(f"{base}/recommendations").json()["items"][0]["match_id"]

    # A caller cannot access another user's resume even with a known UUID.
    main.app.dependency_overrides[get_current_profile_id] = uuid4
    assert http.get(f"{base}/recommendations").status_code == 404


def test_saved_jobs_and_manual_analysis_are_account_scoped(client, database, resume_pdf, monkeypatch):
    http, user_id = client
    job_id, resume_id = uuid4(), uuid4()
    with database.begin() as connection:
        connection.execute(text("""
            INSERT INTO jobs (id, title, description)
            VALUES (:id, 'Integration posting', 'A shared posting')
        """), {"id": job_id})

    monkeypatch.setattr(voyage_client, "embed_job", lambda value, *, model=None: [0.1] * 1024)
    uploaded = http.post("/api/resumes/upload", files={"file": ("resume.pdf", resume_pdf, "application/pdf")})
    assert uploaded.status_code == 200, uploaded.text
    resume_id = uploaded.json()["resume_id"]
    with database.connect() as connection:
        assert connection.scalar(text("""
            SELECT count(*) FROM embeddings
            WHERE resume_id = :resume_id AND model = :model
              AND content_hash IS NOT NULL
        """), {"resume_id": resume_id, "model": settings.voyage_model}) == 1

    try:
        saved_url = f"/api/jobs/saved/{job_id}"
        assert http.put(saved_url).status_code == 204
        assert http.put(saved_url).status_code == 204
        assert [job["id"] for job in http.get("/api/jobs/saved").json()] == [str(job_id)]

        analyze_url = f"/api/resumes/{resume_id}/analyses"
        payload = {
            "title": "Manual posting",
            "description": "Build and maintain Python3 services using FastAPI and Postgres. "
                           "Collaborate with engineers to review code and ship improvements.",
        }
        response = http.post(analyze_url, json=payload)
        assert response.status_code == 201, response.text
        analysis_id = response.json()
        detail_url = f"/api/analyses/{analysis_id}"
        detail = http.get(detail_url).json()
        assert detail["title"] == payload["title"]
        assert detail["filename"] == "resume.pdf"
        assert detail["matched_keywords"] == ["python"]
        assert detail["missing_keywords"] == ["fastapi", "postgresql"]
        assert detail["keyword_score"] == 33.33
        python_evidence = next(item for item in detail["keyword_evidence"] if item["keyword"] == "python")
        assert "Python3" in python_evidence["posting_excerpt"]
        assert "Python" in python_evidence["resume_excerpt"]
        assert detail["semantic_score"] == 100
        assert detail["overall_score"] == pytest.approx(
            0.4 * detail["keyword_score"] + 0.3 * detail["tfidf_score"]
            + 0.3 * detail["semantic_score"], abs=0.01
        )
        with database.connect() as connection:
            saved = connection.execute(text("SELECT job_id, recommendations FROM match_results WHERE id=:id"), {"id": analysis_id}).one()
            assert saved.recommendations["scoring_version"] == "spacy-phrases-v1-keyword40-tfidf30-semantic30-v2"
            assert connection.scalar(text("SELECT user_id FROM jobs WHERE id=:id"), {"id": saved.job_id}) == user_id
        assert [item["id"] for item in http.get("/api/analyses").json()] == [analysis_id]

        main.app.dependency_overrides[get_current_profile_id] = uuid4
        assert http.get("/api/jobs/saved").json() == []
        assert http.delete(saved_url).status_code == 204
        assert http.get("/api/analyses").json() == []
        assert http.get(detail_url).status_code == 404
        assert http.post(analyze_url, json=payload).status_code == 404

        main.app.dependency_overrides[get_current_profile_id] = lambda: user_id
        assert [job["id"] for job in http.get("/api/jobs/saved").json()] == [str(job_id)]
        assert http.delete(saved_url).status_code == 204
        assert http.get("/api/jobs/saved").json() == []
    finally:
        with database.begin() as connection:
            connection.execute(text("DELETE FROM jobs WHERE id = :id"), {"id": job_id})
