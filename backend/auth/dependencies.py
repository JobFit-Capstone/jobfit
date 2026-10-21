from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

import jwt
from jwt import PyJWKClient
from jwt.exceptions import ExpiredSignatureError, PyJWKClientConnectionError, PyJWTError

from uuid import UUID

from config.settings import settings

SUPABASE_PROJECT_URL = settings.supabase_project_url
JWKS_URL = f"{SUPABASE_PROJECT_URL}/auth/v1/.well-known/jwks.json"

security = HTTPBearer()

# Caches the key set and refetches on an unknown kid (rate limited), which picks up key rotation
jwks_client = PyJWKClient(JWKS_URL)

def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"}
    )

# Plain def, not async: PyJWKClient fetches keys with blocking I/O, so FastAPI runs this in a threadpool
def get_current_profile_id(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> UUID:
    token = credentials.credentials
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=["ES256"],
            audience="authenticated",
            options={"require": ["exp", "aud", "sub"]}
        )
    except PyJWKClientConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is temporarily unavailable"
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
