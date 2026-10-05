from typing import Annotated

from app.auth.dependencies import get_current_user
from app.auth.schemas import AuthenticatedUser
from fastapi import APIRouter, Depends

router = APIRouter(prefix="/api/auth", tags=["auth"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


@router.get("/me", response_model=AuthenticatedUser)
def read_current_user(user: CurrentUserDep) -> AuthenticatedUser:
    """Returns the authenticated user's identity from the Supabase token.
    THis helps in confirming the frontend to the backend auth flow works."""
    return user
