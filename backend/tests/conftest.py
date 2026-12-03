"""Test setup: real FastAPI app, but SQLite instead of MySQL, fakeredis instead of Redis,
mongomock instead of MongoDB. No Docker needed to run the tests."""
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"     # must be set BEFORE importing the app

import fakeredis
import mongomock
import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.mongo_client import get_profiles
from app.redis_client import get_redis


@pytest.fixture()
def fake_redis():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture()
def mongo():
    return mongomock.MongoClient().authdb.profiles


@pytest.fixture()
def client(fake_redis, mongo):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_redis] = lambda: fake_redis
    app.dependency_overrides[get_profiles] = lambda: mongo
    yield TestClient(app)
    app.dependency_overrides.clear()


GOOD = {"username": "John", "email": "John@Example.com", "password": "secret123", "confirm": "secret123"}


@pytest.fixture()
def registered(client):
    r = client.post("/api/auth/register", json=GOOD)
    assert r.status_code == 201
    return client


def login(client, identity="john@example.com", password="secret123"):
    return client.post("/api/auth/login", json={"identity": identity, "password": password})


def auth(token):
    return {"Authorization": f"Bearer {token}"}
