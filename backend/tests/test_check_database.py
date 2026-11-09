from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import OperationalError

from scripts import check_database


@pytest.fixture
def connection(monkeypatch):
    engine = MagicMock()
    monkeypatch.setattr(check_database, "sync_engine", engine)
    return engine.connect.return_value.__enter__.return_value


def versions():
    return {path.name.split("_", 1)[0] for path in check_database.MIGRATIONS.glob("*.sql")}


def test_database_check_accepts_matching_history(connection):
    connection.scalar.return_value = "supabase_migrations.schema_migrations"
    connection.scalars.return_value = versions()
    assert check_database.main() == 0
    assert str(connection.execute.call_args_list[0].args[0]) == "SET TRANSACTION READ ONLY"


@pytest.mark.parametrize("applied", [set(), {"19990101000000"}])
def test_database_check_reports_history_mismatch(connection, applied):
    connection.scalar.return_value = "supabase_migrations.schema_migrations"
    connection.scalars.return_value = applied
    assert check_database.main() == 1


def test_database_check_rejects_missing_history(connection):
    connection.scalar.return_value = None
    assert check_database.main() == 1


def test_database_check_does_not_print_connection_secrets(connection, capsys):
    connection.execute.side_effect = OperationalError(None, None, Exception("secret-password"))
    assert check_database.main() == 1
    assert "secret-password" not in capsys.readouterr().out
