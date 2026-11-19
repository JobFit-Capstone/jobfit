import time
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jwt import PyJWKClient
from jwt.algorithms import ECAlgorithm
from jwt.exceptions import PyJWKClientConnectionError

from auth import dependencies
from auth.dependencies import get_current_profile_id
from config.settings import settings

JWKS_URL = "https://example.supabase.co/auth/v1/.well-known/jwks.json"


def make_signing_key(kid: str) -> tuple[ec.EllipticCurvePrivateKey, dict]:
    """An ES256 private key and its public JWK, like Supabase publishes."""
    private_key = ec.generate_private_key(ec.SECP256R1())
    public_jwk = ECAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    public_jwk["kid"] = kid
    return private_key, public_jwk


def make_token(private_key: ec.EllipticCurvePrivateKey, kid: str | None, **claims) -> str:
    """Passing a claim as None leaves it out of the token."""
    payload = {
        "sub": str(uuid4()),
        "aud": "authenticated",
        "exp": int(time.time()) + 3600,
        "iss": f"{settings.supabase_url.rstrip('/')}/auth/v1",
        **claims,
    }
    payload = {name: value for name, value in payload.items() if value is not None}
    headers = {"kid": kid} if kid else {}
    return jwt.encode(payload, private_key, algorithm="ES256", headers=headers)


class FakePyJWKClient(PyJWKClient):
    """Serves published_keys instead of calling Supabase, but keeps PyJWKClient's caching."""

    def __init__(self, keys: list[dict], cooldown_duration: float = 30):
        super().__init__(JWKS_URL, cooldown_duration=cooldown_duration)
        self.published_keys = keys
        self.fetch_count = 0

    def fetch_data(self) -> dict:
        self.fetch_count += 1
        data = {"keys": self.published_keys}
        if self.jwk_set_cache is not None:
            self.jwk_set_cache.put(data)
        self._last_successful_fetch = time.monotonic()
        return data


class UnreachablePyJWKClient(PyJWKClient):
    def fetch_data(self) -> dict:
        raise PyJWKClientConnectionError("Fail to fetch data from the url")


@pytest.fixture
def signing_key() -> tuple[ec.EllipticCurvePrivateKey, dict]:
    return make_signing_key("key-1")


@pytest.fixture
def jwks_client(monkeypatch, signing_key) -> FakePyJWKClient:
    client = FakePyJWKClient([signing_key[1]])
    monkeypatch.setattr(dependencies, "jwks_client", client)
    return client


def authenticate(token: str):
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    return get_current_profile_id(credentials)


def assert_rejected(token: str, status_code: int = 401) -> str:
    with pytest.raises(HTTPException) as exc_info:
        authenticate(token)
    assert exc_info.value.status_code == status_code
    return exc_info.value.detail


def test_valid_token_returns_profile_id(jwks_client, signing_key):
    profile_id = uuid4()
    token = make_token(signing_key[0], "key-1", sub=str(profile_id))
    assert authenticate(token) == profile_id


def test_keys_are_fetched_once(jwks_client, signing_key):
    authenticate(make_token(signing_key[0], "key-1"))
    authenticate(make_token(signing_key[0], "key-1"))
    assert jwks_client.fetch_count == 1


def test_rotated_key_is_picked_up_without_restart(monkeypatch, signing_key):
    jwks_client = FakePyJWKClient([signing_key[1]], cooldown_duration=0)
    monkeypatch.setattr(dependencies, "jwks_client", jwks_client)
    authenticate(make_token(signing_key[0], "key-1"))

    new_private_key, new_jwk = make_signing_key("key-2")
    jwks_client.published_keys = [signing_key[1], new_jwk]

    authenticate(make_token(new_private_key, "key-2"))
    assert jwks_client.fetch_count == 2


def test_unknown_kid_does_not_refetch_during_cooldown(jwks_client, signing_key):
    authenticate(make_token(signing_key[0], "key-1"))

    forged_private_key, _ = make_signing_key("forged")
    for _ in range(3):
        assert assert_rejected(make_token(forged_private_key, "forged")) == "Invalid token"
    assert jwks_client.fetch_count == 1


def test_token_signed_by_wrong_key_rejected(jwks_client):
    impostor_key, _ = make_signing_key("key-1")
    assert assert_rejected(make_token(impostor_key, "key-1")) == "Invalid token"


def test_expired_token_rejected(jwks_client, signing_key):
    token = make_token(signing_key[0], "key-1", exp=int(time.time()) - 60)
    assert assert_rejected(token) == "Token has expired"


@pytest.mark.parametrize("claims", [
    {"aud": "anon"}, {"aud": None}, {"exp": None},
    {"iss": None}, {"iss": "https://another-project.supabase.co/auth/v1"},
    {"iss": "https://example.supabase.co"},
])
def test_wrong_or_missing_claims_rejected(jwks_client, signing_key, claims):
    token = make_token(signing_key[0], "key-1", **claims)
    assert assert_rejected(token) == "Invalid token"


def test_missing_kid_rejected(jwks_client, signing_key):
    assert assert_rejected(make_token(signing_key[0], None)) == "Invalid token"


def test_malformed_token_rejected(jwks_client):
    assert assert_rejected("not-a-jwt") == "Invalid token"


@pytest.mark.parametrize("sub", [None, "", "not-a-uuid"])
def test_missing_or_invalid_sub_rejected(jwks_client, signing_key, sub):
    token = make_token(signing_key[0], "key-1", sub=sub)
    assert assert_rejected(token) == "Invalid token"


def test_unreachable_jwks_returns_503(monkeypatch, signing_key):
    monkeypatch.setattr(dependencies, "jwks_client", UnreachablePyJWKClient(JWKS_URL))
    assert_rejected(make_token(signing_key[0], "key-1"), status_code=503)
