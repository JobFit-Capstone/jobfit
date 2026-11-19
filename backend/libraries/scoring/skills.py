"""Vocabulary-based skill recognition and coverage scoring."""

from __future__ import annotations

import re

DEFAULT_SKILLS = (
    "python", "c++", "java", "javascript", "typescript", "react", "node.js",
    "fastapi", "flask", "sql", "postgresql", "mysql", "docker", "aws",
    "azure", "git", "linux", "kubernetes", "pytest", "pandas",
    "scikit-learn", "machine learning", "nlp", "rest api", "ci/cd",
)

# Extra evidence checks do not change saved keyword scores or their vocabulary.
EVIDENCE_SKILLS = (*DEFAULT_SKILLS, "ruby", "go")
_GO_LANGUAGE = re.compile(
    r"\bgolang\b|\bgo(?=\s+(?:programming|language|services?|backend)\b)|"
    r"\b(?:python|ruby|rust|java|typescript|languages?)\s*[,/:&]\s*go\b|"
    r"\bgo(?=\s*[,/&]\s*(?:python|ruby|rust|java|typescript|c\+\+))|"
    r"\b(?:written|built|developed|implemented|programmed)\b[^.\n]{0,60}\b(?:in|using|with)\s+go\b",
    re.I,
)


def _skill_match(text: str, skill: str) -> re.Match[str] | None:
    if skill.lower() == "go":
        return _GO_LANGUAGE.search(text)
    return re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.IGNORECASE)


def keyword_excerpt(text: str, keyword: str) -> str | None:
    """Show the first line containing the keyword, with bounded context."""
    for raw_line in text.splitlines():
        line = " ".join(raw_line.split())
        match = _skill_match(line, keyword)
        if match is None:
            continue
        start = max(0, match.start() - 72)
        end = min(len(line), match.end() + 72)
        prefix = "…" if start > 0 else ""
        suffix = "…" if end < len(line) else ""
        return prefix + line[start:end].strip() + suffix
    return None


def extract_skills(
    text: str, vocabulary: tuple[str, ...] = DEFAULT_SKILLS
) -> list[str]:
    """Return recognized vocabulary items found in text, in stable order."""
    return sorted({skill.lower() for skill in vocabulary if _skill_match(text, skill)})


def keyword_score(
    resume_text: str,
    job_text: str,
    vocabulary: tuple[str, ...] = DEFAULT_SKILLS,
) -> tuple[float, list[str], list[str]]:
    """Measure resume coverage of recognized skills mentioned in the job text."""
    resume_skills = set(extract_skills(resume_text, vocabulary))
    job_skills = set(extract_skills(job_text, vocabulary))
    matching = sorted(job_skills & resume_skills)
    missing = sorted(job_skills - resume_skills)
    # The starter vocabulary doesn't distinguish required from preferred skills.
    score = 100.0 * len(matching) / len(job_skills) if job_skills else 0.0
    return round(score, 2), matching, missing
