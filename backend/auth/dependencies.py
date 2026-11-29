from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from jwt.exceptions import ExpiredSignatureError, PyJWKClientConnectionError, PyJWTError

from config.settings import settings
from libraries.request_timing import timed_stage

SUPABASE_JWKS_URL = settings.supabase_jwks_url

security = HTTPBearer()

# Caches the signing keys and supports key rotation.
jwks_client = PyJWKClient(SUPABASE_JWKS_URL)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


# Plain def, not async: PyJWKClient fetches keys with blocking I/O, so FastAPI runs this in a threadpool
def get_current_profile_id(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UUID:
    with timed_stage("authentication"):
        token = credentials.credentials
        try:
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key,
                algorithms=["ES256"],
                audience="authenticated",
                issuer=f"{settings.supabase_url.rstrip('/')}/auth/v1",
                options={"require": ["exp", "aud", "sub", "iss"]},
            )
        except PyJWKClientConnectionError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Authentication is temporarily unavailable",
            )
        # Error details stay generic: the exception text describes why validation failed
        except ExpiredSignatureError:
            raise _unauthorized("Token has expired")
        except PyJWTError:
            raise _unauthorized("Invalid token")

        try:
            return UUID(payload["sub"])
        except ValueError:
            raise _unauthorized("Invalid token")
