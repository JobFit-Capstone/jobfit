from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth.dependencies import get_current_profile_id
from database.session import get_sync_db
from dtos.match_dtos import AnalysisHistoryItem, JobMatch, ManualAnalysisInput, RecommendationsResponse
from models.job import Job
from services.match_scoring_service import score_resume
from repositories.match_repository import MatchRepository
from services.recommendation_service import RecommendationService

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
    db: Session = Depends(get_sync_db),
):
    repository = MatchRepository(db)
    resume = repository.owned_resume(resume_id, user_id)
    if resume is None:
        raise HTTPException(404, "Resume not found")
    try:
        scores = score_resume(resume.raw_text, payload.description).to_dict()
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    job = Job(user_id=user_id, source_id=1, title=payload.title, description=payload.description)
    db.add(job)
    db.flush()
    return repository.save_scores(user_id, resume_id, job.id, scores, {"tfidf_score": scores["tfidf_score"]})


history_router = APIRouter(prefix="/api/analyses", tags=["matches"])

HISTORY_QUERY = """
    SELECT matches.id, jobs.title, resumes.file_name AS filename, matches.overall_score,
           matches.keyword_score, matches.semantic_score, matches.matched_keywords,
           matches.missing_keywords, matches.created_at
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
    query = HISTORY_QUERY + " ORDER BY matches.created_at DESC, matches.id"
    params: dict[str, object] = {"user_id": user_id}
    if limit is not None:
        query += " LIMIT :limit"
        params["limit"] = limit
    return db.execute(text(query), params).mappings().all()


@history_router.get("/{analysis_id}", response_model=AnalysisHistoryItem)
def analysis_detail(
    analysis_id: UUID,
    user_id: UUID = Depends(get_current_profile_id),
    db: Session = Depends(get_sync_db),
):
    result = db.execute(text(HISTORY_QUERY + " AND matches.id = :analysis_id"),
                        {"user_id": user_id, "analysis_id": analysis_id}).mappings().one_or_none()
    if result is None:
        raise HTTPException(404, "Analysis not found")
    return result
