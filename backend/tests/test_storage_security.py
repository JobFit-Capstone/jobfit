"""Opt-in policy tests against a disposable migrated Supabase database.

SQL metadata rows stand in for objects; no Storage file bytes are uploaded.
All fixture writes roll back. These tests do not replace Storage HTTP tests.
"""

import os
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.session import make_engine

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set")


@pytest.fixture
def connection():
    engine = make_engine(TEST_DATABASE_URL)
    try:
        with engine.connect() as db:
            transaction = db.begin()
            try:
                yield db
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def test_resume_pdf_bucket_is_private_and_bounded(connection):
    row = connection.execute(text("""
        SELECT public, file_size_limit, allowed_mime_types
        FROM storage.buckets WHERE id = 'resume-pdfs'
    """)).one()
    assert row.public is False
    assert row.file_size_limit == 5 * 1024 * 1024
    assert row.allowed_mime_types == ["application/pdf"]


def test_storage_objects_are_scoped_to_authenticated_account(connection):
    owner, other = uuid4(), uuid4()
    own_resume, other_resume, pending_resume = uuid4(), uuid4(), uuid4()
    own_path, other_path = f"{owner}/{own_resume}.pdf", f"{other}/{other_resume}.pdf"
    for user_id in (owner, other):
        connection.execute(text("""
            INSERT INTO auth.users (id, email, raw_user_meta_data)
            VALUES (:id, :email, '{}')
        """), {"id": user_id, "email": f"{user_id}@example.test"})
    for resume_id, user_id in ((own_resume, owner), (other_resume, other), (pending_resume, owner)):
        connection.execute(text("INSERT INTO resumes (id, user_id, raw_text) VALUES (:id, :user, 'Synthetic resume')"),
                           {"id": resume_id, "user": user_id})
    for path in (own_path, other_path):
        connection.execute(text("""
            INSERT INTO storage.objects (bucket_id, name) VALUES ('resume-pdfs', :path)
        """), {"path": path})

    connection.execute(text("SET LOCAL ROLE authenticated"))
    connection.execute(text("SELECT set_config('request.jwt.claim.sub', :sub, true)"), {"sub": str(owner)})
    connection.execute(text("SELECT set_config('request.jwt.claims', :claims, true)"),
                       {"claims": '{"sub":"' + str(owner) + '","role":"authenticated"}'})
    visible = connection.scalars(text("""
        SELECT name FROM storage.objects
        WHERE bucket_id = 'resume-pdfs' AND name IN (:own_path, :other_path)
    """), {"own_path": own_path, "other_path": other_path}).all()
    assert visible == [own_path]

    # Browser inserts are denied even for a valid owned, surviving resume.
    for path in (f"{owner}/{pending_resume}.pdf", other_path):
        with connection.begin_nested() as savepoint:
            with pytest.raises(DBAPIError) as denied:
                connection.execute(text("""
                    INSERT INTO storage.objects (bucket_id, name) VALUES ('resume-pdfs', :path)
                """), {"path": path})
            assert denied.value.orig.sqlstate == '42501'
            savepoint.rollback()

    # Match the Storage service's delete transaction context for these metadata
    # fixtures. The authenticated role and its RLS policies remain active.
    connection.execute(text("SELECT set_config('storage.allow_delete_query', 'true', true)"))
    deleted = connection.execute(text("""
        DELETE FROM storage.objects WHERE bucket_id = 'resume-pdfs'
          AND name IN (:own_path, :other_path) RETURNING name
    """), {"own_path": own_path, "other_path": other_path}).scalars().all()
    assert deleted == [own_path]
    connection.execute(text("RESET ROLE"))
    assert connection.scalar(text("""
        SELECT count(*) FROM storage.objects WHERE bucket_id = 'resume-pdfs' AND name = :path
    """), {"path": other_path}) == 1


def test_even_privileged_storage_insert_cannot_attach_to_deleted_resume(connection):
    owner, resume_id = uuid4(), uuid4()
    connection.execute(text("INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES (:id, :email, '{}')"),
                       {"id": owner, "email": f"{owner}@example.test"})
    connection.execute(text("INSERT INTO resumes (id, user_id, raw_text) VALUES (:id, :user, 'Synthetic resume')"),
                       {"id": resume_id, "user": owner})
    connection.execute(text("DELETE FROM resumes WHERE id = :id"), {"id": resume_id})
    with connection.begin_nested() as savepoint:
        with pytest.raises(DBAPIError) as denied:
            connection.execute(text("INSERT INTO storage.objects (bucket_id, name) VALUES ('resume-pdfs', :path)"),
                               {"path": f"{owner}/{resume_id}.pdf"})
        assert denied.value.orig.sqlstate == '23503'
        savepoint.rollback()
