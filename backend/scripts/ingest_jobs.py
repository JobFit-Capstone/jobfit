"""Fetch jobs and persist them to Postgres (or optionally export JSONL).

    python -m scripts.ingest_jobs
    python -m scripts.ingest_jobs --only ashby --limit 2
    python -m scripts.ingest_jobs --out jobs.jsonl  # export instead of saving
"""

import argparse
import logging
from pathlib import Path

from services.job_service import SeedCompany, ingest, load_seed, upsert_jobs


def make_jsonl_sink(path: Path):
    def sink(jobs, *, complete: bool = True):
        with path.open("a", encoding="utf-8") as f:
            for job in jobs:
                f.write(job.model_dump_json() + "\n")

    return sink


def make_database_sink(session_factory):
    """Commit each successfully fetched company board as one transaction."""
    def sink(jobs, *, complete: bool = True):
        with session_factory.begin() as session:
            result = upsert_jobs(session, jobs, deactivate_missing=complete)
            if result.needs_embedding:
                from libraries.embeddings.voyage_client import VoyageEmbeddingError
                from services.job_embedding_service import embed_job_postings

                try:
                    embedded = embed_job_postings(session, result.needs_embedding)
                    logging.info("database: embedded=%d jobs", embedded)
                except VoyageEmbeddingError:
                    # Keep successfully ingested listings if Voyage is unavailable.
                    logging.exception("job embeddings skipped after provider failure")
        logging.info(
            "database: created=%d changed=%d unchanged=%d deactivated=%d",
            result.created,
            result.content_changed,
            result.unchanged,
            result.deactivated,
        )

    return sink


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["greenhouse", "lever", "ashby"])
    parser.add_argument("--limit", type=int, help="max companies")
    parser.add_argument(
        "--out", type=Path, help="write normalized JSONL instead of saving to Postgres"
    )
    parser.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    seed: list[SeedCompany] = [
        c for c in load_seed() if not args.only or c.ats == args.only
    ]
    if args.limit:
        seed = seed[: args.limit]

    if args.out:
        args.out.write_text("", encoding="utf-8")  # fresh file each run
        report = ingest(seed, sink=make_jsonl_sink(args.out), delay=args.delay)
    else:
        from database.session import make_engine, make_session_factory

        engine = make_engine()
        try:
            report = ingest(
                seed,
                sink=make_database_sink(make_session_factory(engine)),
                delay=args.delay,
            )
        finally:
            engine.dispose()
    print(report)


if __name__ == "__main__":
    main()
