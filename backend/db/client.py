from __future__ import annotations

import os
from functools import lru_cache

from fastapi import HTTPException, status
from supabase import Client, create_client


@lru_cache(maxsize=1)
def get_db() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase is not configured",
        )
    return create_client(url, key)


class LazyDb:
    def __getattr__(self, name: str):
        return getattr(get_db(), name)


db = LazyDb()
