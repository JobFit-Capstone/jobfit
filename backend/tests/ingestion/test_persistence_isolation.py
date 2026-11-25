from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from libraries.jobs.schemas import NormalizedJob
from libraries.jobs.search_params import normalize_params
from repositories import job_repository
from services import job_search_service


def test_board_persistence_keeps_siblings_and_does_not_deactivate_partial_snapshot(monkeypatch):
    jobs = [NormalizedJob(source="greenhouse", source_job_id=str(i), company_slug="test",
                          company_name="Test", title="Engineer", apply_url="https://example.test")
            for i in range(3)]
    saved = []
    def upsert(db, listing):
        if listing["external_id"] == "1":
            raise ValueError("invalid URL")
        saved.append(listing["external_id"])
        return SimpleNamespace(created=True, content_changed=True, reactivated=False, job_id=uuid4())
    monkeypatch.setattr(job_repository, "upsert_listing", upsert)
    deactivate = MagicMock()
    monkeypatch.setattr(job_repository, "deactivate_missing_listings", deactivate)
    db = MagicMock()
    result = job_repository.upsert_jobs(db, jobs)
    assert saved == ["0", "2"]
    assert (result.created, result.skipped) == (2, 1)
    assert db.begin_nested.call_count == 3
    deactivate.assert_not_called()


def test_live_search_bad_listing_does_not_roll_back_valid_siblings(monkeypatch):
    service = job_search_service
    for name in ("claim_query", "reserve_quota"):
        monkeypatch.setattr(service.cache, name, lambda *args: True)
    finish = MagicMock()
    monkeypatch.setattr(service.cache, "finish_query", finish)
    ids = [uuid4(), uuid4()]
    def upsert(db, listing):
        if listing["bad"]:
            raise ValueError("bad description")
        return SimpleNamespace(job_id=ids[listing["index"]])
    monkeypatch.setattr(service, "upsert_listing", upsert)
    monkeypatch.setattr("services.job_embedding_service.embed_job_postings", lambda *args: 0)
    db = MagicMock()
    listings = [{"bad": False, "index": 0}, {"bad": True}, {"bad": False, "index": 1}]
    status = service._fetch_and_store(db, normalize_params(query="python"), "key", lambda params: listings)
    assert status == "fetched"
    assert finish.call_args.args[2] == ids
    assert db.begin_nested.call_count == 3
    db.rollback.assert_not_called()
