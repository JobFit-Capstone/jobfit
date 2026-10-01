from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

CurrentUser = Annotated[dict, Depends(get_current_user)]


@router.get("/me")
def read_current_user(user: CurrentUser) -> dict:
    """Returns the authenticated user's identity from the Supabase token.
    THis helps in confirming the frontend to the backend auth flow works."""
    return user
