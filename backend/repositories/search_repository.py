"""Persistence for normalized search-query cache and provider quota usage."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_query(db: Session, key: str) -> dict[str, Any] | None:
    row = db.execute(
        text("select * from search_queries where query_key = :key"), {"key": key}
    ).mappings().first()
    return dict(row) if row else None


def claim_query(
    db: Session, key: str, params_json: str, lease_seconds: int = 60
) -> bool:
    row = db.execute(
        text("""
            insert into search_queries (query_key, params, status, claimed_at)
            values (:key, cast(:params as jsonb), 'fetching', now())
            on conflict (query_key) do update
               set status = 'fetching', claimed_at = now(), params = excluded.params
             where (search_queries.status <> 'fetching'
                    or search_queries.claimed_at < now() - make_interval(secs => :lease))
               and (search_queries.retry_after is null
                    or search_queries.retry_after <= now())
            returning query_key
            """),
        {"key": key, "params": params_json, "lease": float(lease_seconds)},
    ).first()
    return row is not None


def release_query(
    db: Session, key: str, status: str, retry_seconds: int | None = None
) -> None:
    db.execute(
        text("""
            update search_queries
               set status = :status,
                   retry_after = case when cast(:retry as int) is null then null
                       else now() + make_interval(secs => cast(:retry as int)) end
             where query_key = :key
            """),
        {"key": key, "status": status, "retry": retry_seconds},
    )


def finish_query(db: Session, key: str, job_ids: list[Any]) -> None:
    db.execute(
        text("delete from search_query_results where query_key = :key"),
        {"key": key},
    )
    if job_ids:
        db.execute(
            text("""
                insert into search_query_results (query_key, job_id, rank)
                values (:key, :job_id, :rank)
                """),
            [
                {"key": key, "job_id": job_id, "rank": rank}
                for rank, job_id in enumerate(job_ids)
            ],
        )
    db.execute(
        text("""
            update search_queries
               set status = 'ok', last_fetched_at = now(), retry_after = null,
                   result_count = :count
             where query_key = :key
            """),
        {"key": key, "count": len(job_ids)},
    )


def reserve_quota(db: Session, provider: str, monthly_cap: int) -> bool:
    """Atomically reserve one request; failed calls count conservatively."""
    row = db.execute(
        text("""
            insert into api_usage (month, provider, request_count)
            values (date_trunc('month', now() at time zone 'utc')::date, :provider, 1)
            on conflict (month, provider) do update
               set request_count = api_usage.request_count + 1
             where api_usage.request_count < :cap
            returning request_count
            """),
        {"provider": provider, "cap": monthly_cap},
    ).first()
    return row is not None
