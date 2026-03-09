"""
api.middleware.auth
====================
FastAPI dependency that validates a Supabase JWT.

Usage:
    from api.middleware.auth import require_user

    @router.get("/me")
    async def me(user=Depends(require_user)):
        return {"id": user.id, "email": user.email}
"""

from __future__ import annotations

import os
from functools import lru_cache

from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from supabase import create_client, Client

_bearer = HTTPBearer(auto_error=True)


@lru_cache(maxsize=1)
def _get_client() -> Client:
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_SERVICE_KEY", "")
    if not url or not key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in the environment."
        )
    return create_client(url, key)


async def require_user(
    credentials: HTTPAuthorizationCredentials = Security(_bearer),
):
    """
    Validate the Bearer JWT from the Authorization header using Supabase Auth.
    Returns the authenticated user object on success.
    Raises HTTP 401 on any failure.
    """
    token = credentials.credentials
    try:
        client  = _get_client()
        response = client.auth.get_user(token)
        if response.user is None:
            raise HTTPException(status_code=401, detail="Invalid or expired token.")
        return response.user
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=401,
            detail="Authentication failed. Please sign in again.",
        ) from exc
