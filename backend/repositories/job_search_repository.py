"""Read/search canonical jobs and their source links."""

from __future__ import annotations

from typing import Any

from libraries.jobs.search_params import SearchParams
from sqlalchemy import text
from sqlalchemy.orm import Session

DATE_DAYS = {"today": 1, "3days": 3, "week": 7, "month": 30}

_SELECT = """
    select j.id, j.title, c.name as company_name, j.location,
           j.is_remote as remote, j.posted_at, j.apply_url,
           canonical_source.name as source, j.employment_type, j.salary_text,
           case when nullif(btrim(j.salary_text), '') is null then j.description end as pay_description,
           coalesce(links.sources, '{}') as sources,
           coalesce(links.publishers, '{}') as publishers,
           coalesce(links.is_direct, false) as is_direct
"""
_JOINS = """
    join job_sources canonical_source on canonical_source.id = j.source_id
    left join companies c on c.id = j.company_id
    left join lateral (
        select array_agg(distinct source) as sources,
               array_remove(array_agg(distinct publisher), null) as publishers,
               bool_or(is_direct) as is_direct
          from job_source_links
         where job_id = j.id and is_active
           and (expires_at is null or expires_at > now())
    ) links on true
"""
_LIVE = """
    j.user_id is null and j.is_active
    and exists (
        select 1 from job_source_links active_link
         where active_link.job_id = j.id and active_link.is_active
           and (active_link.expires_at is null or active_link.expires_at > now())
    )
"""


def search_local(db: Session, params: SearchParams, limit: int) -> list[dict[str, Any]]:
    where = [
        _LIVE,
        "(j.search_tsv @@ query_terms or strpos(lower(coalesce(c.name, '')), :company_query) > 0)",
    ]
    binds: dict[str, Any] = {
        "query": params.query,
        "company_query": params.query,
        "limit": limit,
    }
    if params.remote is not None:
        where.append("j.is_remote = :remote")
        binds["remote"] = params.remote
    if params.employment_type:
        where.append(
            "regexp_replace(lower(coalesce(j.employment_type, '')), '[^a-z]', '', 'g') = :etype"
        )
        binds["etype"] = params.employment_type
    if params.date_posted != "all":
        where.append("j.posted_at >= now() - make_interval(days => :days)")
        binds["days"] = DATE_DAYS[params.date_posted]
    if params.location:
        where.append("j.location ilike :location")
        binds["location"] = f"%{params.location.split(',')[0]}%"

    stmt = text(f"""
        {_SELECT}, ts_rank_cd(j.search_tsv, query_terms) as text_rank
          from jobs j
          cross join websearch_to_tsquery('english', :query) query_terms
          {_JOINS}
         where {' and '.join(where)}
         order by text_rank desc, j.posted_at desc nulls last
         limit :limit
        """)
    return [dict(row) for row in db.execute(stmt, binds).mappings()]


def get_cached_results(db: Session, query_key: str) -> list[dict[str, Any]]:
    stmt = text(f"""
        {_SELECT}, results.rank as query_rank
          from search_query_results results
          join jobs j on j.id = results.job_id
          {_JOINS}
         where results.query_key = :key and {_LIVE}
         order by results.rank
        """)
    return [dict(row) for row in db.execute(stmt, {"key": query_key}).mappings()]
