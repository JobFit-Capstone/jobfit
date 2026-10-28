"""
Scoring for JobFit.
Pure Python service: no API, database, or PDF dependency.
The caller provides text extracted by the resume-parsing component.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Temporary list of recognized technical skills.
# This vocabulary is used to identify skills in both the resume
# and job description.
#
# TODO: Replace or expand this approach once nlp_analyzer.py
# is implemented to support more comprehensive skill extraction.
DEFAULT_SKILLS = (
    "python", "c++", "java", "javascript", "typescript", "react", "node.js",
    "fastapi", "flask", "sql", "postgresql", "mysql", "docker", "aws",
    "azure", "git", "linux", "kubernetes", "pytest", "pandas",
    "scikit-learn", "machine learning", "nlp", "rest api", "ci/cd",
)

#Normalize resume or job description text.

#Removes unnecessary whitespace, including repeated spaces
#and line breaks, to prepare the text for analysis.
def _normalize(text: str) -> str:
    if not isinstance(text, str): # Validate that the input is a string.
        raise TypeError("resume_text and job_text must be strings")  
    return re.sub(r"\s+", " ", text).strip() # Replace repeated whitespace with a single space.
    
# Determine whether a specific skill appears in the text.

#Uses regular expressions to identify complete skill names
#rather than partial matches. For example, searching for
#Java should not match JavaScript.
def _skill_present(text: str, skill: str) -> bool:
    """Match full skill tokens; avoid 'java' matching 'JavaScript'."""
    escaped = re.escape(skill)  # Escape special characters in skill names such as C++.
    return re.search(r"(?<!\w)" + escaped + r"(?!\w)", text, flags=re.IGNORECASE) is not None # Search for the skill without matching surrounding word characters.


#Extract recognized technical skills from the provided text.

#Compares the text against the known skill vocabulary and
#Returns the identified skills.

def extract_skills(text: str, vocabulary: tuple[str, ...] = DEFAULT_SKILLS) -> list[str]:
    """Return normalized known skills found in text (sorted for stable output)."""
    return sorted({skill.lower() for skill in vocabulary if _skill_present(text, skill)})


#Calculate how many job-required skills appear in the resume.

#The score is based on the percentage of recognized job skills
#that are also present in the resume.
def keyword_score(resume_text: str, job_text: str,
                  vocabulary: tuple[str, ...] = DEFAULT_SKILLS) -> tuple[float, list[str], list[str]]:
    """Recall over job-required skills, not a general text overlap measure."""
    resume_skills = set(extract_skills(resume_text, vocabulary))
    required = set(extract_skills(job_text, vocabulary))
    matching = sorted(required & resume_skills)
    missing = sorted(required - resume_skills)
    # No recognized requirements: don't pretend the resume is a perfect match.
    score = 100.0 * len(matching) / len(required) if required else 0.0
    return round(score, 2), matching, missing

# Calculate text similarity using TF-IDF and cosine similarity.

 #TF-IDF assigns importance to terms based on their frequency
# in the documents. Cosine similarity measures how similar
# the resulting document vectors are.
def tfidf_score(resume_text: str, job_text: str) -> float:
    """Cosine similarity of TF-IDF vectors, scaled to [0, 100]."""
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    try:
        vectors = TfidfVectorizer(ngram_range=(1, 2)).fit_transform(
            [resume_text, job_text]
        )
    except ValueError:  # e.g. only punctuation or stop-sized tokens
        return 0.0
    return round(float(cosine_similarity(vectors[0], vectors[1])[0, 0]) * 100, 2)
    

# Calculate semantic similarity between a resume and job description.

 # Uses a sentence embedding model to compare the contextual
 # meaning of both documents rather than relying only on
 # matching keywords.
def semantic_score(resume_text: str, job_text: str, model) -> float:
    """Use an injected sentence-transformers-compatible model.

    Loading the model is the caller's responsibility, once per process.
    """
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    embeddings = model.encode([resume_text, job_text], normalize_embeddings=True)
    similarity = float(cosine_similarity([embeddings[0]], [embeddings[1]])[0, 0])
    return round(100 * max(0.0, min(1.0, similarity)), 2)



# Define the contribution of each scoring method.

# Each weight determines how much its corresponding scoring
# method contributes to the final match score.

# The combined weights must equal 1.0.
@dataclass(frozen=True)
class ScoringWeights:
    keyword: float = 0.4
    tfidf: float = 0.3
    semantic: float = 0.3

    def validate(self, semantic_enabled: bool) -> None:
        vals = (self.keyword, self.tfidf, self.semantic)
        if any(v < 0 for v in vals) or abs(sum(vals) - 1.0) > 1e-9:
            raise ValueError("Scoring weights must be nonnegative and sum to 1")
        if not semantic_enabled and self.semantic != 0:
            raise ValueError("Use semantic=0 and weights summing to 1 without a model")


@dataclass(frozen=True)
class MatchResult:
    overall_score: float
    keyword_score: float
    tfidf_score: float
    semantic_score: Optional[float]
    matching_skills: list[str]
    missing_skills: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def score_resume(
    resume_text: str,
    job_text: str,
    *,
    model=None,
    weights: Optional[ScoringWeights] = None,
    vocabulary: tuple[str, ...] = DEFAULT_SKILLS,
) -> MatchResult:
# Calculate consistent scoring outputs from plain-text inputs.

# For phase one, model=None uses weights (0.6 keyword, 0.4 TF-IDF, 0 semantic).
# With a provided sentence embedding model, the example weights are 0.4/0.3/0.3.
# Weights are illustrative and must be agreed on/validated by the JobFit team.
    
    resume_text, job_text = _normalize(resume_text), _normalize(job_text)
    if not resume_text or not job_text:
        raise ValueError("Resume and job description must both contain text")
    if weights is None:
        weights = ScoringWeights() if model is not None else ScoringWeights(0.6, 0.4, 0.0)
    weights.validate(semantic_enabled=model is not None)
    keywords, matching, missing = keyword_score(resume_text, job_text, vocabulary)
    tfidf = tfidf_score(resume_text, job_text)
    semantic = semantic_score(resume_text, job_text, model) if model is not None else None
    overall = weights.keyword * keywords + weights.tfidf * tfidf
    if semantic is not None:
        overall += weights.semantic * semantic

   
# Store the results of the resume-to-job matching process.

# Provides the overall match score, individual similarity scores,
 # and lists of matching and missing skills.
   
    return MatchResult(
        overall_score=round(overall, 2),
        keyword_score=keywords,
        tfidf_score=tfidf,
        semantic_score=semantic,
        matching_skills=matching,
        missing_skills=missing,
    )

