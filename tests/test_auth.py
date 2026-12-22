"""Unit & integration tests for authentication, hashing, and RBAC."""

from models import User
from tests.conftest import login_as


def test_password_hashing_never_plaintext(app):
    with app.app_context():
        admin = User.query.filter_by(email="admin@medicare.local").first()
        assert admin is not None
        assert admin.password_hash != "Admin@123"
        assert admin.check_password("Admin@123") is True
        assert admin.check_password("wrong-password") is False


def test_register_login_logout_patient(client):
    reg = client.post("/api/auth/register", json={
        "full_name": "Test Patient One",
        "email": "new.patient@test.local",
        "phone": "+91 98450 99001",
        "password": "Password@123",
        "gender": "Female",
        "blood_group": "B+",
    })
    assert reg.status_code == 201
    data = reg.get_json()
    assert data["success"] is True
    assert data["user"]["role"] == "patient"
    assert data["redirect_url"].startswith("/patient")

    # Duplicate email blocked
    dup = client.post("/api/auth/register", json={
        "full_name": "Dup Patient",
        "email": "new.patient@test.local",
        "password": "Password@123",
    })
    assert dup.status_code == 400

    # Logout and verify protected API returns 401
    client.post("/api/auth/logout")
    me = client.get("/api/auth/me")
    assert me.status_code == 401

    # Invalid login rejected
    bad = login_as(client, "new.patient@test.local", "WrongPass")
    assert bad.status_code == 401

    # Valid login succeeds
    ok = login_as(client, "new.patient@test.local", "Password@123")
    assert ok.status_code == 200


def test_rbac_blocks_unauthorized_roles(client):
    # Patient cannot access admin or doctor APIs
    login_as(client, "aarav.patel@medicare.local", "Patient@123")
    assert client.get("/api/admin/stats").status_code == 403
    assert client.get("/api/doctor/dashboard").status_code == 403
    assert client.get("/admin/dashboard").status_code == 403

    # Receptionist cannot access admin-only user toggles or doctor clinical records
    client.post("/api/auth/logout")
    login_as(client, "reception@medicare.local", "Staff@123")
    assert client.get("/api/admin/users").status_code == 403
    assert client.post("/api/doctor/records", json={"diagnosis": "x"}).status_code == 403
    # Receptionist CAN access receptionist dashboard
    assert client.get("/api/receptionist/dashboard").status_code == 200
