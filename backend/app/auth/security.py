import os

import jwt

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")

ISSUER = f"{SUPABASE_URL}/auth/v1"
_jwks_client = jwt.PyJWKClient(f"{ISSUER}/.well-known/jwks.json")


def verify_token(token: str) -> dict:
    """Verify a Supabase access token and return its claims.
    Raises jwt.PyJWTError (bad signature, expired, wrong audience/issuer).
    No need to issue/generate a secret key since the frontend does that for us with the sign up.
    """
    alg = jwt.get_unverified_header(token).get("alg")

    if alg == "HS256":
        if not SUPABASE_JWT_SECRET:
            raise jwt.InvalidTokenError("SUPABASE_JWT_SECRET not set")
        key, algorithms = SUPABASE_JWT_SECRET, ["HS256"]
    else:
        key = _jwks_client.get_signing_key_from_jwt(token).key
        algorithms = ["RS256", "ES256"]

    return jwt.decode(
        token,
        key,
        algorithms=algorithms,
        audience="authenticated",
        issuer=ISSUER,
    )
