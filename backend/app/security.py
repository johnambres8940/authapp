"""Password hashing (bcrypt) and random token creation."""
import hashlib
import secrets

import bcrypt

from . import limits


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")  # cost 12 by default


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except ValueError:
        return False


# A real bcrypt hash of a random value. Used when the user does not exist, so that
# "unknown user" takes the same time as "wrong password" (stops username guessing by timing).
DUMMY_HASH = hash_password(secrets.token_hex(8))


def new_token() -> str:
    return secrets.token_hex(limits.TOKEN_BYTES)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
