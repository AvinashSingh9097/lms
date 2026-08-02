from tests.conftest import auth_header, login, register_first_admin


def test_bootstrap_admin_creates_first_user(client):
    data = register_first_admin(client)
    assert data["role"] == "admin"
    assert data["institution_id"] is None


def test_bootstrap_admin_fails_once_a_user_exists(client):
    register_first_admin(client)
    resp = client.post(
        "/auth/bootstrap-admin",
        json={"username": "admin2", "email": "admin2@test.com", "password": "pass123"},
    )
    assert resp.status_code == 400


def test_login_wrong_password_returns_401(client):
    register_first_admin(client, username="admin1", password="pass123")
    resp = client.post("/auth/login", data={"username": "admin1", "password": "wrongpass"})
    assert resp.status_code == 401


def test_login_returns_access_and_refresh_tokens(client):
    register_first_admin(client)
    tokens = login(client, "admin1", "pass123")
    assert "access_token" in tokens
    assert "refresh_token" in tokens


def test_access_token_works_on_protected_route(client):
    register_first_admin(client)
    tokens = login(client, "admin1", "pass123")
    resp = client.get("/users/me", headers=auth_header(tokens["access_token"]))
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin1"


def test_no_token_is_401(client):
    resp = client.get("/users/me")
    assert resp.status_code == 401


def test_refresh_rotates_and_old_refresh_token_is_rejected(client):
    register_first_admin(client)
    tokens = login(client, "admin1", "pass123")

    refreshed = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    reused = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert reused.status_code == 401


def test_logout_revokes_only_that_refresh_token(client):
    register_first_admin(client)
    tokens_a = login(client, "admin1", "pass123")
    tokens_b = login(client, "admin1", "pass123")

    logout_resp = client.post("/auth/logout", json={"refresh_token": tokens_a["refresh_token"]})
    assert logout_resp.status_code == 200

    # Device A's refresh token is dead now
    dead = client.post("/auth/refresh", json={"refresh_token": tokens_a["refresh_token"]})
    assert dead.status_code == 401

    # Device B's refresh token still works
    alive = client.post("/auth/refresh", json={"refresh_token": tokens_b["refresh_token"]})
    assert alive.status_code == 200


def test_logout_all_kills_every_outstanding_access_token_immediately(client):
    register_first_admin(client)
    tokens_a = login(client, "admin1", "pass123")
    tokens_b = login(client, "admin1", "pass123")

    # Both access tokens work before logout-all
    assert client.get("/users/me", headers=auth_header(tokens_a["access_token"])).status_code == 200
    assert client.get("/users/me", headers=auth_header(tokens_b["access_token"])).status_code == 200

    logout_all_resp = client.post("/auth/logout-all", headers=auth_header(tokens_b["access_token"]))
    assert logout_all_resp.status_code == 200

    # Neither access token works anymore, even though neither had expired
    assert client.get("/users/me", headers=auth_header(tokens_a["access_token"])).status_code == 401
    assert client.get("/users/me", headers=auth_header(tokens_b["access_token"])).status_code == 401

    # Refresh tokens are dead too
    assert client.post("/auth/refresh", json={"refresh_token": tokens_a["refresh_token"]}).status_code == 401

    # A brand new login still works fine
    fresh_tokens = login(client, "admin1", "pass123")
    assert client.get("/users/me", headers=auth_header(fresh_tokens["access_token"])).status_code == 200
