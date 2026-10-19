"""Orchestrates: seed list -> fetch -> normalize -> hand off to a sink.

The sink is injected so this module never
imports the jobs package and can be tested without a database.
"""

from __future__ import annotations

import csv
import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from app.libraries.jobs.normalizer import normalize
from app.libraries.jobs.providers.ashby import AshbyProvider
from app.libraries.jobs.providers.base import BoardNotFound, JobProvider
from app.libraries.jobs.providers.greenhouse import GreenhouseProvider
from app.libraries.jobs.providers.lever import LeverProvider
from app.libraries.jobs.schemas import NormalizedJob

log = logging.getLogger(__name__)
SEED_PATH = Path(__file__).parents[1] / "libraries" / "jobs" / "seed_companies.csv"

Sink = Callable[[list[NormalizedJob]], object]


@dataclass
class SeedCompany:
    company_name: str
    ats: str
    token: str


@dataclass
class IngestReport:
    boards_ok: int = 0
    jobs_normalized: int = 0
    jobs_skipped: int = 0
    failed_boards: list[str] = field(default_factory=list)


def default_providers() -> dict[str, JobProvider]:
    providers = [GreenhouseProvider(), LeverProvider(), AshbyProvider()]
    return {p.name: p for p in providers}


def load_seed(path: Path = SEED_PATH) -> list[SeedCompany]:
    with path.open(newline="", encoding="utf-8") as f:
        return [
            SeedCompany(r["company_name"], r["ats"], r["token"])
            for r in csv.DictReader(f)
        ]


def ingest(
    seed: list[SeedCompany],
    sink: Sink,
    providers: Mapping[str, JobProvider] | None = None,
    delay: float = 1.0,
) -> IngestReport:
    providers = providers or default_providers()
    report = IngestReport()

    for company in seed:
        label = f"{company.ats}/{company.token}"
        provider = providers.get(company.ats)
        if provider is None:
            log.error("%s: no provider for ats=%r", label, company.ats)
            report.failed_boards.append(label)
            continue

        try:
            raw_jobs = provider.fetch_jobs(company.token)
        except BoardNotFound:
            log.warning("%s: not found (bad token or moved ATS)", label)
            report.failed_boards.append(label)
            continue
        except Exception:  # network/HTTP errors: one bad board shouldn't stop the run
            log.exception("%s: fetch failed", label)
            report.failed_boards.append(label)
            continue

        jobs: list[NormalizedJob] = []
        for raw in raw_jobs:
            try:
                jobs.append(
                    normalize(company.ats, raw, company.token, company.company_name)
                )
            except (KeyError, TypeError, ValidationError):
                log.warning("%s: skipping malformed job %r", label, raw.get("id"))
                report.jobs_skipped += 1

        if jobs:
            sink(jobs)
        report.boards_ok += 1
        report.jobs_normalized += len(jobs)
        log.info("%s: %d jobs", label, len(jobs))
        time.sleep(delay)  # be polite between companies

    return report
