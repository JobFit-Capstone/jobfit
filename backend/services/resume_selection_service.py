"""List a user's resumes and choose the one used for job matching."""

from uuid import UUID

from fastapi import Depends, HTTPException, status

from dtos.resume_dtos import ResumeListItem, ResumeListResponse
from repositories.profile_repository import ProfileRepository, profile_repository
from repositories.resume_repository import ResumeRepository, resume_repository


class ResumeSelectionService:
    def __init__(self, resume_repository: ResumeRepository, profile_repository: ProfileRepository):
        self.resume_repository = resume_repository
        self.profile_repository = profile_repository

    async def list_resumes(self, user_id: UUID) -> ResumeListResponse:
        resumes = await self.resume_repository.get_resumes_by_user(user_id)
        profile = await self.profile_repository.get_profile(user_id)
        chosen = profile.active_resume_id if profile else None
        ids = [resume.id for resume in resumes]
        # Resumes come newest first, so the newest stands in until the user picks one.
        active = chosen if chosen in ids else next(iter(ids), None)
        return ResumeListResponse(
            items=[
                ResumeListItem(
                    resume_id=resume.id,
                    filename=resume.file_name,
                    created_at=resume.created_at,
                )
                for resume in resumes
            ],
            active_resume_id=active,
        )

    async def set_active_resume(self, resume_id: UUID, user_id: UUID) -> None:
        # Held until commit, so a concurrent delete either finishes first (404)
        # or waits and then clears the choice through ON DELETE SET NULL.
        resume = await self.resume_repository.share_lock_owned_resume(resume_id, user_id)
        if resume is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found.")
        if not await self.profile_repository.set_active_resume(user_id, resume_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found.")


def resume_selection_service(
    resume_repository: ResumeRepository = Depends(resume_repository),
    profile_repository: ProfileRepository = Depends(profile_repository),
) -> ResumeSelectionService:
    return ResumeSelectionService(resume_repository, profile_repository)
