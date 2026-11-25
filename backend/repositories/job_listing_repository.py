"""Persist canonical jobs and their provider-specific listing links."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from libraries.jobs.dedupe import canonical_url, is_ats, source_priority
from sqlalchemy import text
from sqlalchemy.orm import Session

LISTING_TTL_DAYS = 45


@dataclass
class ListingUpsert:
    job_id: UUID
    created: bool = False
    content_changed: bool = False
    reactivated: bool = False


def _source_id(db: Session, source: str) -> int:
    return db.execute(
        text("""
            insert into job_sources (name) values (:name)
            on conflict (name) do update set name = excluded.name
            returning id
            """),
        {"name": source},
    ).scalar_one()


def _company_id(db: Session, source: str, slug: str, name: str) -> UUID:
    return db.execute(
        text("""
            insert into companies (name, ats, board_token)
            values (:name, :source, :slug)
            on conflict (ats, board_token) do update set name = excluded.name
            returning id
            """),
        {"name": name or slug, "source": source, "slug": slug},
    ).scalar_one()


def _find_existing(
    db: Session, source: str, external_id: str, canonical: str
) -> tuple[UUID, str, bool, str | None] | None:
    by_id = db.execute(
        text("""
            select j.id, s.name, j.is_active, j.content_hash
              from job_source_links l
              join jobs j on j.id = l.job_id
              join job_sources s on s.id = j.source_id
             where l.source = :source and l.external_id = :external_id
             limit 1
            """),
        {"source": source, "external_id": external_id},
    ).first()
    if by_id:
        return by_id[0], by_id[1], by_id[2], by_id[3]

    if not canonical:
        return None
    by_url = db.execute(
        text("""
            select j.id, s.name, j.is_active, j.content_hash
              from job_source_links l
              join jobs j on j.id = l.job_id
              join job_sources s on s.id = j.source_id
             where l.canonical_url = :canonical and l.is_active and j.is_active
               and (l.expires_at is null or l.expires_at > now())
             order by case when s.name in ('greenhouse', 'lever', 'ashby') then 0 else 1 end,
                      j.first_seen_at
             limit 1
            """),
        {"canonical": canonical},
    ).first()
    return (by_url[0], by_url[1], by_url[2], by_url[3]) if by_url else None


def _insert_job(db: Session, values: dict[str, Any]) -> UUID:
    return db.execute(
        text("""
            insert into jobs (
                user_id, source_id, company_id, source_job_id, title, description,
                description_html, description_sections, location, is_remote,
                department, employment_type, salary_text, apply_url, posting_url,
                posted_at, source_updated_at, content_hash, is_active, first_seen_at, last_seen_at,
                expires_at
            ) values (
                null, :source_id, :company_id, :external_id, :title, :description,
                :description_html, cast(:sections as jsonb), :location, :remote,
                :department, :employment_type, :salary_text, :apply_url, :posting_url,
                :posted_at, :source_updated_at, :content_hash, true, now(), now(), :expires_at
            ) returning id
            """),
        values,
    ).scalar_one()


def _update_job(db: Session, job_id: UUID, values: dict[str, Any]) -> None:
    db.execute(
        text("""
            update jobs set
                source_id = :source_id,
                company_id = :company_id,
                source_job_id = :external_id,
                title = :title,
                description = :description,
                description_html = :description_html,
                description_sections = cast(:sections as jsonb),
                location = :location,
                is_remote = :remote,
                department = :department,
                employment_type = :employment_type,
                salary_text = :salary_text,
                apply_url = :apply_url,
                posting_url = :posting_url,
                posted_at = coalesce(:posted_at, posted_at),
                source_updated_at = coalesce(:source_updated_at, source_updated_at),
                content_hash = :content_hash,
                is_active = true,
                last_seen_at = now(),
                expires_at = :expires_at
            where id = :id
            """),
        {**values, "id": job_id},
    )


def upsert_listing(db: Session, listing: dict[str, Any]) -> ListingUpsert:
    """Upsert one source listing and return its canonical job id.

    Cross-source merging is exact canonical-URL matching only. A weak title /
    company / location fingerprint is intentionally not treated as identity.
    """
    for field in ("source", "external_id", "title", "apply_url"):
        if not isinstance(listing.get(field), str) or not listing[field].strip():
            raise ValueError("Listing identity and title must be nonempty strings")
    description = listing.get("description_text", listing.get("description", ""))
    if description is not None and not isinstance(description, str):
        raise ValueError("Listing description must be text")
    source = listing["source"]
    external_id = str(listing["external_id"])
    company_slug = listing.get("source_company_slug") or listing.get("company_slug") or "unknown"
    company_name = (listing.get("company_name") or company_slug).strip()
    apply_url = str(listing["apply_url"]).strip()
    canonical = canonical_url(apply_url)
    source_id = _source_id(db, source)
    company_id = _company_id(db, source, company_slug, company_name)

    posted_at = listing.get("posted_at")
    expires_at = listing.get("expires_at")
    if expires_at is None and not is_ats(source):
        expires_at = (posted_at or datetime.now(timezone.utc)) + timedelta(
            days=LISTING_TTL_DAYS
        )
    sections = listing.get("description_sections") or []
    description = listing.get("description_text") or listing.get("description") or ""
    content_hash = listing.get("content_hash") or hashlib.sha256(
        "\n".join(
            "" if value is None else str(value)
            for value in (
                listing["title"],
                company_name,
                listing.get("location"),
                listing.get("is_remote", listing.get("remote")),
                listing.get("department"),
                listing.get("employment_type"),
                listing.get("salary_text"),
                description,
            )
        ).encode()
    ).hexdigest()
    values = {
        "source_id": source_id,
        "company_id": company_id,
        "external_id": external_id,
        "title": listing["title"].strip(),
        "description": description,
        "description_html": listing.get("description_html"),
        "sections": json.dumps(
            [s.model_dump() if hasattr(s, "model_dump") else s for s in sections]
        ),
        "location": listing.get("location"),
        "remote": listing.get("is_remote", listing.get("remote")),
        "department": listing.get("department"),
        "employment_type": listing.get("employment_type"),
        "salary_text": listing.get("salary_text"),
        "apply_url": apply_url,
        "posting_url": listing.get("posting_url") or apply_url,
        "posted_at": posted_at,
        "source_updated_at": listing.get("updated_at"),
        "content_hash": content_hash,
        "expires_at": expires_at,
    }

    existing = _find_existing(db, source, external_id, canonical)
    created = False
    changed = False
    reactivated = False
    if existing is None:
        job_id = _insert_job(db, values)
        created = True
    else:
        job_id, canonical_source, was_active, old_content_hash = existing
        reactivated = not was_active
        changed = old_content_hash != values["content_hash"]
        if source == canonical_source or source_priority(source) > source_priority(canonical_source):
            _update_job(db, job_id, values)
            if changed:
                # Keep the old vector inaccessible to matching and eligible for
                # backfill even if provider calls fail or embeddings are disabled.
                db.execute(text("UPDATE embeddings SET content_hash = NULL WHERE job_id = :id"),
                           {"id": job_id})
        else:
            db.execute(
                text("update jobs set is_active = true, last_seen_at = now() where id = :id"),
                {"id": job_id},
            )

    db.execute(
        text("""
            insert into job_source_links (
                job_id, source, external_id, source_company_slug, publisher,
                apply_url, canonical_url, is_direct, posted_at, expires_at,
                is_active, last_seen
            ) values (
                :job_id, :source, :external_id, :company_slug, :publisher,
                :apply_url, :canonical_url, :is_direct, :posted_at, :expires_at,
                true, now()
            ) on conflict (source, external_id) do update set
                job_id = excluded.job_id,
                source_company_slug = excluded.source_company_slug,
                publisher = excluded.publisher,
                apply_url = excluded.apply_url,
                canonical_url = excluded.canonical_url,
                is_direct = excluded.is_direct,
                posted_at = coalesce(excluded.posted_at, job_source_links.posted_at),
                expires_at = excluded.expires_at,
                is_active = true,
                last_seen = now()
            """),
        {
            "job_id": job_id,
            "source": source,
            "external_id": external_id,
            "company_slug": company_slug,
            "publisher": listing.get("publisher"),
            "apply_url": apply_url,
            "canonical_url": canonical,
            "is_direct": is_ats(source) or listing.get("is_direct") is True,
            "posted_at": posted_at,
            "expires_at": expires_at,
        },
    )
    return ListingUpsert(job_id, created, changed, reactivated)


def deactivate_missing(
    db: Session, source: str, company_slug: str, seen_ids: set[str]
) -> int:
    """End one complete ATS snapshot without deactivating jobs with another live link."""
    rows = db.execute(
        text("""
            update job_source_links
               set is_active = false
             where source = :source
               and source_company_slug = :slug
               and is_active
               and not (external_id = any(:seen_ids))
             returning job_id
            """),
        {"source": source, "slug": company_slug, "seen_ids": list(seen_ids)},
    ).all()
    affected = {row[0] for row in rows}
    if affected:
        db.execute(
            text("""
                update jobs j set is_active = exists (
                    select 1 from job_source_links l
                     where l.job_id = j.id and l.is_active
                       and (l.expires_at is null or l.expires_at > now())
                )
                where j.id = any(:ids)
                """),
            {"ids": list(affected)},
        )
    return len(affected)
