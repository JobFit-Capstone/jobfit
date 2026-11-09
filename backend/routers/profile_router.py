from uuid import UUID

from fastapi import APIRouter, Depends, status

from auth.dependencies import get_current_profile_id
from dtos.profile_dtos import ProfileResponse, ProfileUpdate
from services.profile_service import ProfileService, profile_service

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse, status_code=status.HTTP_200_OK)
async def get_profile(
    profile_id: UUID = Depends(get_current_profile_id),
    service: ProfileService = Depends(profile_service),
) -> ProfileResponse:
    return await service.get_profile(profile_id)


@router.patch("", response_model=ProfileResponse, status_code=status.HTTP_200_OK)
async def update_profile(
    request: ProfileUpdate,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ProfileService = Depends(profile_service),
) -> ProfileResponse:
    return await service.update_profile(profile_id, request)
