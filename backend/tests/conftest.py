import os

# Settings are read at import time. Tests override the repositories, so nothing connects to these.
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://jobfit:jobfit@localhost:5432/jobfit")
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault(
    "SUPABASE_JWKS_URL",
    "https://example.supabase.co/auth/v1/.well-known/jwks.json",
)
