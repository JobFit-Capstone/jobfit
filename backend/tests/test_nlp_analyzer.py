"""Production spaCy extraction and shared-scoring regressions."""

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


def test_spacy_preserves_tfidf_semantic_and_weights(analyzer):
    resume = "Built Python3 and Postgres services."
    job = "Python and PostgreSQL services with Ruby and WebAssembly."
    from scripts.compare_skill_matchers import legacy_keyword_score

    original = MatchScoringService(keyword_scorer=legacy_keyword_score).score(resume, job, cosine_similarity=0.6)
    trial = MatchScoringService(keyword_scorer=analyzer.keyword_score).score(resume, job, cosine_similarity=0.6)
    assert original.keyword_score == 0
    assert trial.keyword_score == 50
    assert trial.matching_skills == ["postgresql", "python"]
    assert trial.missing_skills == ["ruby", "webassembly"]
    assert trial.tfidf_score == original.tfidf_score
    assert trial.semantic_score == original.semantic_score == 60
    assert trial.overall_score == round(0.4 * 50 + 0.3 * trial.tfidf_score + 0.3 * 60, 2)


def test_spacy_fallback_and_no_recognized_skills(analyzer):
    scores = MatchScoringService(keyword_scorer=analyzer.keyword_score).score("Python services", "Python Ruby services")
    assert scores.semantic_score is None
    assert scores.keyword_score == 50
    assert scores.overall_score == round(0.6 * 50 + 0.4 * scores.tfidf_score, 2)
    assert analyzer.keyword_score("Python", "friendly colleagues") == (0, [], [])


@pytest.mark.parametrize("resume,posting,matching,missing,score", [
    ("Python3 Postgres JS RESTful APIs", "Python PostgreSQL JavaScript REST APIs",
     ["javascript", "postgresql", "python", "rest api"], [], 100),
    ("Python Postgres", "Python PostgreSQL Ruby WebAssembly",
     ["postgresql", "python"], ["ruby", "webassembly"], 50),
    ("C++ GitHub Copilot", "C programming and GitHub", [], ["c", "github"], 0),
])
def test_live_scorer_uses_spacy_by_default(resume, posting, matching, missing, score):
    result = MatchScoringService().score(resume, posting)
    assert result.keyword_score == score
    assert result.matching_skills == matching
    assert result.missing_skills == missing


@pytest.mark.parametrize("text,keyword,expected", [
    ("Built services in Postgres.", "postgresql", "Built services in Postgres."),
    ("Used Reactivity.\nBuilt React.js interfaces.", "react", "Built React.js interfaces."),
    ("GitHub Copilot", "github", None),
    ("Go the extra mile.", "go", None),
    ("Built services in Go.", "go", "Built services in Go."),
    ("Degree in Computer Science.", "computer science", "Degree in Computer Science."),
])
def test_evidence_quotes_canonical_skill_aliases(text, keyword, expected):
    from libraries.scoring.skills import keyword_excerpt

    assert keyword_excerpt(text, keyword) == expected


def test_custom_vocabulary_preserves_aliases_and_unknown_canonical_phrases():
    from libraries.scoring.skills import extract_skills

    assert extract_skills("Python3, GraphQL and Ruby", ("python", "graphql")) == ["graphql", "python"]
    assert extract_skills("Python", ()) == []


def test_bulk_excerpts_scan_with_full_product_context():
    from libraries.scoring.skills import keyword_excerpts

    assert keyword_excerpts("GitHub Copilot\nBuilt with Postgres and Python3.",
                            ["github", "github copilot", "postgresql", "python"]) == {
        "github": None, "github copilot": "GitHub Copilot",
        "postgresql": "Built with Postgres and Python3.", "python": "Built with Postgres and Python3.",
    }
