"""Read-only timings and EXPLAIN ANALYZE for an existing resume's recommendations.

Run from backend: python -m scripts.profile_recommendations --resume-id UUID
Only plan structure, counts, and performance data are printed, never resume text
or vector values. EXPLAIN ANALYZE executes the SELECT inside a read-only transaction.
"""

import argparse
import cProfile
import json
import logging
import pstats
from math import isclose
from time import perf_counter
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from database.session import make_engine, make_session_factory
from libraries.request_timing import request_id
from models.resume import Resume
from repositories.match_repository import MatchRepository, candidate_statement
from services.recommendation_service import RecommendationService, CANDIDATE_LIMIT


def summarize_plan(plan):
    # Do not print Sort Key / Filter / SQL: those can contain the resume vector.
    allowed = {
        "Node Type", "Relation Name", "Index Name", "Plan Rows", "Plan Width",
        "Actual Rows", "Actual Loops", "Actual Startup Time", "Actual Total Time",
        "Shared Hit Blocks", "Shared Read Blocks", "Temp Read Blocks", "Temp Written Blocks",
        "Sort Method", "Sort Space Used", "Sort Space Type", "Rows Removed by Filter",
    }
    result = {key: value for key, value in plan.items() if key in allowed}
    if "Plans" in plan:
        result["Plans"] = [summarize_plan(child) for child in plan["Plans"]]
    return result


def compare_candidates(db, vector):
    """Verify ordering, similarity, and scores against the original query."""
    # Clear the identity map between projections so this also catches an
    # accidental lazy load of a field missing from the optimized projection.
    original = db.execute(candidate_statement(vector, CANDIDATE_LIMIT, full_payload=True)).all()
    service = RecommendationService(MatchRepository(db))
    resume = service.repository.owned_resume(vector.resume_id, db.scalar(
        select(Resume.user_id).where(Resume.id == vector.resume_id)
    ))
    original_items = [service._score(resume, job, embedding, similarity) for job, embedding, similarity in original]
    expected = [(job.id, float(similarity)) for job, _, similarity in original]
    db.expunge_all()
    optimized = db.execute(candidate_statement(vector, CANDIDATE_LIMIT)).all()
    actual = [(job.id, float(similarity)) for job, _, similarity in optimized]
    if len(expected) != len(actual) or any(
        left[0] != right[0] or not isclose(left[1], right[1], abs_tol=1e-12)
        for left, right in zip(expected, actual)
    ):
        raise RuntimeError("Candidate order or similarity changed")
    optimized_items = [service._score(resume, job, embedding, similarity) for job, embedding, similarity in optimized]
    if original_items != optimized_items:
        raise RuntimeError("Candidate scores changed")
    print(json.dumps({"comparison": "identical candidate order, similarities, and scores", "rows": len(actual)}), flush=True)
    db.expunge_all()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume-id", type=UUID, required=True)
    parser.add_argument("--full-payload", action="store_true", help="Profile the original candidate query for comparison")
    parser.add_argument("--compare", action="store_true", help="Verify optimized candidates and scores match the original")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    engine = make_engine()
    token = request_id.set("cli-profile")
    try:
        with make_session_factory(engine)() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            db.execute(text("SET LOCAL statement_timeout = '60s'"))
            owner = db.scalar(select(Resume.user_id).where(Resume.id == args.resume_id))
            if owner is None:
                parser.exit(1, "Resume not found.\n")
            repository = MatchRepository(db)
            vector = repository.resume_vector(args.resume_id)
            if vector is None:
                parser.exit(1, "Resume has no embedding.\n")
            statement = candidate_statement(vector, CANDIDATE_LIMIT, full_payload=args.full_payload)
            compiled = statement.compile(engine, compile_kwargs={"literal_binds": True})
            plan = db.execute(text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + str(compiled)
            )).scalar_one()[0]
            print(json.dumps({
                "query": "original" if args.full_payload else "optimized",
                "planning_ms": plan.get("Planning Time"),
                "execution_ms": plan.get("Execution Time"),
                "plan": summarize_plan(plan["Plan"]),
            }, indent=2), flush=True)

            started = perf_counter()
            result = db.execute(statement)
            executed = perf_counter()
            rows = result.all()
            fetched = perf_counter()
            print(json.dumps({"candidate_rows": len(rows),
                              "execute_ms": round((executed - started) * 1000, 2),
                              "fetch_and_materialize_ms": round((fetched - executed) * 1000, 2)}), flush=True)

            # A fresh identity map matches a real request instead of reusing these jobs.
            db.expunge_all()
            profiler = cProfile.Profile()
            profiler.enable()
            try:
                RecommendationService(repository).recommend(args.resume_id, owner, 50)
            finally:
                profiler.disable()
            pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(20)
            pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(
                "skills.py|similarity.py|text_builder.py|compensation.py"
            )
            if args.compare:
                compare_candidates(db, vector)
            db.rollback()
    except SQLAlchemyError as exc:
        # SQLAlchemy exception strings can include connection details and vector parameters.
        parser.exit(1, f"Database profiling failed ({type(exc).__name__}); check connectivity and server logs.\n")
    finally:
        request_id.reset(token)
        engine.dispose()


if __name__ == "__main__":
    main()
