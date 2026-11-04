"""Normalize user search input into a stable SearchParams and cache key."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass

DATE_POSTED = ("all", "today", "3days", "week", "month")
EMPLOYMENT_TYPES = ("", "fulltime", "parttime", "contractor", "intern")
MIN_QUERY_LEN, MAX_QUERY_LEN, MAX_PAGE = 2, 100, 5

_SPACES = re.compile(r"\s+")
_COMMA = re.compile(r"\s*,\s*")


def _clean(text: str) -> str:
    return _SPACES.sub(" ", text.casefold()).strip()


@dataclass(frozen=True)
class SearchParams:
    query: str
    location: str = ""
    remote: bool | None = None
    date_posted: str = "all"
    employment_type: str = ""
    page: int = 1

    def query_key(self) -> str:
        """Cache key. Excludes `page`: JSearch is only ever asked for its first
        page, and deeper UI pages are served from the local index."""
        data = asdict(self)
        data.pop("page")
        blob = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(blob.encode()).hexdigest()[:32]

    def api_query(self) -> str:
        return f"{self.query} in {self.location}" if self.location else self.query

    def as_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)


def normalize_params(
    *,
    query: str,
    location: str = "",
    remote: bool | None = None,
    date_posted: str = "all",
    employment_type: str = "",
    page: int = 1,
) -> SearchParams:
    """Raises ValueError on invalid input (the router turns it into a 422)."""
    q = _clean(query)
    if not MIN_QUERY_LEN <= len(q) <= MAX_QUERY_LEN:
        raise ValueError(f"query must be {MIN_QUERY_LEN}-{MAX_QUERY_LEN} characters")

    date_posted = _clean(date_posted) or "all"
    if date_posted not in DATE_POSTED:
        raise ValueError(f"date_posted must be one of {DATE_POSTED}")

    employment_type = _clean(employment_type)
    if employment_type not in EMPLOYMENT_TYPES:
        raise ValueError(f"employment_type must be one of {EMPLOYMENT_TYPES}")

    if not 1 <= page <= MAX_PAGE:
        raise ValueError(f"page must be 1-{MAX_PAGE}")

    return SearchParams(
        query=q,
        location=_COMMA.sub(", ", _clean(location)),
        remote=remote,
        date_posted=date_posted,
        employment_type=employment_type,
        page=page,
    )
