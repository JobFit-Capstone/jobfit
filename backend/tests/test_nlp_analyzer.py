"""Optional trial regressions; install requirements-nlp.txt to run these."""

import importlib.util
import subprocess
import sys

import pytest

from app.analysis.nlp_analyzer import NLPAnalyzer, _normalize_text
from services.match_scoring_service import MatchScoringService


def test_module_import_does_not_require_or_initialize_spacy():
    subprocess.run([sys.executable, "-c", "import sys; sys.modules['spacy'] = None; "
                    "import app.analysis.nlp_analyzer; assert 'spacy.matcher' not in sys.modules"], check=True)


@pytest.fixture(scope="module")
def analyzer():
    if importlib.util.find_spec("spacy") is None:
        pytest.skip("Optional spaCy trial dependency not installed; install requirements-nlp.txt")
    return NLPAnalyzer()


@pytest.mark.parametrize("text, expected", [
    ("C++ C# cpp C sharp", ["c#", "c++"]),
    ("C programming and C language", ["c"]),
    ("An assembly line and a torch flashlight", []),
    ("Assembly language and PyTorch", ["assembly", "pytorch"]),
    ("Postgres React.js Python3 JS", ["javascript", "postgresql", "python", "react"]),
    ("REST APIs and RESTful APIs", ["rest api"]),
    ("GitHub Copilot", ["github copilot"]),
    ("GitHub Copilot and GitHub repositories", ["github", "github copilot"]),
    ("I express ideas in spring and go the extra mile.", []),
    ("Back-end languages: Ruby, Python, Go, or C++.", ["c++", "go", "python", "ruby"]),
    ("Built services in Go.", ["go"]),
    ("Express.js, Spring Boot, PHP, MariaDB, JWT, bcrypt, Postman, Svelte, Golang, Ruby, Wasm",
     ["bcrypt", "express", "go", "jwt", "mariadb", "php", "postman", "ruby", "spring", "svelte", "webassembly"]),
    ("Python Python3 PYTHON", ["python"]),
    ("", []),
])
def test_skill_recognition(analyzer, text, expected):
    assert analyzer.extract_skills(text) == expected


def test_normalization_and_invalid_input():
    assert _normalize_text(" Python\n  React ") == "Python React"
    with pytest.raises(TypeError, match="must be a string"):
        _normalize_text(None)


def test_trial_changes_only_keyword_component_and_keeps_weights(analyzer):
    resume = "Built Python3 and Postgres services."
    job = "Python and PostgreSQL services with Ruby and WebAssembly."
    original = MatchScoringService().score(resume, job, cosine_similarity=0.6)
    trial = MatchScoringService(keyword_scorer=analyzer.keyword_score).score(resume, job, cosine_similarity=0.6)
    assert trial.keyword_score == 50
    assert trial.matching_skills == ["postgresql", "python"]
    assert trial.missing_skills == ["ruby", "webassembly"]
    assert trial.tfidf_score == original.tfidf_score
    assert trial.semantic_score == original.semantic_score == 60
    assert trial.overall_score == round(0.4 * 50 + 0.3 * trial.tfidf_score + 0.3 * 60, 2)


def test_trial_fallback_and_no_recognized_skills(analyzer):
    scores = MatchScoringService(keyword_scorer=analyzer.keyword_score).score("Python services", "Python Ruby services")
    assert scores.semantic_score is None
    assert scores.keyword_score == 50
    assert scores.overall_score == round(0.6 * 50 + 0.4 * scores.tfidf_score, 2)
    assert analyzer.keyword_score("Python", "friendly colleagues") == (0, [], [])
