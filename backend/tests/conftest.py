import os
from urllib.parse import urlparse

import pytest

# These tests create/delete records. Never permit an accidental hosted target.
if target := os.environ.get("TEST_DATABASE_URL"):
    try:
        local = urlparse(target).hostname in {"localhost", "127.0.0.1", "::1"}
    except ValueError:
        local = False
    if not local:
        raise pytest.UsageError("TEST_DATABASE_URL must point to a disposable local database on a loopback host.")

# Override local credentials before settings load. Unit tests mock services;
# integration tests connect only through the explicit TEST_DATABASE_URL.
os.environ["DATABASE_URL"] = "postgresql://jobfit:jobfit@localhost:5432/jobfit"
os.environ["SUPABASE_URL"] = "https://example.supabase.co"
os.environ["SUPABASE_JWKS_URL"] = "https://example.supabase.co/auth/v1/.well-known/jwks.json"
os.environ["VOYAGE_API_KEY"] = ""
os.environ["JSEARCH_API_KEY"] = ""
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
