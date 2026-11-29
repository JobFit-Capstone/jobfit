"""Extract common posting requirements and compare them with visible resume evidence."""

import calendar
import re
from dataclasses import dataclass
from datetime import date
from typing import Literal

from dtos.feedback_dtos import RequirementFinding
from libraries.jobs.description_parser import parse_job_description
from libraries.resumes.feedback import ACTION
from libraries.scoring.skills import DEFAULT_SKILLS, extract_skills, keyword_excerpt

Priority = Literal["required", "preferred", "unspecified"]

_DEGREE = re.compile(
    r"\b(?:(?P<associate>associate(?:['’]s| degree| of))|"
    r"(?P<bachelor>bachelor(?:['’]s| degree| of)|b\.?s\.?c?\.?|b\.?a\.?)|"
    r"(?P<master>master(?:['’]s| degree| of)|m\.?s\.?c?\.?|m\.?a\.?|mba)|"
    r"(?P<doctorate>doctorate|doctoral degree|ph\.?d\.?))\b", re.I,
)
# Standalone abbreviations can be ambiguous in prose. Require degree context in postings.
_DEGREE_CONTEXT = re.compile(r"\b(?:degree|bachelor|master|doctorate|doctoral|ph\.?d\.?|mba)\b", re.I)
_DEGREE_FIELD = re.compile(r"\bdegree\s+in\s+(?P<field>[a-z][a-z &-]+?)(?=[.,;]|$|\s+(?:or|and|is)\s)", re.I)
_DEGREE_LABELS = {
    "associate": "Associate degree",
    "bachelor": "Bachelor’s degree",
    "master": "Master’s degree",
    "doctorate": "Doctorate",
}
_YEARS = re.compile(
    r"(?<![\w.])(?P<minimum>\d{1,2})(?:\s*(?:[-–]|to)\s*\d{1,2})?\s*\+?\s*(?:-\s*)?"
    r"years?\s+(?:of\s+)?(?P<scope>[^.;\n]*?\bexperience\b[^.;\n]*)", re.I,
)
_GENERIC_EXPERIENCE = re.compile(r"(?:(?:work|professional) )?experience", re.I)
_MONTH_NAMES = {name.lower(): number for number, name in enumerate(calendar.month_abbr) if name}
_MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
_MONTH_DATE = rf"{_MONTH}\s+(?:19|20)\d{{2}}"
_DATE_RANGE = re.compile(
    rf"\b(?P<start>{_MONTH_DATE})\s*(?:[-–—]|to)\s*"
    rf"(?P<end>{_MONTH_DATE}|present|current)\b", re.I,
)
_REQUIREMENT_CATEGORIES = {"required", "preferred", "qualifications", "candidate_profile", "overview"}


@dataclass(frozen=True)
class Requirement:
    kind: Literal["skill", "education", "experience"]
    label: str
    priority: Priority
    excerpt: str
    alternatives: tuple[str, ...] = ()
    minimum_years: int = 0
    scope: str = ""


def _priority(category: str, line: str) -> Priority:
    if re.search(r"\b(?:preferred|nice to have|a plus|desirable|optional)\b", line, re.I):
        return "preferred"
    if category == "required" or re.search(r"\b(?:required|must have|minimum)\b", line, re.I):
        return "required"
    return "preferred" if category == "preferred" else "unspecified"


def extract_requirements(posting: str, vocabulary: tuple[str, ...] = DEFAULT_SKILLS) -> list[Requirement]:
    _, sections = parse_job_description(posting)
    requirements: dict[tuple[str, str, str], Requirement] = {}
    priority_order = {"required": 0, "preferred": 1, "unspecified": 2}

    def add(item: Requirement) -> None:
        key = (item.kind, item.label, item.scope.casefold())
        previous = requirements.get(key)
        if previous is None or priority_order[item.priority] < priority_order[previous.priority]:
            requirements[key] = item

    for section in sections:
        if section.category not in _REQUIREMENT_CATEGORIES:
            continue
        for line in section.text.splitlines():
            priority = _priority(section.category, line)
            for skill in extract_skills(line, vocabulary):
                add(Requirement("skill", skill, priority, keyword_excerpt(line, skill) or line[:240]))
            degrees = tuple(dict.fromkeys(match.lastgroup for match in _DEGREE.finditer(line) if match.lastgroup))
            if degrees and (_DEGREE_CONTEXT.search(line) or section.category in {"required", "preferred", "qualifications"}):
                label = " / ".join(_DEGREE_LABELS[level] for level in degrees)
                add(Requirement("education", label, priority, line[:240], alternatives=degrees, scope=line))
            for match in _YEARS.finditer(line):
                years = int(match["minimum"])
                if years > 0:
                    scope = match["scope"].strip(" ,")
                    # Trailing qualifiers require review even when total employment is known.
                    add(Requirement("experience", f"{years}+ years", priority, line[:240],
                                    minimum_years=years, scope=scope))
    return sorted(requirements.values(), key=lambda item: priority_order[item.priority])


