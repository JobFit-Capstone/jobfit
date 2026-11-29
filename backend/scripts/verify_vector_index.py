"""Read-only live HNSW plan, latency, and recall checks for an owner's resumes."""

import argparse
import json
from statistics import median
from time import perf_counter
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from config.settings import settings
from database.session import make_engine, make_session_factory
from models.embedding import Embedding
from models.resume import Resume
from repositories.match_repository import MatchRepository, candidate_statement
from scripts.benchmark_vector_index import indexes_used, recall
from services.recommendation_service import RecommendationService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume-id", type=UUID, required=True)
    args = parser.parse_args()
    engine = make_engine()
    original_mode = settings.recommendation_search_mode
    try:
        with make_session_factory(engine)() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            db.execute(text("SET LOCAL statement_timeout = '60s'"))
            owner = db.scalar(select(Resume.user_id).where(Resume.id == args.resume_id))
            if owner is None:
                parser.exit(1, "Resume not found.\n")
            resume_ids = db.scalars(select(Resume.id).join(Embedding, Embedding.resume_id == Resume.id)
                                    .where(Resume.user_id == owner).order_by(Resume.created_at.desc()).limit(5)).all()
            for number, resume_id in enumerate(resume_ids, 1):
                repository = MatchRepository(db)
                vector = repository.resume_vector(resume_id)
                settings.recommendation_search_mode = "exact"
                tick = perf_counter()
                exact = repository.candidates(vector, 100)
                exact_ms = (perf_counter() - tick) * 1000
                settings.recommendation_search_mode = "hnsw"
                durations = []
                for _ in range(3):
                    tick = perf_counter()
                    ann = repository.candidates(vector, 100)
                    durations.append(round((perf_counter() - tick) * 1000, 2))
                compiled = candidate_statement(vector, 100, approximate=True).compile(
                    engine, compile_kwargs={"literal_binds": True}
                )
                plan = db.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + str(compiled))).scalar_one()[0]
                names = indexes_used(plan["Plan"])
                if "ix_embeddings_job_cosine_hnsw" not in names:
                    parser.exit(1, "Live query did not use the expected HNSW index.\n")
                service = RecommendationService(repository)
                # Compare final ranking with ownership and freshness validation.
                settings.recommendation_search_mode = "exact"
                expected = service.recommend(resume_id, owner, 50)
                settings.recommendation_search_mode = "hnsw"
                tick = perf_counter()
                actual = service.recommend(resume_id, owner, 50)
                recommendation_ms = (perf_counter() - tick) * 1000
                print(json.dumps({
                    "resume_sample": number, "exact_rows": len(exact), "hnsw_rows": len(ann),
                    "candidate_recall": recall([r[0].id for r in exact], [r[0].id for r in ann]),
                    "top12_overlap": recall([r.job_id for r in expected.items[:12]], [r.job_id for r in actual.items[:12]]),
                    "exact_candidate_ms": round(exact_ms, 2), "hnsw_candidate_ms": durations,
                    "hnsw_median_ms": median(durations), "plan_execution_ms": plan["Execution Time"],
                    "indexes_used": names, "recommendation_service_ms": round(recommendation_ms, 2),
                }), flush=True)
            db.rollback()
    except SQLAlchemyError as exc:
        parser.exit(1, f"Live verification failed ({type(exc).__name__}); inspect database logs.\n")
    finally:
        settings.recommendation_search_mode = original_mode
        engine.dispose()


if __name__ == "__main__":
    main()
