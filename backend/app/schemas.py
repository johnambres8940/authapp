"""Request/response shapes + validation. Pydantic checks every request BEFORE our code runs."""
import re
from datetime import date, datetime

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, field_validator, model_validator

from . import limits

_TAGS = re.compile(r"<[^>]*>")


def clean(value: str) -> str:
    """Like PHP clean(): remove HTML tags and trim spaces."""
    return _TAGS.sub("", value).strip()


# ---------------- Auth ----------------
class RegisterIn(BaseModel):
    username: str
    email: str
    password: str
    confirm: str

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        v = clean(v)
        if not (limits.USERNAME_MIN <= len(v) <= limits.USERNAME_MAX) or not re.match(limits.USERNAME_PATTERN, v):
            raise ValueError(
                f"Username must be {limits.USERNAME_MIN}-{limits.USERNAME_MAX} letters, numbers or underscores."
            )
        return v

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = clean(v).lower()
        try:
            validate_email(v, check_deliverability=False)
        except EmailNotValidError:
            raise ValueError("Enter a valid email address.")
        if len(v) > limits.EMAIL_MAX:
            raise ValueError("Enter a valid email address.")
        return v

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if len(v) < limits.PASSWORD_MIN or len(v.encode("utf-8")) > limits.PASSWORD_MAX_BYTES:
            raise ValueError(f"Password must be {limits.PASSWORD_MIN}-{limits.PASSWORD_MAX_BYTES} characters.")
        return v

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm:
            raise ValueError("Passwords do not match.")
        return self


class LoginIn(BaseModel):
    identity: str          # username OR email
    password: str

    @field_validator("identity")
    @classmethod
    def check_identity(cls, v: str) -> str:
        v = clean(v).lower()
        if not v or len(v) > limits.EMAIL_MAX:
            raise ValueError("Enter your username/email and password.")
        return v

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if not v or len(v) > 200:
            raise ValueError("Enter your username/email and password.")
        return v


class LoginOut(BaseModel):
    message: str
    token: str
    username: str


class MessageOut(BaseModel):
    message: str


# ---------------- Profile ----------------
class ProfileIn(BaseModel):
    name: str = ""
    age: int | None = None
    dob: str = ""
    contact: str = ""
    bio: str = ""
    interests: list[str] = []

    @field_validator("age", mode="before")
    @classmethod
    def empty_age(cls, v):
        return None if v in ("", None) else v

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        v = clean(v)
        if len(v) > limits.NAME_MAX:
            raise ValueError("Name too long.")
        return v

    @field_validator("age")
    @classmethod
    def check_age(cls, v: int | None) -> int | None:
        if v is not None and not (limits.AGE_MIN <= v <= limits.AGE_MAX):
            raise ValueError(f"Age must be {limits.AGE_MIN}-{limits.AGE_MAX}.")
        return v

    @field_validator("dob")
    @classmethod
    def check_dob(cls, v: str) -> str:
        v = clean(v)
        if v:
            try:
                date.fromisoformat(v)
            except ValueError:
                raise ValueError("Invalid date of birth.")
        return v

    @field_validator("contact")
    @classmethod
    def check_contact(cls, v: str) -> str:
        v = clean(v)
        if v and not re.match(limits.CONTACT_PATTERN, v):
            raise ValueError("Invalid contact number.")
        return v

    @field_validator("bio")
    @classmethod
    def check_bio(cls, v: str) -> str:
        v = clean(v)
        if len(v) > limits.BIO_MAX:
            raise ValueError(f"Bio max {limits.BIO_MAX} characters.")
        return v

    @field_validator("interests")
    @classmethod
    def check_interests(cls, items: list[str]) -> list[str]:
        out: list[str] = []
        for item in items:
            item = clean(item)[: limits.INTEREST_MAX_LEN]
            if item and item not in out:
                out.append(item)
        return out[: limits.INTERESTS_MAX_COUNT]


class ProfileOut(BaseModel):
    name: str = ""
    age: int | None = None
    dob: str = ""
    contact: str = ""
    bio: str = ""
    interests: list[str] = []


class UserOut(BaseModel):
    username: str
    email: str
    created_at: datetime | None = None


class ProfileResponse(BaseModel):
    user: UserOut
    profile: ProfileOut
