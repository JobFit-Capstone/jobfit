"""Shared spaCy skill extractor for live scoring and evidence.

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
# Bare Go requires programming context; phrase aliases cover Golang and Go language.
LANGUAGES = ["python", "ruby", "rust", "java", "typescript", "c++", "language", "languages"]
EXTRACTOR_VERSION = "spacy-phrases-v1"


@dataclass(frozen=True)
class SkillMention:
    """Character offsets refer to whitespace-normalized input."""

    skill: str
    start: int
    end: int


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

    def __init__(self, extra_vocabulary: tuple[str, ...] = ()) -> None:
        """Register case-insensitive phrases and narrow context rules once."""
        import spacy
        from spacy.matcher import Matcher, PhraseMatcher

        self.nlp = spacy.blank("en")
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        vocabulary = dict(SKILL_VOCABULARY)
        for skill in extra_vocabulary:
            vocabulary.setdefault(skill, [skill])
        for skill, aliases in vocabulary.items():
            names = sorted(set(aliases) | ({skill} - AMBIGUOUS))
            self.matcher.add(skill, [self.nlp.make_doc(name) for name in names])

        self.context_matcher = Matcher(self.nlp.vocab, validate=True)
        self.context_matcher.add("go_end", [
            [{"LOWER": {"IN": LANGUAGES}}, {"TEXT": {"IN": [",", "/", ":", "&"]}}, {"LOWER": "go"}],
            [{"LOWER": {"IN": ["written", "built", "developed", "implemented", "programmed"]}},
             {"IS_PUNCT": False, "OP": "{0,10}"},
             {"LOWER": {"IN": ["in", "using", "with"]}}, {"LOWER": "go"}],
        ])
        self.context_matcher.add("go_start", [
            [{"LOWER": "go"}, {"TEXT": {"IN": [",", "/", "&"]}}, {"LOWER": {"IN": LANGUAGES}}],
            [{"LOWER": "go"}, {"LOWER": {"IN": ["services", "service", "backend"]}}],
        ])

    def find_skills(self, text: str) -> list[SkillMention]:
        """Find canonical skill spans; prefer complete product names over subsets."""
        from spacy.tokens import Span
        from spacy.util import filter_spans

        clean_text = _normalize_text(text)
        if not clean_text:
            return []
        doc = self.nlp.make_doc(clean_text)
        spans = list(self.matcher(doc, as_spans=True))
        for match_id, start, end in self.context_matcher(doc):
            index = start if self.nlp.vocab.strings[match_id] == "go_start" else end - 1
            spans.append(Span(doc, index, index + 1, label="go"))
        return [SkillMention(span.label_, span.start_char, span.end_char)
                for span in filter_spans(spans)]

    def extract_skills(self, text: str) -> list[str]:
        """Return sorted unique canonical names, including recognized aliases."""
        return sorted({mention.skill for mention in self.find_skills(text)})

    def keyword_score(self, resume_text: str, job_text: str) -> tuple[float, list[str], list[str]]:
        """Measure coverage of all recognized posting skills with equal weights."""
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


@lru_cache(maxsize=32)
def get_analyzer(extra_vocabulary: tuple[str, ...] = ()) -> NLPAnalyzer:
    """Cache matcher configuration only; never cache resume/job text."""
    return NLPAnalyzer(extra_vocabulary)


def extract_skills(text: str) -> list[str]:
    """Public helper for skill extraction from either document type."""
    return get_analyzer().extract_skills(text)


def analyze_resume(text: str) -> NLPResult:
    """Analyze resume text supplied by the PDF parser."""
    return get_analyzer().analyze(text)


def analyze_job(text: str) -> NLPResult:
    """Analyze job description text."""
    return get_analyzer().analyze(text)
