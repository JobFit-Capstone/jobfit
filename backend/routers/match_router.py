from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth.dependencies import get_current_profile_id
from database.session import get_sync_db
from dtos.match_dtos import (
    AnalysisDetail, AnalysisHistoryItem, JobMatch, KeywordEvidence,
    ManualAnalysisInput, RecommendationsResponse,
)
from libraries.jobs.requirements import compare_requirements
from libraries.resumes.feedback import resume_feedback
from libraries.resumes.sections import split_sections
from libraries.scoring.skills import EVIDENCE_SKILLS, keyword_excerpts
from dtos.job_dtos import JobOut
from repositories.match_repository import MatchRepository
from services.recommendation_service import RecommendationService
from services.manual_analysis_service import ManualAnalysisService, manual_analysis_service

router = APIRouter(prefix="/api/resumes", tags=["matches"])


def recommendation_service(db: Session = Depends(get_sync_db)) -> RecommendationService:
    return RecommendationService(MatchRepository(db))


@router.get("/{resume_id}/recommendations", response_model=RecommendationsResponse)
def recommendations(
    resume_id: UUID,
    limit: int = Query(20, ge=1, le=50),
    user_id: UUID = Depends(get_current_profile_id),
    service: RecommendationService = Depends(recommendation_service),
):
    return service.recommend(resume_id, user_id, limit)


@router.post("/{resume_id}/recommendations", response_model=RecommendationsResponse)
def save_recommendations(
    resume_id: UUID,
    limit: int = Query(20, ge=1, le=50),
    user_id: UUID = Depends(get_current_profile_id),
    service: RecommendationService = Depends(recommendation_service),
):
    return service.recommend(resume_id, user_id, limit, save=True)


@router.post("/{resume_id}/matches/{job_id}", response_model=JobMatch)
def match_selected_job(
    resume_id: UUID,
    job_id: UUID,
    user_id: UUID = Depends(get_current_profile_id),
    service: RecommendationService = Depends(recommendation_service),
):
    return service.match(resume_id, job_id, user_id)


@router.post("/{resume_id}/analyses", response_model=UUID, status_code=201)
def analyze_description(
    resume_id: UUID,
    payload: ManualAnalysisInput,
    user_id: UUID = Depends(get_current_profile_id),
    service: ManualAnalysisService = Depends(manual_analysis_service),
):
    return service.analyze_description(resume_id, user_id, payload.title, payload.description)


history_router = APIRouter(prefix="/api/analyses", tags=["matches"])

HISTORY_FIELDS = """
    matches.id, jobs.title, resumes.file_name AS filename, matches.overall_score,
           matches.keyword_score, matches.semantic_score, matches.matched_keywords,
           matches.missing_keywords, matches.created_at
"""
HISTORY_FROM = """
    FROM match_results AS matches
    JOIN jobs ON jobs.id = matches.job_id
    JOIN resumes ON resumes.id = matches.resume_id
    WHERE matches.user_id = :user_id
"""


@history_router.get("", response_model=list[AnalysisHistoryItem])
def analysis_history(
    limit: int | None = Query(None, ge=1, le=100, description="Return only the newest analyses"),
    user_id: UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    query = f"SELECT {HISTORY_FIELDS} {HISTORY_FROM} ORDER BY matches.created_at DESC, matches.id"
    params: dict[str, object] = {"user_id": user_id}
    if limit is not None:
        query += " LIMIT :limit"
        params["limit"] = limit
    return db.execute(text(query), params).mappings().all()


@history_router.get("/{analysis_id}", response_model=AnalysisDetail)
def analysis_detail(
    analysis_id: UUID,
    user_id: UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    query = f"""
        SELECT {HISTORY_FIELDS}, resumes.id AS resume_id,
               jobs.id AS job_id,
               jobs.description AS posting_text, resumes.raw_text AS resume_text,
               matches.recommendations AS score_details,
               (SELECT name FROM companies WHERE id = jobs.company_id) AS company_name
        {HISTORY_FROM} AND matches.id = :analysis_id
    """
    result = db.execute(
        text(query), {"user_id": user_id, "analysis_id": analysis_id}
    ).mappings().one_or_none()
    if result is None:
        raise HTTPException(404, "Analysis not found")

    matched = result["matched_keywords"] or []
    missing = result["missing_keywords"] or []
    posting_excerpts = keyword_excerpts(result["posting_text"], matched + missing)
    resume_excerpts = keyword_excerpts(result["resume_text"], matched)
    evidence = [
        KeywordEvidence(
            keyword=keyword,
            posting_excerpt=posting_excerpts.get(keyword.lower()),
            resume_excerpt=resume_excerpts.get(keyword.lower()) if keyword in matched else None,
        )
        for keyword in dict.fromkeys(matched + missing)
    ]
    sections = split_sections(result["resume_text"])
    vocabulary = tuple(dict.fromkeys((*EVIDENCE_SKILLS, *matched, *missing)))
    details = result.get("score_details")
    details = details if isinstance(details, dict) else {}
    return AnalysisDetail(
        **result,
        keyword_evidence=evidence,
        resume_feedback=resume_feedback(sections, result["posting_text"]),
        requirements=compare_requirements(result["posting_text"], result["resume_text"], sections, vocabulary),
        tfidf_score=details.get("tfidf_score"),
        scoring_version=details.get("scoring_version"),
        semantic_fallback_reason=details.get("semantic_fallback_reason"),
        target_job=JobOut(id=result["job_id"], title=result["title"],
                          company_name=result.get("company_name")) if result.get("job_id") else None,
    )
