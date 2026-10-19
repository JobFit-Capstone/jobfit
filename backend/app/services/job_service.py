"""Application service for job queries and persistence."""

from app.repositories.job_repository import (
    UpsertResult,
    get_job,
    list_jobs,
    upsert_jobs,
)
from app.services.job_ingestion_service import IngestReport, SeedCompany, ingest, load_seed

__all__ = [
    "IngestReport",
    "SeedCompany",
    "UpsertResult",
    "get_job",
    "ingest",
    "list_jobs",
    "load_seed",
    "upsert_jobs",
]
