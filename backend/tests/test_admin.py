import pytest
from tests.conftest import TestingSessionLocal
from app.models.user import User
from app.core.security import get_password_hash


@pytest.fixture(scope="module")
def admin_headers(client):
    db = TestingSessionLocal()
    admin = User(
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=get_password_hash("AdminPass123!"),
        is_admin=True,
    )
    db.add(admin)
    # Also seed a regular user to exercise admin controls
    regular = User(
        email="regular@example.com",
        full_name="Regular User",
        hashed_password=get_password_hash("RegularPass123!"),
        is_admin=False,
    )
    db.add(regular)
    db.commit()
    db.refresh(admin)
    token_resp = client.post("/api/auth/login", json={
        "email": "admin@example.com", "password": "AdminPass123!",
    })
    assert token_resp.status_code == 200
    token = token_resp.json()["access_token"]
    db.close()
    return {"Authorization": f"Bearer {token}"}


def test_admin_can_list_users(client, admin_headers):
    resp = client.get("/api/admin/users", headers=admin_headers)
    assert resp.status_code == 200
    emails = [u["email"] for u in resp.json()]
    assert "admin@example.com" in emails


def test_admin_stats(client, admin_headers):
    resp = client.get("/api/admin/stats", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_users"] >= 1
    assert "analyses_by_type" in data


def test_admin_toggle_active(client, admin_headers):
    resp = client.get("/api/admin/users", headers=admin_headers)
    target = next(u for u in resp.json() if u["email"] == "regular@example.com")
    resp = client.patch(f"/api/admin/users/{target['id']}/toggle-active", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False
    # restore
    resp = client.patch(f"/api/admin/users/{target['id']}/toggle-active", headers=admin_headers)
    assert resp.json()["is_active"] is True
