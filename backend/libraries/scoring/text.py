"""Text validation and normalization for scoring inputs."""

from __future__ import annotations

import re

_WHITESPACE = re.compile(r"\s+")


def normalize_scoring_text(text: str, field_name: str) -> str:
    if not isinstance(text, str):
        raise TypeError(f"{field_name} must be a string")
    return _WHITESPACE.sub(" ", text).strip()
