from sqlalchemy.engine import make_url

from database.session import _database_url_for_driver


def test_database_errors_hide_resume_parameters():
    import pytest
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import IntegrityError
    from database.session import sync_engine, async_engine

    assert sync_engine.hide_parameters
    assert async_engine.sync_engine.hide_parameters
    engine = create_engine("sqlite://", hide_parameters=sync_engine.hide_parameters)
    resume = "Private Resume pii@example.test 555-123-4567"
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE resumes(raw_text TEXT CHECK(length(raw_text) < 5))"))
        with pytest.raises(IntegrityError) as caught:
            connection.execute(text("INSERT INTO resumes VALUES (:resume)"), {"resume": resume})
    assert resume not in str(caught.value)
    assert "parameters hidden" in str(caught.value)
    engine.dispose()


def test_database_driver_error_body_does_not_reach_server_logs(caplog):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sqlalchemy.exc import SQLAlchemyError, IntegrityError
    from main import database_error_handler

    app = FastAPI()
    app.add_exception_handler(SQLAlchemyError, database_error_handler)
    pii = "Private resume pii@example.test"
    @app.get("/resume")
    def fail():
        raise IntegrityError("INSERT INTO resumes VALUES (?)", {"text": pii}, ValueError(pii))
    response = TestClient(app).get("/resume")
    assert response.status_code == 500
    assert pii not in response.text + caplog.text
    assert "IntegrityError" in caplog.text
    assert all(record.exc_info is None for record in caplog.records)


def test_async_connection_preserves_supabase_ssl_mode_and_password():
    url = make_url(_database_url_for_driver(
        "asyncpg", "postgresql://user:p%40ss@localhost/db?sslmode=require"
    ))
    assert url.drivername == "postgresql+asyncpg"
    assert url.password == "p@ss"
    assert url.query == {"ssl": "require"}


def test_sync_connection_keeps_psycopg_ssl_mode():
    url = make_url(_database_url_for_driver(
        "psycopg", "postgresql://user:pass@localhost/db?sslmode=verify-full"
    ))
    assert url.query == {"sslmode": "verify-full"}
