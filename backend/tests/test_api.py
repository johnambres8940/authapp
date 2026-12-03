import pytest
from fastapi.testclient import TestClient

from app import limits
from app.database import SessionLocal
from app.main import app
from app.models import User
from app.mongo_client import get_profiles
from app.redis_client import get_redis

from .conftest import GOOD, auth, login


# ---------------- register ----------------
def test_register_creates_user_hash_and_profile(client, mongo):
    r = client.post("/api/auth/register", json=GOOD)
    assert r.status_code == 201
    with SessionLocal() as db:
        u = db.query(User).one()
    assert u.username == "John" and u.email == "john@example.com"      # email stored lowercase
    assert u.password_hash != "secret123" and u.password_hash.startswith("$2")   # bcrypt hash
    assert mongo.find_one({"user_id": u.id})["interests"] == []        # empty profile created


def test_register_duplicates_are_rejected_case_insensitively(registered):
    r = registered.post("/api/auth/register", json={**GOOD, "username": "JOHN", "email": "other@x.com"})
    assert r.status_code == 409
    r = registered.post("/api/auth/register", json={**GOOD, "username": "other", "email": "JOHN@example.com"})
    assert r.status_code == 409


@pytest.mark.parametrize(
    "change,text",
    [
        ({"username": "ab"}, "Username must be"),
        ({"username": "bad name!"}, "Username must be"),
        ({"email": "not-an-email"}, "valid email"),
        ({"password": "short", "confirm": "short"}, "Password must be"),
        ({"password": "x" * 73, "confirm": "x" * 73}, "Password must be"),
        ({"confirm": "different1"}, "do not match"),
    ],
)
def test_register_validation_limits(client, change, text):
    r = client.post("/api/auth/register", json={**GOOD, **change})
    assert r.status_code == 422
    assert text in r.json()["message"]


def test_register_missing_field(client):
    r = client.post("/api/auth/register", json={"username": "abc"})
    assert r.status_code == 422 and "required" in r.json()["message"]


def test_mongo_failure_removes_the_mysql_user(fake_redis):
    class Broken:
        def insert_one(self, *a, **k):
            raise RuntimeError("mongo down")

    from app.database import Base, engine

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_redis] = lambda: fake_redis
    app.dependency_overrides[get_profiles] = lambda: Broken()
    c = TestClient(app, raise_server_exceptions=False)
    r = c.post("/api/auth/register", json=GOOD)
    app.dependency_overrides.clear()
    assert r.status_code == 500 and r.json()["message"].startswith("Server error")
    with SessionLocal() as db:
        assert db.query(User).count() == 0          # no half-created account


# ---------------- login ----------------
@pytest.mark.parametrize("identity", ["john@example.com", "JOHN@EXAMPLE.COM", "john", "John", "JOHN"])
def test_login_by_email_or_username_any_case(registered, identity):
    r = login(registered, identity)
    assert r.status_code == 200
    body = r.json()
    assert len(body["token"]) == 64 and body["username"] == "John"


def test_login_wrong_password_and_unknown_user_look_the_same(registered):
    a = login(registered, "john", "wrongpass1")
    b = login(registered, "nobody", "wrongpass1")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"message": "Invalid credentials."}


def test_login_rate_limit_after_10_failures(registered):
    for _ in range(limits.LOGIN_MAX_FAILURES):
        assert login(registered, "john", "wrongpass1").status_code == 401
    r = login(registered, "john", "secret123")          # even the CORRECT password is blocked now
    assert r.status_code == 429


def test_failures_counter_has_15_minute_expiry(registered, fake_redis):
    login(registered, "john", "wrongpass1")
    keys = fake_redis.keys("loginfail:*")
    assert len(keys) == 1 and 0 < fake_redis.ttl(keys[0]) <= limits.LOGIN_WINDOW_SECONDS


def test_success_clears_failure_counter(registered, fake_redis):
    login(registered, "john", "wrongpass1")
    assert login(registered, "john").status_code == 200
    assert fake_redis.keys("loginfail:*") == []


# ---------------- sessions ----------------
def test_session_key_has_7_day_ttl_and_slides(registered, fake_redis):
    token = login(registered).json()["token"]
    key = f"session:{token}"
    assert fake_redis.get(key) is not None
    fake_redis.expire(key, 100)                              # pretend most of the time has passed
    assert registered.get("/api/profile", headers=auth(token)).status_code == 200
    assert fake_redis.ttl(key) > limits.SESSION_TTL_SECONDS - 5      # renewed to 7 days


