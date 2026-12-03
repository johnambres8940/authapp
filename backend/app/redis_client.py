"""Redis: login sessions and the failed-login counter."""
import redis

from . import limits
from .config import settings
from .security import sha256

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    """FastAPI dependency (tests replace it with a fake Redis)."""
    global _client
    if _client is None:
        _client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _client


# ---- sessions: key  session:<token>  ->  user id,  TTL 7 days (sliding) ----
def create_session(r: redis.Redis, token: str, user_id: int) -> None:
    r.setex(f"session:{token}", limits.SESSION_TTL_SECONDS, str(user_id))


def get_session_user(r: redis.Redis, token: str) -> int | None:
    uid = r.get(f"session:{token}")
    if uid is None:
        return None
    r.expire(f"session:{token}", limits.SESSION_TTL_SECONDS)   # sliding expiry
    return int(uid)


def delete_session(r: redis.Redis, token: str) -> None:
    r.delete(f"session:{token}")


# ---- rate limit: key  loginfail:<sha256(ip|identity)>  ->  counter, TTL 15 min ----
def _fail_key(ip: str, identity: str) -> str:
    return "loginfail:" + sha256(f"{ip}|{identity}")


def is_locked(r: redis.Redis, ip: str, identity: str) -> bool:
    return int(r.get(_fail_key(ip, identity)) or 0) >= limits.LOGIN_MAX_FAILURES


def record_failure(r: redis.Redis, ip: str, identity: str) -> None:
    key = _fail_key(ip, identity)
    if r.incr(key) == 1:                       # first failure starts the 15-minute window
        r.expire(key, limits.LOGIN_WINDOW_SECONDS)


def clear_failures(r: redis.Redis, ip: str, identity: str) -> None:
    r.delete(_fail_key(ip, identity))
