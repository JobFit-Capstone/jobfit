from uuid import UUID

from fastapi import Depends, HTTPException, status

from dtos.profile_dtos import ProfileResponse, ProfileUpdate
from models.profiles import Profile
from repositories.profile_repository import ProfileRepository, profile_repository


class ProfileService:
    def __init__(self, profile_repository: ProfileRepository):
        self.profile_repository = profile_repository

    async def get_profile(self, profile_id: UUID) -> ProfileResponse:
        return ProfileResponse.model_validate(await self._require_profile(profile_id))

    async def update_profile(self, profile_id: UUID, request: ProfileUpdate) -> ProfileResponse:
        profile = await self._require_profile(profile_id)
        # Only fields present in the request change, so a partial update keeps the rest.
        changes: dict[str, str | None] = request.model_dump(exclude_unset=True)
        if not changes:
            return ProfileResponse.model_validate(profile)

        if "first_name" in changes or "last_name" in changes:
            first_name = changes.get("first_name", profile.first_name)
            last_name = changes.get("last_name", profile.last_name)
            changes["full_name"] = " ".join(filter(None, (first_name, last_name))) or None

        updated = await self.profile_repository.update_profile(profile_id, changes)
        if updated is None:
            raise self._not_found()
        return ProfileResponse.model_validate(updated)

    async def _require_profile(self, profile_id: UUID) -> Profile:
        profile = await self.profile_repository.get_profile(profile_id)
        if profile is None:
            raise self._not_found()
        return profile

    @staticmethod
    def _not_found() -> HTTPException:
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")


def profile_service(
    profile_repository: ProfileRepository = Depends(profile_repository),
) -> ProfileService:
    return ProfileService(profile_repository)