@pytest.mark.parametrize("header", [None, "Bearer", "Bearer abc", "Token " + "a" * 64, "Bearer " + "g" * 64])
def test_profile_needs_a_valid_token(client, header):
    r = client.get("/api/profile", headers={"Authorization": header} if header else {})
    assert r.status_code == 401


def test_unknown_token_is_rejected(client):
    assert client.get("/api/profile", headers=auth("a" * 64)).status_code == 401


def test_logout_kills_the_token(registered):
    token = login(registered).json()["token"]
    assert registered.post("/api/auth/logout", headers=auth(token)).status_code == 200
    assert registered.get("/api/profile", headers=auth(token)).status_code == 401


def test_each_user_only_sees_their_own_profile(registered):
    registered.post("/api/auth/register", json={**GOOD, "username": "mary", "email": "mary@x.com"})
    t1 = login(registered, "john").json()["token"]
    t2 = login(registered, "mary").json()["token"]
    assert registered.get("/api/profile", headers=auth(t1)).json()["user"]["username"] == "John"
    assert registered.get("/api/profile", headers=auth(t2)).json()["user"]["username"] == "mary"


# ---------------- profile ----------------
def test_new_profile_is_empty_then_save_and_read(registered):
    token = login(registered).json()["token"]
    first = registered.get("/api/profile", headers=auth(token)).json()
    assert first["user"]["email"] == "john@example.com" and first["profile"]["interests"] == []

    body = {"name": "John A", "age": 21, "dob": "2004-05-06", "contact": "+91 98765 43210",
            "bio": "Hello <b>world</b>", "interests": ["coding", "music", "coding", "  ", "travel"]}
    assert registered.put("/api/profile", json=body, headers=auth(token)).status_code == 200
    p = registered.get("/api/profile", headers=auth(token)).json()["profile"]
    assert p["name"] == "John A" and p["age"] == 21 and p["dob"] == "2004-05-06"
    assert p["bio"] == "Hello world"                          # HTML tags removed
    assert p["interests"] == ["coding", "music", "travel"]    # duplicates and blanks removed


def test_profile_limits(registered):
    token = login(registered).json()["token"]
    h = auth(token)
    put = lambda **kw: registered.put("/api/profile", json=kw, headers=h)
    assert put(age=0).status_code == 422 and put(age=121).status_code == 422
    assert put(age=1).status_code == 200 and put(age=120).status_code == 200
    assert put(name="x" * 81).status_code == 422 and put(name="x" * 80).status_code == 200
    assert put(bio="x" * 501).status_code == 422 and put(bio="x" * 500).status_code == 200
    assert put(dob="2004-13-45").status_code == 422 and put(dob="05/06/2004").status_code == 422
    assert put(contact="abc").status_code == 422 and put(contact="12345").status_code == 422
    assert put(contact="1234567").status_code == 200
    assert put(age="").status_code == 200                     # empty age is allowed (becomes null)
    many = [f"i{n}" for n in range(30)]
    assert put(interests=many).status_code == 200
    got = registered.get("/api/profile", headers=h).json()["profile"]["interests"]
    assert len(got) == limits.INTERESTS_MAX_COUNT
    long_item = registered.put("/api/profile", json={"interests": ["x" * 50]}, headers=h)
    assert registered.get("/api/profile", headers=h).json()["profile"]["interests"] == ["x" * limits.INTEREST_MAX_LEN]
    assert long_item.status_code == 200


# ---------------- other limits and checks ----------------
def test_body_size_limit(client):
    big = {"username": "a" * (limits.MAX_BODY_BYTES + 10), "email": "a@b.co", "password": "x", "confirm": "x"}
    assert client.post("/api/auth/register", json=big).status_code == 413


def test_unknown_route_and_wrong_method_use_message_shape(client):
    assert client.get("/api/nothing").json() == {"message": "Not Found"}
    assert client.get("/api/auth/login").status_code == 405


def test_health_reports_each_database(client, fake_redis, mongo, monkeypatch):
    monkeypatch.setattr("app.main.get_redis", lambda: fake_redis)      # health() calls these directly
    monkeypatch.setattr("app.main.get_profiles", lambda: mongo)
    body = client.get("/api/health").json()
    assert body["mysql"] == "ok" and body["redis"] == "ok"
    assert "mongodb" in body
