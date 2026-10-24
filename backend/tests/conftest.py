import os

# Settings load at import time; these placeholders keep tests independent of a
# developer's local database and Supabase project.
os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://jobfit:jobfit@localhost:5432/jobfit"
)
os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault(
    "SUPABASE_JWKS_URL",
    "https://example.supabase.co/auth/v1/.well-known/jwks.json",
)
