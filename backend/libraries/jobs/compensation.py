"""Display source-provided pay and recover explicitly labeled ranges in descriptions."""

import re

_AMOUNT = r"\$\s*\d+(?:,\d{3})*(?:\.\d{1,2})?(?:[kK])?\b"
_PAY_RANGE = re.compile(
    rf"\b(?:(?P<period>annual|yearly|hourly)\s+)?(?:base\s+)?"
    rf"(?:salary|pay|compensation)(?:\s+range)?\s*:?\s*"
    rf"(?P<amount>{_AMOUNT}\s*(?:[-–—]|to)\s*{_AMOUNT}(?:\s+(?:USD|CAD|AUD|NZD)\b)?)"
    rf"(?:\s*(?P<unit>/(?:hr|hour|yr|year)\b|per\s+(?:hour|year)\b|annually\b|hourly\b))?",
    re.IGNORECASE,
)


def display_salary(salary_text: str | None, description: str | None) -> str | None:
    if salary_text and salary_text.strip():
        return salary_text.strip()

    ranges = set()
    for match in _PAY_RANGE.finditer(description or ""):
        period, amount, unit = match.group("period", "amount", "unit")
        if unit:
            ranges.add(f"{amount} {unit}")
        elif period:
            interval = "hour" if period.lower() == "hourly" else "year"
            ranges.add(f"{amount} per {interval}")

    # A single card value could misrepresent different pay bands in the same posting.
    return next(iter(ranges)) if len(ranges) == 1 else None
