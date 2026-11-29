"""Orchestrate cached local search and an optional live-provider refresh."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging
from typing import Any

from libraries.jobs.providers.search_base import (
    JobSearchProvider,
    SearchFetcher,
    SearchProviderError,
    SearchRateLimited,
)
from libraries.jobs.search_params import SearchParams
from repositories import job_search_repository as jobs
from repositories import search_repository as cache
from repositories.job_listing_repository import upsert_listing
from sqlalchemy.orm import Session
from sqlalchemy.exc import DataError, IntegrityError

log = logging.getLogger(__name__)
FRESH_TTL = timedelta(hours=48)
MONTHLY_CAP = 180  # reserve 20 of the 200 free monthly requests
MIN_LOCAL_HITS = 10
PAGE_SIZE = 20
MAX_CANDIDATES = 100
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


@dataclass
class SearchOutcome:
    jobs: list[dict[str, Any]]
    total: int
    page: int
    from_cache: bool
    cached_at: datetime | None
    live_status: str

    @property
    def quota_exhausted(self) -> bool:
        return self.live_status == "quota_exhausted"


def search_jobs(
    db: Session,
    params: SearchParams,
    *,
    provider: JobSearchProvider,
    live: bool = False,
) -> SearchOutcome:
    key = params.query_key()
    state = cache.get_query(db, key)
    fresh = _is_fresh(state)
    status = "cache_hit" if fresh else "local_only"
    local = jobs.search_local(db, params, MAX_CANDIDATES)
    cached = jobs.get_cached_results(db, key)

    if live and not fresh and len(local) + len(cached) < MIN_LOCAL_HITS:
        if not provider.is_configured:
            status = "provider_unconfigured"
        else:
            status = _fetch_and_store(db, params, key, provider.search)
        if status == "fetched":
            state = cache.get_query(db, key)

    if status == "fetched":
        cached = jobs.get_cached_results(db, key)
    merged = _merge(local, cached)
    start = (params.page - 1) * PAGE_SIZE
    return SearchOutcome(
        jobs=merged[start : start + PAGE_SIZE],
        total=len(merged),
        page=params.page,
        from_cache=fresh or bool(cached),
        cached_at=state["last_fetched_at"] if state else None,
        live_status=status,
    )


def _is_fresh(state: dict[str, Any] | None) -> bool:
    fetched = state and state.get("last_fetched_at")
    return bool(fetched) and datetime.now(timezone.utc) - fetched < FRESH_TTL


def _fetch_and_store(
    db: Session, params: SearchParams, key: str, fetch: SearchFetcher
) -> str:
    if not cache.claim_query(db, key, params.as_json()):
        db.rollback()
        return "busy"
    db.commit()

    if not cache.reserve_quota(db, "jsearch", MONTHLY_CAP):
        cache.release_query(db, key, "idle")
        db.commit()
        return "quota_exhausted"
    db.commit()

    try:
        listings = []
        for listing in fetch(params):
            try:
                if _matches_filters(listing, params):
                    listings.append(listing)
            except (AttributeError, TypeError, ValueError, OverflowError):
                log.warning("Skipping malformed live-search listing")
    except SearchRateLimited:
        cache.release_query(db, key, "failed", retry_seconds=3600)
        db.commit()
        return "provider_rate_limited"
    except SearchProviderError:
        cache.release_query(db, key, "failed", retry_seconds=900)
        db.commit()
        return "error"
    except Exception:
        cache.release_query(db, key, "failed", retry_seconds=900)
        db.commit()
        raise

    try:
        job_ids: list[Any] = []
        for listing in listings:
            try:
                with db.begin_nested():
                    job_id = upsert_listing(db, listing).job_id
            except (DataError, IntegrityError, KeyError, AttributeError, TypeError, ValueError, OverflowError) as exc:
                log.warning("Skipping live-search listing type=%s", type(exc).__name__)
                continue
            if job_id not in job_ids:
                job_ids.append(job_id)
        if job_ids:
            from libraries.embeddings.voyage_client import VoyageEmbeddingError
            from services.job_embedding_service import embed_job_postings

            try:
                embed_job_postings(db, job_ids)
            except VoyageEmbeddingError:
                # Search results remain useful while vector generation is unavailable.
                log.warning("Could not embed newly fetched job listings")
        cache.finish_query(db, key, job_ids)
        db.commit()
    except Exception:
        db.rollback()
        cache.release_query(db, key, "failed", retry_seconds=300)
        db.commit()
        raise
    return "fetched"


def _matches_filters(listing: dict[str, Any], params: SearchParams) -> bool:
    remote = listing.get("is_remote", listing.get("remote"))
    if params.remote is not None and remote is not params.remote:
        return False
    if params.employment_type:
        employment = "".join(
            char for char in (listing.get("employment_type") or "").casefold()
            if char.isalpha()
        )
        if employment != params.employment_type:
            return False
    if params.location:
        expected = params.location.split(",")[0].casefold()
        actual = (listing.get("location") or "").casefold()
        if expected not in actual:
            return False
    posted_at = listing.get("posted_at")
    if params.date_posted != "all":
        if posted_at is None:
            return False
        if posted_at.tzinfo is None:
            posted_at = posted_at.replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - posted_at
        days = {"today": 1, "3days": 3, "week": 7, "month": 30}[params.date_posted]
        if age > timedelta(days=days):
            return False
    return True


def _merge(
    local: list[dict[str, Any]], cached: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    by_id: dict[Any, dict[str, Any]] = {}
    top_rank = max((row["text_rank"] for row in local), default=0) or 1.0
    for row in local:
        by_id[row["id"]] = {**row, "score": row["text_rank"] / top_rank}

    result_count = max(len(cached), 1)
    for row in cached:
        score = 1 - 0.5 * row["query_rank"] / result_count
        if row["id"] in by_id:
            by_id[row["id"]]["score"] = max(by_id[row["id"]]["score"], score)
        else:
            by_id[row["id"]] = {**row, "score": score}

    return sorted(
        by_id.values(),
        key=lambda row: (row["score"], row["posted_at"] or _EPOCH),
        reverse=True,
    )[:MAX_CANDIDATES]