def _month_number(value: str) -> int:
    month, year = value.split()
    return int(year) * 12 + _MONTH_NAMES[month[:3].lower()] - 1


def _experience_months(lines: list[str], today: date) -> tuple[int, list[str]]:
    current = today.year * 12 + today.month - 1
    months: set[int] = set()
    excerpts: list[str] = []
    for line in lines:
        for match in _DATE_RANGE.finditer(line):
            start = _month_number(match["start"])
            end = current if match["end"].lower() in {"present", "current"} else _month_number(match["end"])
            if start >= end or end > current:
                continue
            months.update(range(start, end))
            if line[:240] not in excerpts:
                excerpts.append(line[:240])
    return len(months), excerpts


def _check(item: Requirement, sections: dict[str, list[str]], resume: str, today: date) -> RequirementFinding:
    status = "unverified"
    excerpts: list[str] = []
    if item.kind == "skill":
        examples = sections.get("experience", []) + sections.get("projects", [])
        usage = next((quote for line in examples if ACTION.search(line)
                      if (quote := keyword_excerpt(line, item.label))), None)
        mention = usage or keyword_excerpt(resume, item.label)
        if usage:
            status = "supported"
            guidance = "Keep this example visible. Include the outcome or scale if you can substantiate it."
        elif mention:
            status = "limited"
            guidance = "The term appears in your resume. If you used it, add a project or work example that explains what you did."
        else:
            guidance = "JobFit found no mention of this skill. If you have it, add a specific example of how you used it."
        excerpts = [mention] if mention else []
    elif item.kind == "education":
        education = sections.get("education", [])
        excerpts = list(dict.fromkeys(
            line[:240] for line in education
            if any(match.lastgroup in item.alternatives for match in _DEGREE.finditer(line))
        ))[:3]
        field = _DEGREE_FIELD.search(item.excerpt)
        field_matches = field and any(keyword_excerpt(line, field["field"].strip()) for line in excerpts)
        unresolved = (
            (re.search(r"\bin\b", item.excerpt, re.I) and not field_matches)
            or re.search(r"\b(?:related|equivalent|accredited|and)\b", item.excerpt, re.I)
        )
        in_progress = any(
            re.search(r"\b(?:expected|in progress|candidate|pursuing)\b", line, re.I)
            for line in excerpts
        )
        if excerpts:
            status = "limited" if unresolved or in_progress else "supported"
            guidance = (
                "A listed degree level appears. Check the field, completion status, and any alternatives in the posting."
                if status == "limited" else "Your Education section shows a matching degree. Keep the name and completion status clear."
            )
        else:
            guidance = "JobFit could not verify a listed degree level. Check the posting for acceptable degrees or equivalent qualifications."
    else:
        total, excerpts = _experience_months(sections.get("experience", []), today)
        generic = _GENERIC_EXPERIENCE.fullmatch(item.scope)
        if generic and total >= item.minimum_years * 12:
            status = "supported"
            guidance = "The dated Experience entries cover the stated minimum without counting overlapping months twice. Check that the roles qualify."
        elif excerpts:
            status = "limited"
            guidance = "Some role dates are visible. Check that the relevant work meets the posting’s duration and clarify the dates or scope where needed."
        else:
            guidance = "JobFit could not verify the duration. Use month and year ranges for relevant roles and describe the work that qualifies."
        excerpts = excerpts[:4]
    return RequirementFinding(
        kind=item.kind, label=item.label, priority=item.priority, status=status,
        posting_excerpt=item.excerpt, resume_excerpts=excerpts, guidance=guidance,
    )


def compare_requirements(posting: str, resume: str, sections: dict[str, list[str]],
                         vocabulary: tuple[str, ...] = DEFAULT_SKILLS,
                         *, today: date | None = None) -> list[RequirementFinding]:
    as_of = today or date.today()
    return [_check(item, sections, resume, as_of) for item in extract_requirements(posting, vocabulary)]
