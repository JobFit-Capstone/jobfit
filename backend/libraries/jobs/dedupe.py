"""Helpers for recognizing the same posting seen through different sources."""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ATS_SOURCES = frozenset({"greenhouse", "lever", "ashby"})

# `gh_jid` is deliberately NOT listed: on company-hosted Greenhouse pages it
# is what identifies the job.
_TRACKING_PARAMS = frozenset(
    {
        "ref",
        "source",
        "src",
        "gh_src",
        "lever-source",
        "lever-origin",
        "fbclid",
        "gclid",
        "trk",
    }
)


def is_ats(source: str) -> bool:
    return source in ATS_SOURCES


def source_priority(source: str) -> int:
    """Higher wins when two sources describe the same job."""
    return 2 if is_ats(source) else 1


def canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    if not parts.hostname:
        return ""
    host = parts.hostname.lower().removeprefix("www.")
    if parts.port and parts.port not in {80, 443}:
        host = f"{host}:{parts.port}"
    query = sorted(
        (k, v)
        for k, v in parse_qsl(parts.query)
        if not (k.lower().startswith("utm_") or k.lower() in _TRACKING_PARAMS)
    )
    path = parts.path.rstrip("/") or "/"
    return urlunsplit(("https", host, path, urlencode(query), ""))
