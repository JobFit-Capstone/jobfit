import os

# Override local credentials before settings load. Unit tests mock services;
# integration tests connect only through the explicit TEST_DATABASE_URL.
os.environ["DATABASE_URL"] = "postgresql://jobfit:jobfit@localhost:5432/jobfit"
os.environ["SUPABASE_URL"] = "https://example.supabase.co"
os.environ["SUPABASE_JWKS_URL"] = "https://example.supabase.co/auth/v1/.well-known/jwks.json"
os.environ["VOYAGE_API_KEY"] = ""
os.environ["JSEARCH_API_KEY"] = ""
os.environ["ANTHROPIC_API_KEY"] = ""
