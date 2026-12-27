import pytest


def test_register_success(client):
    resp = client.post("/api/auth/register", json={
        "email": "new@example.com",
        "full_name": "New User",
        "password": "Password123!",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "new@example.com"


def test_register_duplicate_email(client, test_user):
    resp = client.post("/api/auth/register", json={
        "email": "test@example.com",
        "full_name": "Duplicate",
        "password": "Password123!",
    })
    assert resp.status_code == 400


def test_login_success(client, test_user):
    resp = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "TestPass123!",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    resp = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "WrongPassword",
    })
    assert resp.status_code == 401


def test_get_me(client, auth_headers):
    resp = client.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "test@example.com"


def test_get_me_unauthenticated(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 403


def test_update_me(client, auth_headers):
    resp = client.put("/api/auth/me", json={"full_name": "Updated Name"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated Name"


def test_change_password(client, auth_headers):
    resp = client.post("/api/auth/change-password", json={
        "current_password": "TestPass123!",
        "new_password": "NewPass456!",
    }, headers=auth_headers)
    assert resp.status_code == 200
