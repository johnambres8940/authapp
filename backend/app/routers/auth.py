import logging

import redis
from fastapi import APIRouter, Depends, HTTPException, Request
from pymongo.collection import Collection
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import redis_client as rc
from ..database import get_db
from ..deps import get_token
from ..models import User
from ..mongo_client import get_profiles
from ..redis_client import get_redis
from ..schemas import LoginIn, LoginOut, MessageOut, RegisterIn
from ..security import DUMMY_HASH, hash_password, new_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])
log = logging.getLogger("uvicorn.error")


@router.post("/register", response_model=MessageOut, status_code=201)
def register(
    data: RegisterIn,
    db: Session = Depends(get_db),
    profiles: Collection = Depends(get_profiles),
):
    # 1. duplicate check (username is case-insensitive)
    exists = db.scalar(
        select(User.id).where(or_(func.lower(User.username) == data.username.lower(), User.email == data.email))
    )
    if exists:
        raise HTTPException(status_code=409, detail="Username or email already registered.")

    # 2. save the account in MySQL (the ORM sends a parameterised INSERT)
    user = User(username=data.username, email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:                       # two requests at the same moment: UNIQUE caught it
        db.rollback()
        raise HTTPException(status_code=409, detail="Username or email already registered.")

    # 3. create the empty profile in MongoDB. If this fails, undo step 2 so no half-created account remains.
    try:
        profiles.insert_one(
            {"user_id": user.id, "name": "", "age": None, "dob": "", "contact": "", "bio": "", "interests": []}
        )
    except Exception:
        log.exception("MongoDB insert failed, removing the new user")
        db.delete(user)
        db.commit()
        raise
    return {"message": "Registration successful. Please log in."}


@router.post("/login", response_model=LoginOut)
def login(
    data: LoginIn,
    request: Request,
    db: Session = Depends(get_db),
    r: redis.Redis = Depends(get_redis),
):
    ip = request.client.host if request.client else "unknown"

    # 1. rate limit: 10 failures per 15 minutes per IP + identity
    if rc.is_locked(r, ip, data.identity):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in 15 minutes.")

    # 2. find the user by email or username (case-insensitive)
    user = db.scalar(select(User).where(or_(User.email == data.identity, func.lower(User.username) == data.identity)))

    # 3. check the password (always run bcrypt, even for unknown users, so timing does not leak)
    ok = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not ok:
        rc.record_failure(r, ip, data.identity)
        raise HTTPException(status_code=401, detail="Invalid credentials.")

    # 4. success: forget failures, create the session in Redis
    rc.clear_failures(r, ip, data.identity)
    token = new_token()
    rc.create_session(r, token, user.id)
    return {"message": "Login successful.", "token": token, "username": user.username}


@router.post("/logout", response_model=MessageOut)
def logout(token: str = Depends(get_token), r: redis.Redis = Depends(get_redis)):
    rc.delete_session(r, token)                  # the token is dead immediately
    return {"message": "Logged out."}
