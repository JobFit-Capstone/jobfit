"""Orchestrates: seed list -> fetch -> normalize -> hand off to a sink.

The sink is injected so this module never
imports the jobs package and can be tested without a database.

The sink is called as ``sink(jobs, complete=bool)``. ``complete`` is True only
when every fetched listing for the board normalized cleanly, meaning the batch
is a trustworthy full snapshot and jobs missing from it may be deactivated.
"""

import csv
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from libraries.jobs.normalizer import normalize
from libraries.jobs.providers.ashby import AshbyProvider
from libraries.jobs.providers.base import BoardNotFound, JobProvider
from libraries.jobs.providers.greenhouse import GreenhouseProvider
from libraries.jobs.providers.lever import LeverProvider
from libraries.jobs.schemas import NormalizedJob

log = logging.getLogger(__name__)
SEED_PATH = Path(__file__).parents[1] / "libraries" / "jobs" / "seed_companies.csv"


class Sink(Protocol):
    def __call__(self, jobs: list[NormalizedJob], *, complete: bool) -> object: ...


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
        except Exception as exc:  # network/HTTP errors: one bad board shouldn't stop the run
            log.warning("%s: fetch failed type=%s", label, type(exc).__name__)
            report.failed_boards.append(label)
            continue

        jobs: list[NormalizedJob] = []
        skipped = 0
        for raw in raw_jobs:
            try:
                jobs.append(
                    normalize(company.ats, raw, company.token, company.company_name)
                )
            except (KeyError, AttributeError, TypeError, ValueError, OverflowError, OSError):
                raw_id = raw.get("id") if isinstance(raw, dict) else None
                log.warning("%s: skipping malformed job %r", label, raw_id)
                skipped += 1

        report.jobs_skipped += skipped

        if not raw_jobs:
            # An empty 200 is ambiguous (board really emptied vs. provider
            # glitch). Leave existing rows alone rather than wiping the board.
            log.warning("%s: empty board, leaving existing jobs untouched", label)
        elif jobs:
            # Partial snapshots (some listings failed to normalize) must not
            # deactivate the jobs that were merely omitted.
            try:
                sink(jobs, complete=(skipped == 0))
            except Exception as exc:
                log.warning("%s: persistence failed type=%s", label, type(exc).__name__)
                report.failed_boards.append(label)
                continue

        report.boards_ok += 1
        report.jobs_normalized += len(jobs)
        log.info("%s: %d jobs (%d skipped)", label, len(jobs), skipped)
        time.sleep(delay)  # be polite between companies

    return report
