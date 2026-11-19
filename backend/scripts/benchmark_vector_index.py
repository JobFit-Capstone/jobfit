"""Inspect vector indexes; optionally benchmark HNSW on a transaction-local copy.

python -m scripts.benchmark_vector_index
python -m scripts.benchmark_vector_index --benchmark --resume-id UUID

The benchmark creates only a temporary table/index and always rolls back. It
reads job vectors inside PostgreSQL; vectors and user content are never printed.
It does not create indexes on application tables or switch recommendation search.
"""

import argparse
import json
from pathlib import Path
import re
from statistics import median
from time import perf_counter
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database.session import make_engine
from scripts.profile_recommendations import summarize_plan
from repositories.match_repository import MatchRepository, candidate_statement

events = []


def emit(value):
    events.append(value)
    print(json.dumps(value, default=str), flush=True)


def indexes_used(plan):
    names = [plan["Index Name"]] if "Index Name" in plan else []
    for child in plan.get("Plans", []):
        names.extend(indexes_used(child))
    return names


def recall(expected, actual):
    return len(set(expected) & set(actual)) / len(expected) if expected else 1.0


def inspect(connection):
    extension = connection.execute(text("""
        SELECT e.extversion, n.nspname AS schema
        FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace
        WHERE e.extname = 'vector'
    """)).mappings().one()
    indexes = connection.execute(text("""
        SELECT i.indexname, i.indexdef, x.indisvalid, x.indisready,
               pg_relation_size(x.indexrelid) AS bytes
        FROM pg_indexes i
        JOIN pg_namespace n ON n.nspname = i.schemaname
        JOIN pg_class c ON c.relnamespace = n.oid AND c.relname = i.indexname
        JOIN pg_index x ON x.indexrelid = c.oid
        WHERE i.schemaname = 'public' AND i.tablename = 'embeddings'
        ORDER BY i.indexname
    """)).mappings().all()
    counts = connection.execute(text("""
        SELECT model, count(*) FILTER (WHERE job_id IS NOT NULL) AS job_vectors,
               count(*) FILTER (WHERE resume_id IS NOT NULL) AS resume_vectors
        FROM public.embeddings GROUP BY model ORDER BY model
    """)).mappings().all()
    emit({"pgvector": dict(extension), "indexes": [dict(row) for row in indexes],
          "models": [dict(row) for row in counts]})
    return extension


