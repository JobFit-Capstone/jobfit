"""Shared Claude API client.

This module is the only application module that creates an ``anthropic``
client. The client is created lazily so the API starts without a key.
"""

from functools import lru_cache

import anthropic

from config.settings import settings


@lru_cache(maxsize=1)
def claude_client() -> anthropic.AsyncAnthropic | None:
    """The async client, or None when ANTHROPIC_API_KEY is not configured."""
    api_key = settings.anthropic_api_key
    if api_key is None or not api_key.get_secret_value().strip():
        return None
    # Avoid hidden SDK retries multiplying the per-action request budget.
    return anthropic.AsyncAnthropic(api_key=api_key.get_secret_value(), max_retries=0, timeout=60)
