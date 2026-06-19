from __future__ import annotations

from fastapi import Header, HTTPException, status

from db.client import get_db


async def get_current_user(authorization: str = Header(None)) -> dict:
    """Extract and verify Supabase JWT. Returns user dict or raises 401."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    token = authorization.split(" ", 1)[1]
    result = get_db().auth.get_user(token)
    if not result.user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return {"id": result.user.id, "email": result.user.email}


async def get_optional_user(authorization: str = Header(None)):
    """Returns user dict or None for endpoints that work logged-out too."""
    if not authorization:
        return None
    try:
        return await get_current_user(authorization)
    except HTTPException:
        return None
