"""JobFit NLP analyzer.

Extracts normalized technical skills from resume and job description text.
Uses a lightweight spaCy tokenizer and PhraseMatcher; no API, PDF, database,
or downloaded language model is required.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re

import spacy
from spacy.matcher import PhraseMatcher


# Shared vocabulary for both resumes and job descriptions.
# Each key is the standardized skill name; values are accepted aliases.
# TODO: Expand and maintain this vocabulary as JobFit develops.
SKILL_VOCABULARY: dict[str, list[str]] = {
    "python": ["python", "python3"],
    "c++": ["c++", "cpp"],
    "c": ["c programming", "c language"],
    "c#": ["c#", "c sharp"],
    "java": ["java"],
    "javascript": ["javascript", "js"],
    "typescript": ["typescript"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "react": ["react", "react.js", "reactjs"],
    "next.js": ["next.js", "nextjs"],
    "node.js": ["node.js", "nodejs"],
    "flask": ["flask"],
    "fastapi": ["fastapi"],
    "django": ["django"],
    "sql": ["sql"],
    "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo db"],
    "sqlite": ["sqlite"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services"],
    "azure": ["azure", "microsoft azure"],
    "git": ["git"],
    "github": ["github"],
    "linux": ["linux"],
    "bash": ["bash", "bash scripting"],
    "pytest": ["pytest"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch", "torch"],
    "machine learning": ["machine learning"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "rest api": ["rest api", "restful api", "rest apis"],
    "ci/cd": ["ci/cd", "continuous integration", "continuous deployment"],
    "tcp/ip": ["tcp/ip", "tcp ip"],
    "wireshark": ["wireshark"],
    "assembly": ["assembly", "assembly language"],
    "agile": ["agile"],
    "scrum": ["scrum"],
}
"""Validate text and replace repeated whitespace with single spaces."""
def _normalize_text(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("Text must be a string")
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class NLPResult:
    """Structured skill-extraction result."""

    skills: list[str]

    def to_dict(self) -> dict:
        """Convert the result into a dictionary for API integration."""
        return asdict(self)


class NLPAnalyzer:
    """Extract known technical skills using spaCy PhraseMatcher."""

    def __init__(self) -> None:
        """Create the tokenizer and register canonical skills and aliases."""
        self.nlp = spacy.blank("en")
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")

        for skill, aliases in SKILL_VOCABULARY.items():
            # Include the canonical name so it is recognized too.
            names = sorted(set(aliases) | {skill})
            patterns = [self.nlp.make_doc(name) for name in names]
            self.matcher.add(skill, patterns)

    def extract_skills(self, text: str) -> list[str]:
        """Return sorted, unique canonical skills found in the input text."""
        clean_text = _normalize_text(text)
        if not clean_text:
            return []

        doc = self.nlp(clean_text)
        matches = self.matcher(doc)

        # The match ID is the canonical skill name registered above.
        skills = {self.nlp.vocab.strings[match_id] for match_id, _, _ in matches}
        return sorted(skills)

    def analyze(self, text: str) -> NLPResult:
        """Analyze one text and return its recognized skills."""
        return NLPResult(skills=self.extract_skills(text))

    def analyze_match(self, resume_text: str, job_text: str) -> dict:
        """Compare extracted skills without calculating an ML match score."""
        resume_skills = set(self.extract_skills(resume_text))
        job_skills = set(self.extract_skills(job_text))

        return {
            "resume_skills": sorted(resume_skills),
            "job_skills": sorted(job_skills),
            "matching_skills": sorted(resume_skills & job_skills),
            "missing_skills": sorted(job_skills - resume_skills),
        }


# Reuse the matcher instead of rebuilding it for each call.
_analyzer = NLPAnalyzer()


def extract_skills(text: str) -> list[str]:
    """Public helper for skill extraction from either document type."""
    return _analyzer.extract_skills(text)


def analyze_resume(text: str) -> NLPResult:
    """Analyze resume text supplied by the PDF parser."""
    return _analyzer.analyze(text)


def analyze_job(text: str) -> NLPResult:
    """Analyze job description text."""
    return _analyzer.analyze(text)

