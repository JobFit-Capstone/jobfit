import os

# Settings are read at import time. Tests use placeholders and override their
# repository/auth dependencies, so they never connect to these services.
os.environ.setdefault(
    "DATABASE_URL", "postgresql://jobfit:jobfit@localhost:5432/jobfit"
)
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault(
    "SUPABASE_JWKS_URL",
    "https://example.supabase.co/auth/v1/.well-known/jwks.json",
)
