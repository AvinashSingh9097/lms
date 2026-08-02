import os
import tempfile

# These must be set BEFORE any `app.*` module is imported anywhere (including by
# other fixtures below), since app.core.config reads them once at import time.
_tmp_db_fd, _tmp_db_path = tempfile.mkstemp(suffix=".db")
os.close(_tmp_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db_path}"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-real-use"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "15"
os.environ["REFRESH_TOKEN_EXPIRE_DAYS"] = "7"
os.environ["INVITATION_EXPIRE_DAYS"] = "7"

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def _reset_db():
    """Every test gets a completely fresh schema - tests never leak state into each other."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def register_first_admin(client: TestClient, username="admin1", password="pass123") -> dict:
    resp = client.post(
        "/auth/bootstrap-admin",
        json={"username": username, "email": f"{username}@test.com", "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def login(client: TestClient, username: str, password: str) -> dict:
    resp = client.post("/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def create_institution(client: TestClient, admin_token: str, name="Acme University") -> dict:
    resp = client.post(
        "/institutions",
        headers=auth_header(admin_token),
        json={"name": name, "description": "test institution"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def invite(client: TestClient, inviter_token: str, email: str, role: str, institution_id=None) -> dict:
    payload = {"email": email, "role": role}
    if institution_id is not None:
        payload["institution_id"] = institution_id
    resp = client.post("/invitations", headers=auth_header(inviter_token), json=payload)
    return resp


def accept_invite(client: TestClient, token: str, username: str, password="pass123") -> dict:
    resp = client.post(
        "/auth/accept-invite",
        json={"token": token, "username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()
