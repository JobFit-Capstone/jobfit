"""Repository tests against a real Postgres (e.g. local Supabase) that already
has the migrations applied. Every test runs inside a transaction that is rolled
back, so nothing persists.

Place in backend/tests/jobs/ and run with:

    TEST_DATABASE_URL=postgresql+psycopg://... pytest tests/jobs/test_job_repository.py

Skipped automatically when TEST_DATABASE_URL is not set. Never point this at a
database you care about.
"""

import os
import uuid

import pytest
from libraries.jobs.normalizer import normalize
from models.job import Company, Job
from repositories.job_repository import get_job, list_jobs, upsert_jobs
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"
)


@pytest.fixture
def session():
    engine = create_engine(TEST_DATABASE_URL)
    connection = engine.connect()
    outer = connection.begin()
    sess = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield sess
    finally:
        sess.close()
        outer.rollback()
        connection.close()
        engine.dispose()


def make_job(
    source_job_id,
    *,
    token="acme",
    company="Acme",
    title="Backend Engineer",
    content="<p>Build APIs</p>",
    is_remote=False,
):
    """A real NormalizedJob, built from a Greenhouse-shaped payload."""
    return normalize(
        "greenhouse",
        {
            "id": source_job_id,
            "title": title,
            "absolute_url": f"https://boards.greenhouse.io/{token}/jobs/{source_job_id}",
            "location": {
                "name": "Remote - United States" if is_remote else "Pasadena, CA"
            },
            "departments": [{"name": "Engineering"}],
            "content": content,
            "first_published": "2026-10-01T09:30:00Z",
            "updated_at": "2026-10-02T09:30:00Z",
        },
        token=token,
        company_name=company,
    )


def active_ids(session, slug="acme"):
    rows = session.scalars(select(Job).where(Job.is_active.is_(True))).all()
    return {r.source_job_id for r in rows if r.company.board_token == slug}


def test_complete_snapshot_deactivates_missing_jobs(session):
    upsert_jobs(session, [make_job("1"), make_job("2"), make_job("3")])

    result = upsert_jobs(session, [make_job("1"), make_job("2")])

    assert result.deactivated == 1
    assert active_ids(session) == {"1", "2"}


def test_partial_snapshot_keeps_omitted_jobs_active(session):
    upsert_jobs(session, [make_job("1"), make_job("2"), make_job("3")])

    result = upsert_jobs(
        session, [make_job("1"), make_job("2")], deactivate_missing=False
    )

    assert result.deactivated == 0
    assert active_ids(session) == {"1", "2", "3"}


def test_deactivation_is_scoped_to_its_own_board(session):
    upsert_jobs(session, [make_job("1"), make_job("2")], deactivate_missing=True)
    upsert_jobs(
        session,
        [make_job("10", token="globex", company="Globex")],
    )

    # Re-sync Acme with only one job; Globex must be untouched.
    upsert_jobs(session, [make_job("1")])

    assert active_ids(session, "acme") == {"1"}
    assert active_ids(session, "globex") == {"10"}


def test_duplicate_source_job_id_in_one_batch_does_not_raise(session):
    result = upsert_jobs(
        session,
        [make_job("1", title="First"), make_job("1", title="Second")],
    )

    rows = session.scalars(
        select(Job).join(Job.company).where(Company.board_token == "acme")
    ).all()
    assert len(rows) == 1
    assert rows[0].title == "Second"
    assert result.created == 1


def test_reactivation_and_content_change_are_tracked(session):
    upsert_jobs(session, [make_job("1"), make_job("2")])
    upsert_jobs(session, [make_job("1")])  # deactivates "2"

    result = upsert_jobs(
        session, [make_job("1"), make_job("2", content="<p>Changed text</p>")]
    )

    assert result.reactivated == 1
    assert result.content_changed == 1
    assert active_ids(session) == {"1", "2"}


def test_list_jobs_hides_inactive_jobs(session):
    upsert_jobs(session, [make_job("1"), make_job("2")])
    upsert_jobs(session, [make_job("1")])

    rows, total = list_jobs(session, company="Acme")

    assert total == 1
    assert [r.source_job_id for r in rows] == ["1"]


def test_list_jobs_search_treats_wildcards_literally(session):
    upsert_jobs(
        session,
        [
            make_job("1", title="100% Remote Engineer"),
            make_job("2", title="Backend Engineer"),
            make_job("3", title="a_b Engineer"),
        ],
    )

    rows, total = list_jobs(session, q="100%")
    assert [r.source_job_id for r in rows] == ["1"]
    assert total == 1

    rows, _ = list_jobs(session, q="a_b")
    assert [r.source_job_id for r in rows] == ["3"]


def test_list_jobs_filters_company_and_remote(session):
    upsert_jobs(
        session,
        [
            make_job("1", is_remote=True),
            make_job("2", is_remote=False),
            make_job("10", token="globex", company="Globex", is_remote=True),
        ],
    )

    rows, _ = list_jobs(session, company="acme", remote=True)

    assert [r.source_job_id for r in rows] == ["1"]


def test_get_job_active_only_flag(session):
    upsert_jobs(session, [make_job("1"), make_job("2")])
    upsert_jobs(session, [make_job("1")])  # "2" becomes inactive
    inactive = session.scalar(select(Job).where(Job.source_job_id == "2"))

    assert get_job(session, inactive.id) is None
    assert get_job(session, inactive.id, active_only=False).id == inactive.id
    assert get_job(session, uuid.uuid4()) is None
