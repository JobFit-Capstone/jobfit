"""Read-only schema and migration-history check: python -m scripts.check_database."""

from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.session import sync_engine
from main import SCHEMA_CHECK_SQL

MIGRATIONS = Path(__file__).resolve().parents[2] / "supabase" / "migrations"


def main() -> int:
    local = {path.name.split("_", 1)[0] for path in MIGRATIONS.glob("*.sql")}
    try:
        with sync_engine.connect() as connection:
            connection.execute(text("SET TRANSACTION READ ONLY"))
            connection.execute(SCHEMA_CHECK_SQL)
            print("Required backend tables and columns: OK")
            history_exists = connection.scalar(text(
                "SELECT to_regclass('supabase_migrations.schema_migrations')"
            ))
            if not history_exists:
                print("Migration history is missing. Compare the existing schema before baselining it.")
                return 1
            applied = set(connection.scalars(text(
                "SELECT version FROM supabase_migrations.schema_migrations"
            )))
    except SQLAlchemyError:
        # SQL errors can include connection details. Keep credentials out of output.
        print("Database check failed. Check connectivity, permissions, and required migrations.")
        return 1

    pending = sorted(local - applied)
    unknown = sorted(applied - local)
    if pending:
        print("Local versions not recorded as applied: " + ", ".join(pending))
    if unknown:
        print("Recorded versions missing from this checkout: " + ", ".join(unknown))
    if pending or unknown:
        print("Review `supabase migration list` and `supabase db push --dry-run` before making changes.")
        return 1
    print("Migration versions match. This does not verify historical file contents.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
