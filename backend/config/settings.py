from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    supabase_url: str
    supabase_jwks_url: str
    cors_origins: list[str] = ["https://localhost:5173"]


settings = Settings()
