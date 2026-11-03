"""Provider-neutral errors and contract for live job search providers."""

from collections.abc import Callable
from typing import Any, Protocol

from libraries.jobs.search_params import SearchParams


class SearchProviderError(RuntimeError):
    """A live job search provider could not complete the request."""


class SearchRateLimited(SearchProviderError):
    """The provider rejected the request due to quota or rate limits."""


class JobSearchProvider(Protocol):
    @property
    def is_configured(self) -> bool: ...

    def search(self, params: SearchParams) -> list[dict[str, Any]]: ...


SearchFetcher = Callable[[SearchParams], list[dict[str, Any]]]
