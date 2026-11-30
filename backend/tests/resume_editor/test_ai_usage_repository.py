"""Real PostgreSQL quota isolation/concurrency tests; disposable local DB only."""

from concurrent.futures import ThreadPoolExecutor
import os
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from database.session import make_engine
from repositories.ai_usage_repository import AiUsageRepository

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set")


@pytest.fixture
def quota_database():
    engine = make_engine(TEST_DATABASE_URL)
    users = [uuid4(), uuid4()]
    try:
        with engine.begin() as db:
            for user_id in users:
                db.execute(text("INSERT INTO auth.users (id, email, raw_user_meta_data) VALUES (:id, :email, '{}')"),
                           {"id": user_id, "email": f"{user_id}@example.test"})
        yield engine, users
    finally:
        with engine.begin() as db:
            for user_id in users:
                db.execute(text("DELETE FROM auth.users WHERE id=:id"), {"id": user_id})
        engine.dispose()


def test_quota_is_per_user_and_utc_day_and_committed_before_provider(quota_database):
    engine, (user, other) = quota_database
    with engine.begin() as db:
        db.execute(text("""
            INSERT INTO ai_usage (user_id, usage_day, chat_count)
            VALUES (:user, (now() AT TIME ZONE 'UTC')::date - 1, 100)
        """), {"user": user})
    repository = AiUsageRepository(engine)
    assert repository.reserve_chat(user, 2)
    assert repository.reserve_chat(user, 2)
    assert not repository.reserve_chat(user, 2)
    assert repository.reserve_chat(other, 2)
    # A separate connection sees the reservation even with no provider call.
    with engine.connect() as db:
        assert db.scalar(text("""
            SELECT chat_count FROM ai_usage
            WHERE user_id=:user AND usage_day=(now() AT TIME ZONE 'UTC')::date
        """), {"user": user}) == 2


def test_concurrent_requests_cannot_exceed_daily_limit(quota_database):
    engine, (user, _) = quota_database
    repository = AiUsageRepository(engine)
    with ThreadPoolExecutor(max_workers=8) as workers:
        allowed = list(workers.map(lambda _: repository.reserve_chat(user, 3), range(20)))
    assert sum(allowed) == 3


def test_browser_roles_cannot_reset_their_quota(quota_database):
    engine, (user, _) = quota_database
    assert AiUsageRepository(engine).reserve_chat(user, 1)
    with engine.begin() as db:
        db.execute(text("SET LOCAL ROLE authenticated"))
        db.execute(text("SELECT set_config('request.jwt.claim.sub', :user, true)"), {"user": str(user)})
        with db.begin_nested() as savepoint:
            with pytest.raises(DBAPIError) as denied:
                db.execute(text("DELETE FROM ai_usage WHERE user_id=:user"), {"user": user})
            assert denied.value.orig.sqlstate == '42501'
            savepoint.rollback()


def test_health_rejects_missing_quota_migration(quota_database, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    import main

    engine, _ = quota_database
    with engine.connect() as db:
        transaction = db.begin()
        try:
            db.execute(text("DROP TABLE public.ai_usage"))
            monkeypatch.setattr(main, "sync_engine", SimpleNamespace(connect=lambda: nullcontext(db)))
            response = TestClient(main.app).get('/health')
            assert response.status_code == 503
            assert response.json()['schema'] == 'unavailable'
        finally:
            transaction.rollback()
