from sqlalchemy.engine import make_url

from database.session import _database_url_for_driver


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
