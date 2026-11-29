"""Create the live job cosine HNSW index concurrently; verify it is ready.

Run from backend: python -m scripts.create_vector_index
No transaction block: PostgreSQL requires autocommit for concurrent builds.
"""

import argparse
import json
from time import perf_counter

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.session import make_engine

INDEX_SQL = """
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_embeddings_job_cosine_hnsw
ON public.embeddings USING hnsw (embedding extensions.vector_cosine_ops)
WITH (m = 16, ef_construction = 64) WHERE job_id IS NOT NULL
"""
INDEX_STATUS_SQL = text("""
SELECT i.indisvalid, i.indisready, pg_get_indexdef(i.indexrelid) AS definition,
       pg_relation_size(i.indexrelid) AS bytes
FROM pg_index i
WHERE i.indexrelid = to_regclass('public.ix_embeddings_job_cosine_hnsw')
""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Read status without creating an index")
    args = parser.parse_args()
    engine = make_engine()
    started = perf_counter()
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            if args.status:
                progress = connection.execute(text("""
                    SELECT phase, tuples_done, tuples_total, blocks_done, blocks_total
                    FROM pg_stat_progress_create_index WHERE relid = 'public.embeddings'::regclass
                """)).mappings().all()
                status = connection.execute(INDEX_STATUS_SQL).mappings().one_or_none()
                print(json.dumps({"progress": [dict(row) for row in progress],
                                  "index": dict(status) if status else None}), flush=True)
                return
            connection.execute(text("SET lock_timeout = '5s'"))
            connection.execute(text("SET statement_timeout = '300s'"))
            connection.execute(text("SET maintenance_work_mem = '128MB'"))
            existing = connection.execute(INDEX_STATUS_SQL).mappings().one_or_none()
            if existing is not None and not (existing["indisvalid"] and existing["indisready"]):
                parser.exit(1, "An invalid index with this name exists; repair it before retrying.\n")
            print("Creating/verifying the job HNSW index concurrently...", flush=True)
            connection.execute(text(INDEX_SQL))
            status = dict(connection.execute(INDEX_STATUS_SQL).mappings().one())
            if not (status["indisvalid"] and status["indisready"]):
                parser.exit(1, "Index exists but is not valid and ready.\n")
            if "USING hnsw" not in status["definition"] or "vector_cosine_ops" not in status["definition"]:
                parser.exit(1, "Existing index definition does not match the expected cosine HNSW index.\n")
            print(json.dumps({"index": "ix_embeddings_job_cosine_hnsw", **status,
                              "duration_ms": round((perf_counter() - started) * 1000, 2)}), flush=True)
    except SQLAlchemyError as exc:
        # Do not print database credentials or connection strings in errors.
        parser.exit(1, f"Index creation failed ({type(exc).__name__}); inspect database status before retrying.\n")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
