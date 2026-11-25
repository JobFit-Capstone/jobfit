"""Shared spaCy skill recognition, alias-aware excerpts, and coverage scoring."""

from __future__ import annotations

from app.analysis.nlp_analyzer import SKILL_VOCABULARY, get_analyzer

DEFAULT_SKILLS = tuple(SKILL_VOCABULARY)
# Scoring and requirement evidence use the same canonical vocabulary.
EVIDENCE_SKILLS = DEFAULT_SKILLS


def _analyzer(vocabulary: tuple[str, ...]):
    extras = tuple(sorted({skill.lower() for skill in vocabulary} - SKILL_VOCABULARY.keys()))
    return get_analyzer(extras)


def keyword_excerpts(text: str, keywords: list[str]) -> dict[str, str | None]:
    """Scan each line once for all requested canonical skills and aliases."""
    remaining = {keyword.lower() for keyword in keywords}
    result: dict[str, str | None] = dict.fromkeys(remaining)
    if not remaining:
        return result
    analyzer = _analyzer(tuple(remaining))
    for raw_line in text.splitlines():
        line = " ".join(raw_line.split())
        for match in analyzer.find_skills(line):
            if match.skill not in remaining:
                continue
            start = max(0, match.start - 72)
            end = min(len(line), match.end + 72)
            result[match.skill] = (("…" if start > 0 else "") + line[start:end].strip()
                                   + ("…" if end < len(line) else ""))
            remaining.remove(match.skill)
        if not remaining:
            break
    return result


def keyword_excerpt(text: str, keyword: str) -> str | None:
    """Quote the first matching alias with bounded, normalized context."""
    return keyword_excerpts(text, [keyword])[keyword.lower()]


def extract_skills(text: str, vocabulary: tuple[str, ...] = DEFAULT_SKILLS) -> list[str]:
    """Recognize aliases using the shared spaCy matcher, then filter the vocabulary."""
    allowed = {skill.lower() for skill in vocabulary}
    return sorted(allowed.intersection(_analyzer(vocabulary).extract_skills(text)))


def keyword_score(
    resume_text: str, job_text: str, vocabulary: tuple[str, ...] = DEFAULT_SKILLS,
) -> tuple[float, list[str], list[str]]:
    """Measure resume coverage of recognized skills mentioned in the posting."""
    resume_skills = set(extract_skills(resume_text, vocabulary))
    job_skills = set(extract_skills(job_text, vocabulary))
    matching = sorted(job_skills & resume_skills)
    missing = sorted(job_skills - resume_skills)
    score = 100.0 * len(matching) / len(job_skills) if job_skills else 0.0
    return round(score, 2), matching, missing
