import os

# testing with a 32 bytes long key
os.environ["SUPABASE_URL"] = "https://test-project.supabase.co"
os.environ["SUPABASE_JWT_SECRET"] = "test-secret-that-is-at-least-32-bytes-long"

import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app.main import app

ISSUER = f"{os.environ['SUPABASE_URL']}/auth/v1"


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_token():
    def _make(**overrides):
        now = int(time.time())
        claims = {
            "sub": "123e4567-e89b-12d3-a456-426614174000",
            "email": "bryan@example.com",
            "aud": "authenticated",
            "iss": ISSUER,
            "iat": now,
            "exp": now + 3600,
        }
        claims.update(overrides)
        return jwt.encode(claims, os.environ["SUPABASE_JWT_SECRET"], algorithm="HS256")

    return _make
