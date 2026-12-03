import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import limits
from .config import settings
from .database import Base, engine
from .mongo_client import get_profiles
from .redis_client import get_redis
from .routers import auth, profile

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the `users` table if it does not exist (database `authdb` must exist already).
    try:
        Base.metadata.create_all(bind=engine)
    except Exception:
        log.exception("Could not create tables. Check DATABASE_URL and that the database exists.")
    yield


app = FastAPI(title="Auth System API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    """Reject huge request bodies (limit in app/limits.py)."""
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > limits.MAX_BODY_BYTES:
        return JSONResponse({"message": "Request too large."}, status_code=413)
    return await call_next(request)


# ---- every error reply has the same shape: {"message": "..."} (the React app reads this) ----
@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"message": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    messages: list[str] = []
    for err in exc.errors():
        msg = str(err.get("msg", "Invalid input")).removeprefix("Value error, ")
        if err.get("type") == "missing":
            msg = f"{err['loc'][-1]} is required."
        if msg not in messages:
            messages.append(msg)
    return JSONResponse({"message": " ".join(messages) or "Invalid input."}, status_code=422)


@app.exception_handler(Exception)
async def server_error(request: Request, exc: Exception):
    log.exception("Unhandled error")
    return JSONResponse({"message": "Server error. Please try again."}, status_code=500)


app.include_router(auth.router)
app.include_router(profile.router)


@app.get("/api/health", tags=["system"])
def health():
    """Shows which of the three databases is reachable (handy when debugging deployment)."""
    result = {}
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        result["mysql"] = "ok"
    except Exception as e:
        result["mysql"] = f"error: {type(e).__name__}"
    try:
        get_redis().ping()
        result["redis"] = "ok"
    except Exception as e:
        result["redis"] = f"error: {type(e).__name__}"
    try:
        get_profiles().database.command("ping")
        result["mongodb"] = "ok"
    except Exception as e:
        result["mongodb"] = f"error: {type(e).__name__}"
    return result
