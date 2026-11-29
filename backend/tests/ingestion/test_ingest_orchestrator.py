"""Orchestrator tests: no database, no network.

Place in backend/tests/ingestion/.
"""

from types import SimpleNamespace

import pytest
from libraries.jobs.providers.base import BoardNotFound
from services import job_ingestion_service as svc
from services.job_ingestion_service import SeedCompany, ingest


class FakeProvider:
    def __init__(self, name, boards):
        self.name = name
        self._boards = boards  # token -> list[dict] | Exception

    def fetch_jobs(self, token):
        result = self._boards[token]
        if isinstance(result, Exception):
            raise result
        return result


class RecordingSink:
    def __init__(self):
        self.calls = []  # (jobs, complete)

    def __call__(self, jobs, *, complete):
        self.calls.append((jobs, complete))


@pytest.fixture(autouse=True)
def fake_normalize(monkeypatch):
    """Listings with {"bad": True} fail normalization; others become simple objects."""

    def _normalize(ats, raw, token, company_name):
        if raw.get("bad"):
            raise KeyError("missing field")
        return SimpleNamespace(source_job_id=str(raw["id"]), source=ats)

    monkeypatch.setattr(svc, "normalize", _normalize)


def run(boards, seed=None, sink=None):
    sink = sink or RecordingSink()
    seed = seed or [SeedCompany("Acme", "greenhouse", token) for token in boards]
    provider = FakeProvider("greenhouse", boards)
    report = ingest(seed, sink, providers={"greenhouse": provider}, delay=0)
    return report, sink


def test_clean_board_is_complete():
    report, sink = run({"acme": [{"id": 1}, {"id": 2}, {"id": 3}]})

    assert len(sink.calls) == 1
    jobs, complete = sink.calls[0]
    assert len(jobs) == 3
    assert complete is True
    assert report.boards_ok == 1
    assert report.jobs_normalized == 3
    assert report.jobs_skipped == 0


def test_malformed_listing_makes_snapshot_incomplete():
    report, sink = run({"acme": [{"id": 1}, {"id": 2, "bad": True}, {"id": 3}]})

    jobs, complete = sink.calls[0]
    assert [j.source_job_id for j in jobs] == ["1", "3"]
    assert complete is False
    assert report.jobs_skipped == 1
    assert report.jobs_normalized == 2


def test_empty_board_does_not_call_sink():
    report, sink = run({"acme": []})

    assert sink.calls == []  # existing rows must be left untouched
    assert report.boards_ok == 1
    assert report.jobs_normalized == 0


def test_board_where_everything_is_malformed_does_not_call_sink():
    report, sink = run({"acme": [{"id": 1, "bad": True}, {"id": 2, "bad": True}]})

    assert sink.calls == []
    assert report.jobs_skipped == 2
    assert report.boards_ok == 1


def test_non_dict_listing_is_skipped_not_fatal(monkeypatch):
    def _normalize(ats, raw, token, company_name):
        raise TypeError("not a dict")

    monkeypatch.setattr(svc, "normalize", _normalize)

    report, sink = run({"acme": ["garbage", None]})

    assert sink.calls == []
    assert report.jobs_skipped == 2


def test_failed_boards_are_reported_and_do_not_stop_the_run():
    boards = {
        "gone": BoardNotFound("nope"),
        "flaky": RuntimeError("timeout"),
        "ok": [{"id": 1}],
    }
    report, sink = run(boards)

    assert report.failed_boards == ["greenhouse/gone", "greenhouse/flaky"]
    assert report.boards_ok == 1
    assert len(sink.calls) == 1


def test_unknown_ats_is_reported_as_failed():
    seed = [SeedCompany("Acme", "workday", "acme")]
    sink = RecordingSink()

    providers = {"greenhouse": FakeProvider("greenhouse", {})}

    report = ingest(seed, sink, providers=providers, delay=0)

    assert report.failed_boards == ["workday/acme"]
    assert sink.calls == []


def test_real_greenhouse_malformed_titles_and_dates_preserve_valid_siblings(monkeypatch):
    from libraries.jobs.normalizer import normalize
    monkeypatch.setattr(svc, "normalize", normalize)
    good = {"id": 1, "title": "Engineer", "absolute_url": "https://example.test/1"}
    report, sink = run({"acme": [good, {**good, "id": 2, "title": None},
                                 {**good, "id": 3, "first_published": 42},
                                 {**good, "id": 4}]})
    jobs, complete = sink.calls[0]
    assert [job.source_job_id for job in jobs] == ["1", "4"]
    assert not complete and report.jobs_skipped == 2


def test_failed_persistence_does_not_abort_other_boards():
    saved = []
    def sink(jobs, *, complete):
        if jobs[0].source_job_id == "1":
            raise ValueError("bad board write")
        saved.extend(jobs)
    report, _ = run({"bad": [{"id": 1}], "good": [{"id": 2}]}, sink=sink)
    assert report.failed_boards == ["greenhouse/bad"]
    assert [job.source_job_id for job in saved] == ["2"]
