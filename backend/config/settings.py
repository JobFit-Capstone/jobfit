from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Ignore unrelated keys (e.g. API keys) in the shared backend .env file.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    supabase_url: str
    supabase_jwks_url: str
    # Server-only key with Storage administration rights; never expose via VITE_.
    supabase_service_role_key: SecretStr | None = None
    cors_origins: list[str] = ["http://localhost:5173"]

    voyage_api_key: SecretStr | None = None
    voyage_model: str = "voyage-4-lite"
    embedding_dim: int = 1024
    recommendation_search_mode: Literal["exact", "hnsw"] = "hnsw"
    recommendation_hnsw_ef_search: int = Field(default=400, ge=100, le=1000)
    jsearch_api_key: SecretStr | None = None

    # The AI resume editor is disabled when no key is set.
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-sonnet-5-5"

    # Per-user daily chat actions and per-action model budgets.
    ai_daily_chat_limit: int = Field(default=10, ge=1, le=200)
    ai_max_rounds: int = Field(default=6, ge=1, le=12)
    ai_max_tokens: int = Field(default=16000, ge=1000, le=64000)
    ai_max_total_output_tokens: int = Field(default=30000, ge=1000, le=200000)
    ai_max_total_input_tokens: int = Field(default=200000, ge=10000, le=2000000)

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = value.strip()
        if not url:
            raise ValueError("DATABASE_URL must not be empty")
        if url.startswith("postgres://"):
            return "postgresql://" + url.removeprefix("postgres://")
        return url

    @field_validator("embedding_dim")
    @classmethod
    def match_database_vector_size(cls, value: int) -> int:
        if value != 1024:
            raise ValueError(
                "embedding_dim must match the database vector(1024) column"
            )
        return value


settings = Settings()
