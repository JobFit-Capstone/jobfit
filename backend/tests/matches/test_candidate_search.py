from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from config.settings import settings
from repositories.match_repository import MatchRepository, candidate_statement


def test_hnsw_uses_transaction_local_settings(monkeypatch):
    monkeypatch.setattr(settings, "recommendation_search_mode", "hnsw")
    db = MagicMock()
    expected = [object(), object()]
    db.execute.return_value.all.return_value = expected
    result = MatchRepository(db).candidates(SimpleNamespace(embedding=[1, 0], model="test"), 2)
    assert result == expected
    assert db.execute.call_count == 2
    configuration = db.execute.call_args_list[0]
    assert configuration.args[1] == {"ef_search": "400"}
    assert "'strict_order', true" in str(configuration.args[0])
    assert "'hnsw.ef_search', :ef_search, true" in str(configuration.args[0])


def test_underfilled_hnsw_retries_exact(monkeypatch):
    monkeypatch.setattr(settings, "recommendation_search_mode", "hnsw")
    db = MagicMock()
    approximate, exact = MagicMock(), MagicMock()
    approximate.all.return_value = ["one"]
    exact.all.return_value = ["one", "two"]
    db.execute.side_effect = [MagicMock(), approximate, exact]
    result = MatchRepository(db).candidates(SimpleNamespace(embedding=[1, 0], model="test"), 2)
    assert result == ["one", "two"]
    assert "+ 0" in str(db.execute.call_args_list[-1].args[0])


def test_exact_mode_and_selected_jobs_do_not_use_ann(monkeypatch):
    vector = SimpleNamespace(embedding=[1, 0], model="test")
    for mode, job_id in (("exact", None), ("hnsw", uuid4())):
        monkeypatch.setattr(settings, "recommendation_search_mode", mode)
        db = MagicMock()
        MatchRepository(db).candidates(vector, 1, job_id)
        db.execute.assert_called_once()
        assert "+ 0" in str(db.execute.call_args.args[0])


def test_reference_query_stays_exact_even_after_index_creation():
    vector = SimpleNamespace(embedding=[1, 0], model="test")
    assert "+ 0" in str(candidate_statement(vector, 100))
    assert "+ 0" not in str(candidate_statement(vector, 100, approximate=True))
