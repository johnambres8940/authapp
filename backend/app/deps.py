"""Reusable dependencies: who is calling? (replaces require_auth() from PHP)"""
import re

import redis
from fastapi import Depends, Header, HTTPException

from .redis_client import get_redis, get_session_user

_TOKEN = re.compile(r"^[a-f0-9]{64}$")


def get_token(authorization: str | None = Header(default=None)) -> str:
    """Reads  Authorization: Bearer <64 hex characters>."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization[7:].strip()
    if not _TOKEN.match(token):
        raise HTTPException(status_code=401, detail="Not authenticated")
    return token


def current_user_id(token: str = Depends(get_token), r: redis.Redis = Depends(get_redis)) -> int:
    """The user id ALWAYS comes from Redis, never from the request body or URL."""
    user_id = get_session_user(r, token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Session expired")
    return user_id
