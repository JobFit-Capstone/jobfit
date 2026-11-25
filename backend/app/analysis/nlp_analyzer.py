"""Experimental dictionary-based skill extractor, not the live API scorer.

Extracts normalized technical skills from resume and job description text.
Uses a lightweight spaCy tokenizer and PhraseMatcher; no API, PDF, database,
or downloaded language model is required.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
import re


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
    "pytorch": ["pytorch"],
    "machine learning": ["machine learning"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "rest api": ["rest api", "restful api", "rest apis", "restful apis"],
    "ci/cd": ["ci/cd", "continuous integration", "continuous deployment"],
    "tcp/ip": ["tcp/ip", "tcp ip"],
    "wireshark": ["wireshark"],
    "assembly": ["assembly language"],
    "agile": ["agile"],
    "scrum": ["scrum"],
    "express": ["express.js", "expressjs", "express framework"],
    "spring": ["spring framework", "spring boot"],
    "php": ["php"],
    "mariadb": ["mariadb", "maria db"],
    "jwt": ["jwt", "json web token", "json web tokens"],
    "bcrypt": ["bcrypt"],
    "postman": ["postman"],
    "svelte": ["svelte", "sveltekit"],
    "go": ["golang", "go language", "go programming"],
    "ruby": ["ruby", "ruby on rails"],
    "webassembly": ["webassembly", "wasm"],
    "github copilot": ["github copilot"],
}
# These ordinary words need explicit technical aliases rather than a bare key.
AMBIGUOUS = {"c", "assembly", "express", "spring", "go"}
# Bare Go needs language context; do not count ordinary "go the extra mile".
_GO_CONTEXT = re.compile(
    r"\b(?:python|ruby|rust|java|typescript|languages?)\s*[,/:&]\s*go\b|"
    r"\bgo(?=\s*[,/&]\s*(?:python|ruby|rust|java|typescript|c\+\+))|"
    r"\b(?:written|built|developed|implemented|programmed)\b[^.\n]{0,60}\b(?:in|using|with)\s+go\b",
    re.I,
)


def _normalize_text(text: str) -> str:
    """Validate text and replace repeated whitespace with single spaces."""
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
        # Import only when explicitly used. Normal API imports do not require
        # the optional trial dependency or allocate a tokenizer at startup.
        try:
            import spacy
            from spacy.matcher import PhraseMatcher
        except ModuleNotFoundError as exc:
            raise RuntimeError("Install the optional trial with: pip install -r requirements-nlp.txt") from exc
        self.nlp = spacy.blank("en")
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")

        for skill, aliases in SKILL_VOCABULARY.items():
            names = sorted(set(aliases) | ({skill} - AMBIGUOUS))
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
        # Prefer the complete product/phrase: GitHub Copilot is not evidence of
        # GitHub itself. A separate GitHub mention elsewhere still counts.
        skills = {self.nlp.vocab.strings[match_id] for match_id, start, end in matches
                  if not any(left <= start and end <= right and (left < start or end < right)
                             for _, left, right in matches)}
        if _GO_CONTEXT.search(clean_text):
            skills.add("go")
        return sorted(skills)

    def keyword_score(self, resume_text: str, job_text: str) -> tuple[float, list[str], list[str]]:
        """Use the same coverage formula as the current scorer for the trial."""
        comparison = self.analyze_match(resume_text, job_text)
        required = comparison["job_skills"]
        matching = comparison["matching_skills"]
        score = 100 * len(matching) / len(required) if required else 0.0
        return round(score, 2), matching, comparison["missing_skills"]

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


@lru_cache(maxsize=1)
def get_analyzer() -> NLPAnalyzer:
    """Reuse a lazily initialized matcher for explicit trial callers."""
    return NLPAnalyzer()


def extract_skills(text: str) -> list[str]:
    """Public helper for skill extraction from either document type."""
    return get_analyzer().extract_skills(text)


def analyze_resume(text: str) -> NLPResult:
    """Analyze resume text supplied by the PDF parser."""
    return get_analyzer().analyze(text)


def analyze_job(text: str) -> NLPResult:
    """Analyze job description text."""
    return get_analyzer().analyze(text)
