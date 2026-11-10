from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, StringConstraints


def _blank_to_none(value: object) -> object:
    # Clearing a form field sends "", which is stored as NULL.
    if isinstance(value, str):
        return value.strip() or None
    return value


def _valid_phone(value: str) -> str:
    digits = sum(character.isdigit() for character in value)
    if not 7 <= digits <= 15:
        raise ValueError("Phone number must contain 7 to 15 digits.")
    return value


def _valid_url(value: str) -> str:
    scheme, separator, rest = value.partition("://")
    host = rest.split("/", 1)[0]
    if scheme.lower() not in ("http", "https") or not separator or "." not in host or any(
        character.isspace() for character in value
    ):
        raise ValueError("Enter a full URL starting with http:// or https://.")
    return value


BlankToNone = BeforeValidator(_blank_to_none)

Name = Annotated[Annotated[str, StringConstraints(max_length=100)] | None, BlankToNone]
Phone = Annotated[
    Annotated[str, StringConstraints(max_length=30, pattern=r"^\+?[0-9 ().-]+$"), AfterValidator(_valid_phone)]
    | None,
    BlankToNone,
]
Location = Annotated[Annotated[str, StringConstraints(max_length=120)] | None, BlankToNone]
Url = Annotated[
    Annotated[str, StringConstraints(max_length=300), AfterValidator(_valid_url)] | None,
    BlankToNone,
]


class ProfileUpdate(BaseModel):
    # Email and full_name are not editable here: email belongs to Supabase Auth,
    # and full_name is derived from first_name and last_name.
    model_config = ConfigDict(extra="forbid")

    first_name: Name = None
    last_name: Name = None
    phone: Phone = None
    location: Location = None
    linkedin_url: Url = None
    portfolio_url: Url = None


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None
    full_name: str | None
    first_name: str | None
    last_name: str | None
    phone: str | None
    location: str | None
    linkedin_url: str | None
    portfolio_url: str | None
    created_at: datetime
    updated_at: datetime
