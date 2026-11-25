"""Offline legacy-regex / production-spaCy comparison: no database writes or external embedding/model calls.

python -m scripts.compare_skill_matchers --resume-file resume.txt --job-file job.txt
Optional --cosine holds the semantic value constant for both scorers.
With no files, runs two clearly labeled synthetic examples.
"""

import argparse
import json
import re
from pathlib import Path
from time import perf_counter

from app.analysis.nlp_analyzer import get_analyzer
from services.match_scoring_service import MatchScoringService


LEGACY_SKILLS = (
    "python", "c++", "java", "javascript", "typescript", "react", "node.js",
    "fastapi", "flask", "sql", "postgresql", "mysql", "docker", "aws",
    "azure", "git", "linux", "kubernetes", "pytest", "pandas",
    "scikit-learn", "machine learning", "nlp", "rest api", "ci/cd",
)

def _skill_match(text: str, skill: str):
    return re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.IGNORECASE)


def legacy_extract_skills(
    text: str, vocabulary: tuple[str, ...] = LEGACY_SKILLS
) -> list[str]:
    """Return recognized vocabulary items found in text, in stable order."""
    return sorted({skill.lower() for skill in vocabulary if _skill_match(text, skill)})


def legacy_keyword_score(
    resume_text: str,
    job_text: str,
    vocabulary: tuple[str, ...] = LEGACY_SKILLS,
) -> tuple[float, list[str], list[str]]:
    """Measure resume coverage of recognized skills mentioned in the job text."""
    resume_skills = set(legacy_extract_skills(resume_text, vocabulary))
    job_skills = set(legacy_extract_skills(job_text, vocabulary))
    matching = sorted(job_skills & resume_skills)
    missing = sorted(job_skills - resume_skills)
    # The starter vocabulary doesn't distinguish required from preferred skills.
    score = 100.0 * len(matching) / len(job_skills) if job_skills else 0.0
    return round(score, 2), matching, missing


def compare(resume: str, job: str, cosine: float | None = None) -> dict:
    start = perf_counter()
    analyzer = get_analyzer()
    initialization_ms = (perf_counter() - start) * 1000
    results = {}
    for name, scorer in (
        ("legacy_regex", MatchScoringService(keyword_scorer=legacy_keyword_score)),
        ("production_spacy", MatchScoringService()),
    ):
        start = perf_counter()
        scores = scorer.score(resume, job, cosine_similarity=cosine)
        results[name] = {**scores.to_dict(), "duration_ms": round((perf_counter() - start) * 1000, 2)}
    results["resume_skills"] = {"legacy_regex": legacy_extract_skills(resume), "production_spacy": analyzer.extract_skills(resume)}
    results["job_skills"] = {"legacy_regex": legacy_extract_skills(job), "production_spacy": analyzer.extract_skills(job)}
    results["spacy_initialization_ms"] = round(initialization_ms, 2)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume-file", type=Path)
    parser.add_argument("--job-file", type=Path)
    parser.add_argument("--cosine", type=float)
    args = parser.parse_args()
    if bool(args.resume_file) != bool(args.job_file):
        parser.error("Supply both --resume-file and --job-file, or neither.")
    examples = {
        "aliases_help": ("Built Python3 RESTful APIs with Postgres, React.js and JS.",
                         "Required: Python, PostgreSQL, React, JavaScript and REST APIs."),
        "additional_gaps_lower_coverage": ("Built Python REST APIs using PostgreSQL.",
                                          "Required: Python, PostgreSQL, Ruby and WebAssembly."),
    }
    if args.resume_file:
        examples = {"supplied_text": (args.resume_file.read_text(encoding="utf-8"), args.job_file.read_text(encoding="utf-8"))}
    print(json.dumps({name: compare(resume, job, args.cosine) for name, (resume, job) in examples.items()}, indent=2))


if __name__ == "__main__":
    main()
