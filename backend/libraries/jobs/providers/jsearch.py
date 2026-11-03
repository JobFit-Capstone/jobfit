"""OpenWeb Ninja JSearch adapter: HTTP and provider-payload mapping only."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from config.settings import settings
from libraries.jobs.providers.search_base import SearchProviderError, SearchRateLimited
from libraries.jobs.search_params import SearchParams

BASE_URL = "https://api.openwebninja.com/jsearch/search-v2"
TIMEOUT_SECONDS = 10
_SLUG_CHARS = re.compile(r"[^a-z0-9]+")


def _request_params(params: SearchParams) -> dict[str, str]:
    result = {"query": params.api_query()}
    if params.date_posted != "all":
        result["date_posted"] = params.date_posted
    if params.remote is True:
        result["work_from_home"] = "true"
    if params.employment_type:
        result["employment_types"] = params.employment_type.upper()
    return result


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    except ValueError:
        return None


def _company_slug(name: str) -> str:
    return _SLUG_CHARS.sub("-", name.casefold()).strip("-")[:100] or "unknown"


def to_listing(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Map the documented JSearch response fields to our provider-neutral shape."""
    external_id = raw.get("job_id")
    title = raw.get("job_title")
    company = raw.get("employer_name")
    apply_url = raw.get("job_apply_link")
    if not all(isinstance(value, str) and value.strip() for value in (external_id, title, company, apply_url)):
        return None

    location = raw.get("job_location")
    if not isinstance(location, str) or not location.strip():
        location = ", ".join(
            value
            for value in (
                raw.get("job_city"),
                raw.get("job_state"),
                raw.get("job_country"),
            )
            if isinstance(value, str) and value.strip()
        )
    remote_value = raw.get("job_is_remote")
    remote = remote_value if isinstance(remote_value, bool) else None

    return {
        "source": "jsearch",
        "external_id": external_id.strip(),
        "source_company_slug": _company_slug(company),
        "company_name": company.strip(),
        "title": title.strip(),
        "location": location or None,
        "is_remote": remote,
        "description_text": raw.get("job_description") or "",
        "apply_url": apply_url.strip(),
        "posting_url": raw.get("job_google_link") or apply_url.strip(),
        "publisher": raw.get("job_publisher"),
        "is_direct": raw.get("job_apply_is_direct") is True,
        "employment_type": raw.get("job_employment_type"),
        "salary_text": raw.get("job_salary_string"),
        "posted_at": _parse_datetime(raw.get("job_posted_at_datetime_utc")),
    }


class JSearchProvider:
    @property
    def is_configured(self) -> bool:
        api_key = settings.jsearch_api_key
        return api_key is not None and bool(api_key.get_secret_value().strip())

    def search(self, params: SearchParams) -> list[dict[str, Any]]:
        return self._search(params)

    def _search(self, params: SearchParams) -> list[dict[str, Any]]:
        api_key = settings.jsearch_api_key
        if api_key is None or not api_key.get_secret_value().strip():
            raise SearchProviderError("JSearch is not configured")

        url = f"{BASE_URL}?{urllib.parse.urlencode(_request_params(params))}"
        request = urllib.request.Request(
            url,
            headers={
                "X-API-Key": api_key.get_secret_value(),
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise SearchRateLimited("JSearch rate limit or quota reached") from exc
            raise SearchProviderError(f"JSearch returned HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise SearchProviderError("JSearch request failed") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise SearchProviderError("JSearch returned an unexpected response")
        listings = (
            to_listing(raw) for raw in payload["data"] if isinstance(raw, dict)
        )
        return [listing for listing in listings if listing is not None]


provider = JSearchProvider()
