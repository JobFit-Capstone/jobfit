from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AuthenticatedUser(BaseModel):
    """Schema representing the currently authenticated user via Supabase access token."""

    id: UUID
    email: str | None = None
    phone: str | None = None
    role: str = "authenticated"

    user_metadata: dict[str, Any] = Field(default_factory=dict)
    app_metadata: dict[str, Any] = Field(default_factory=dict)
