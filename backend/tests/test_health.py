from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, ProgrammingError

import main


@pytest.fixture
def database(monkeypatch):
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    monkeypatch.setattr(main, "sync_engine", engine)
    return engine, connection


def test_health_checks_connection_and_schema(database):
    _, connection = database

    response = TestClient(main.app).get('/health')

    assert response.status_code == 200
    assert response.json() == {'status': 'healthy', 'database': 'ok', 'schema': 'ok'}
    statements = [str(call.args[0]) for call in connection.execute.call_args_list]
    assert statements[0] == 'SELECT 1'
    assert 'public.search_queries' in statements[1]
    assert 'search_tsv' in statements[1]
    assert 'content_hash' in statements[1]


@pytest.mark.parametrize('failure_at', ['connect', 'ping'])
def test_health_returns_503_when_database_is_unavailable(database, failure_at):
    engine, connection = database
    error = OperationalError(None, None, Exception('private connection details'))
    if failure_at == 'connect':
        engine.connect.side_effect = error
    else:
        connection.execute.side_effect = error

    response = TestClient(main.app).get('/health')

    assert response.status_code == 503
    assert response.json()['database'] == 'unavailable'
    assert response.json()['schema'] == 'not_checked'
    assert 'private connection details' not in response.text


@pytest.mark.parametrize('error_message', [
    'relation "search_queries" does not exist',
    'column "search_tsv" does not exist',
])
def test_health_returns_503_when_schema_is_incomplete(database, error_message):
    _, connection = database
    connection.execute.side_effect = [None, ProgrammingError(None, None, Exception(error_message))]

    response = TestClient(main.app).get('/health')

    assert response.status_code == 503
    assert response.json()['status'] == 'unhealthy'
    assert response.json()['database'] == 'ok'
    assert response.json()['schema'] == 'unavailable'
    assert 'migrations' in response.json()['message']
    assert error_message not in response.text
