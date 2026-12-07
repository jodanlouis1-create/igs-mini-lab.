import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database import ROOT, import_files

# Isolate the test identity and database from the local deployment.
PASSWORD = secrets.token_urlsafe(18)
salt = secrets.token_bytes(16)
os.environ.update(JWT_SECRET_KEY=secrets.token_hex(32), ADMIN_SALT=salt.hex(),
                  ADMIN_HASH=hashlib.scrypt(PASSWORD.encode(), salt=salt, n=16384, r=8, p=1).hex())
from main import app, database, secret


@pytest.fixture
def client(tmp_path):
    db = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    import_files([ROOT / "igs_data.csv"], db)
    def session():
        with Session(db) as connection:
            yield connection
    app.dependency_overrides[database] = session
    with TestClient(app) as api:
        yield api
    app.dependency_overrides.clear()
    db.dispose()


def headers(client):
    result = client.post("/token", data={"username": "admin", "password": PASSWORD})
    assert result.status_code == 200
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def test_login_and_profile(client):
    assert client.get("/users/me", headers=headers(client)).json() == {"username": "admin"}


def test_bad_password(client):
    assert client.post("/token", data={"username": "admin", "password": "wrong"}).status_code == 401


@pytest.mark.parametrize("path", ["/tracts/", "/tracts/06037102107", "/users/me"])
def test_login_required(client, path):
    assert client.get(path).status_code == 401


def test_list(client):
    rows = client.get("/tracts/", headers=headers(client)).json()
    assert len(rows) == len({row["census_tract"] for row in rows}) == 10


def test_detail(client):
    assert client.get("/tracts/06037102107", headers=headers(client)).json()["inclusion_score"] == 45


def test_unknown(client):
    assert client.get("/tracts/00000000000", headers=headers(client)).status_code == 404


def test_expired(client):
    token = jwt.encode({"sub": "admin", "exp": datetime.now(timezone.utc) - timedelta(seconds=5)}, secret, algorithm="HS256")
    assert client.get("/users/me", headers={"Authorization": "Bearer " + token}).status_code == 401


def test_second_csv(tmp_path):
    first = ROOT / "igs_data.csv"
    second = tmp_path / "more.csv"
    second.write_text(first.read_text() + "06000000001,50,50,50,50\n")
    db = create_engine("sqlite:///" + str(tmp_path / "dedup.db"))
    assert import_files([first, second], db) == 11
    assert import_files([first, second], db) == 0