def benchmark(connection, extension, resume_id, repeats):
    # The schema is database metadata, quoted as an identifier, never user SQL.
    schema = connection.dialect.identifier_preparer.quote_schema(extension["schema"])
    vector_type = f"{schema}.vector"
    distance = f"e.embedding OPERATOR({schema}.<=>) CAST(:vector AS {vector_type})"
    vector = connection.execute(text(f"""
        SELECT model, embedding::text AS value FROM public.embeddings WHERE resume_id = :resume_id
    """), {"resume_id": resume_id}).mappings().one_or_none()
    if vector is None:
        raise ValueError("Resume embedding not found")
    version = tuple(int(part) for part in extension["extversion"].split(".")[:2])
    if version < (0, 8):
        raise ValueError("Benchmark requires pgvector 0.8+ for iterative filtered scans")
    connection.execute(text("SET LOCAL statement_timeout = '180s'"))
    connection.execute(text("SET LOCAL maintenance_work_mem = '128MB'"))
    started = perf_counter()
    connection.execute(text("""
        CREATE TEMP TABLE jobfit_vector_benchmark ON COMMIT DROP AS
        SELECT id, job_id, model, content_hash, embedding
        FROM public.embeddings WHERE job_id IS NOT NULL
    """))
    connection.execute(text("ANALYZE pg_temp.jobfit_vector_benchmark"))
    emit({"phase": "temporary_copy", "duration_ms": round((perf_counter() - started) * 1000, 2)})
    params = {"vector": vector["value"], "model": vector["model"]}
    query = f"""
        SELECT e.job_id, {distance} AS distance
        FROM pg_temp.jobfit_vector_benchmark e
        JOIN public.jobs j ON j.id = e.job_id
        WHERE e.job_id IS NOT NULL AND e.model = :model
          AND j.user_id IS NULL AND j.is_active
          AND (j.expires_at IS NULL OR j.expires_at > now())
        ORDER BY distance{{tie_break}} LIMIT 100
    """

    def run(sql):
        durations = []
        ids = []
        for _ in range(repeats):
            tick = perf_counter()
            ids = [row[0] for row in connection.execute(text(sql), params).all()]
            durations.append(round((perf_counter() - tick) * 1000, 2))
        plan = connection.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql), params).scalar_one()[0]
        return ids, {"wall_ms": durations, "median_ms": median(durations),
                     "server_ms": plan["Execution Time"], "indexes_used": indexes_used(plan["Plan"]),
                     "plan": summarize_plan(plan["Plan"])}

    exact_ids, exact = run(query.format(tie_break=", e.job_id"))
    emit({"phase": "exact_on_temporary_copy", "rows": len(exact_ids), **exact})
    emit({"phase": "building_temporary_hnsw", "m": 16, "ef_construction": 64})
    started = perf_counter()
    connection.execute(text(f"""
        CREATE INDEX jobfit_vector_benchmark_hnsw
        ON jobfit_vector_benchmark USING hnsw (embedding {schema}.vector_cosine_ops)
        WITH (m = 16, ef_construction = 64) WHERE job_id IS NOT NULL
    """))
    connection.execute(text("ANALYZE pg_temp.jobfit_vector_benchmark"))
    emit({"phase": "temporary_hnsw_built", "duration_ms": round((perf_counter() - started) * 1000, 2),
          "index_bytes": connection.scalar(text("SELECT pg_relation_size('pg_temp.jobfit_vector_benchmark_hnsw')"))})
    connection.execute(text("SET LOCAL hnsw.iterative_scan = strict_order"))
    for ef_search in (100, 200, 400, 800):
        connection.execute(text("SELECT set_config('hnsw.ef_search', :value, true)"), {"value": str(ef_search)})
        for tie_break in (", e.job_id", ""):
            ids, measurements = run(query.format(tie_break=tie_break))
            emit({"phase": "hnsw", "ef_search": ef_search,
                  "order": "distance_then_id" if tie_break else "distance_only",
                  "rows": len(ids), "recall_at_100": recall(exact_ids, ids), **measurements})

    # Explain the entire application SELECT, including the post-limit payload
    # joins, against the temporary embeddings copy. No ORM result is printed.
    connection.execute(text("SET LOCAL hnsw.ef_search = 400"))
    with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
        resume_vector = MatchRepository(db).resume_vector(resume_id)
        compiled = candidate_statement(resume_vector, 100, approximate=True).compile(
            connection, compile_kwargs={"literal_binds": True}
        )
        app_sql = re.sub(r"\bembeddings\b", "pg_temp.jobfit_vector_benchmark", str(compiled))
        plan = connection.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + app_sql)).scalar_one()[0]
        emit({"phase": "full_application_query_on_copy", "ef_search": 400,
              "server_ms": plan["Execution Time"], "indexes_used": indexes_used(plan["Plan"]),
              "plan": summarize_plan(plan["Plan"])})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--resume-id", type=UUID)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path, help="Save a JSON investigation report (no user content)")
    args = parser.parse_args()
    if args.benchmark and args.resume_id is None:
        parser.error("--benchmark requires --resume-id")
    if not 1 <= args.repeats <= 10:
        parser.error("--repeats must be between 1 and 10")
    engine = make_engine()
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                if not args.benchmark:
                    connection.execute(text("SET TRANSACTION READ ONLY"))
                connection.execute(text("SET LOCAL statement_timeout = '60s'"))
                extension = inspect(connection)
                if args.benchmark:
                    benchmark(connection, extension, args.resume_id, args.repeats)
            finally:
                transaction.rollback()
                emit({"phase": "rolled_back", "persistent_changes": False})
    except (SQLAlchemyError, ValueError) as exc:
        # Never print SQLAlchemy exception strings, SQL, or bound vector values.
        parser.exit(1, f"Vector investigation failed ({type(exc).__name__}); check connection, privileges, and pgvector version.\n")
    finally:
        engine.dispose()
        if args.output:
            args.output.write_text(json.dumps(events, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
