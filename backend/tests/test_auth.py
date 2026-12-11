from fastapi.testclient import TestClient
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import User
from tests.conftest import login_and_get_headers


def test_student_login_by_university_id_and_email(client: TestClient) -> None:
    resp_uid = client.post(
        "/api/v1/auth/login",
        json={"identifier": "STU-1001", "password": "DemoPassword123!"},
    )
    assert resp_uid.status_code == 200
    data = resp_uid.json()
    assert data["token_type"] == "bearer"
    assert data["auth_mode"] == "local"
    assert data["user"]["university_id"] == "STU-1001"
    assert data["user"]["role"] == "STUDENT"

    # Verify JWT contains only minimal essential claims
    settings = get_settings()
    decoded = jwt.decode(
        data["access_token"],
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
    assert set(decoded.keys()) == {"sub", "role", "jti", "iat", "exp"}
    assert decoded["role"] == "STUDENT"

    # Login by email
    resp_email = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "alex.student@university.example.edu",
            "password": "DemoPassword123!",
        },
    )
    assert resp_email.status_code == 200
    assert resp_email.json()["user"]["university_id"] == "STU-1001"


def test_invalid_credentials_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "STU-1001", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401

    resp_unknown = client.post(
        "/api/v1/auth/login",
        json={"identifier": "UNKNOWN-999", "password": "DemoPassword123!"},
    )
    assert resp_unknown.status_code == 401


def test_auth_me_and_logout_revocation(client: TestClient) -> None:
    headers = login_and_get_headers(client, "STAFF-MH-01")

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    me_data = me_resp.json()
    assert me_data["role"] == "DEPARTMENT_STAFF"
    assert len(me_data["departments"]) == 1
    assert me_data["departments"][0]["department_code"] == "MENTAL_HEALTH"

    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    # Revoked token must no longer work
    me_after_logout = client.get("/api/v1/auth/me", headers=headers)
    assert me_after_logout.status_code == 401


def test_role_permissions_and_portal_separation(client: TestClient) -> None:
    student_headers = login_and_get_headers(client, "STU-1001")
    staff_headers = login_and_get_headers(client, "STAFF-MH-01")

    # Unauthenticated users cannot access Admin APIs or /auth/me
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/admin/departments").status_code == 401
    assert client.get("/api/v1/admin/users").status_code == 401
    assert client.post("/api/v1/admin/staff", json={}).status_code == 401

    # Student cannot access department dashboard or Admin APIs (create Admin/Staff)
    assert client.get("/api/v1/departments/me/cases", headers=student_headers).status_code == 403
    assert client.get("/api/v1/admin/departments", headers=student_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/admin/users",
            json={
                "university_id": "BAD-ADMIN",
                "email": "bad@university.example.edu",
                "full_name": "Bad Admin",
                "password": "StrongPassword123!",
                "role": "ADMIN",
            },
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/admin/staff",
            json={
                "full_name": "Bad Staff",
                "login_id": "BAD-STAFF",
                "email": "bad.staff@university.example.edu",
                "department_code": "MENTAL_HEALTH",
            },
            headers=student_headers,
        ).status_code
        == 403
    )

    # Department staff cannot create chat sessions or access Admin APIs
    assert (
        client.post("/api/v1/chat/sessions", json={"title": "Test"}, headers=staff_headers).status_code
        == 403
    )
    assert client.get("/api/v1/admin/users", headers=staff_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/admin/staff",
            json={
                "full_name": "Unauthorized Staff",
                "login_id": "UNAUTH-STF",
                "email": "unauth@university.example.edu",
                "department_code": "MENTAL_HEALTH",
            },
            headers=staff_headers,
        ).status_code
        == 403
    )

    # Portal role separation: Student cannot log in via Staff or Admin portal
    student_on_admin_portal = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "STU-1001",
            "password": "DemoPassword123!",
            "expected_role": "ADMIN",
        },
    )
    assert student_on_admin_portal.status_code == 403

    staff_on_student_portal = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "STAFF-MH-01",
            "password": "DemoPassword123!",
            "expected_role": "STUDENT",
        },
    )
    assert staff_on_student_portal.status_code == 403


def test_student_registration_privilege_rejection_and_argon2_storage(
    client: TestClient,
    db_session: Session,
) -> None:
    # Password mismatch rejected
    mismatch = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Neha Sharma",
            "email": "neha.sharma@university.example.edu",
            "student_id": "STU-2050",
            "password": "StrongPassword123!",
            "confirm_password": "DifferentPassword123!",
        },
    )
    assert mismatch.status_code == 422

    # Attempting to register as ADMIN or DEPARTMENT_STAFF is explicitly rejected
    for privileged_role in ("ADMIN", "DEPARTMENT_STAFF"):
        attempt = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Privilege Attempt",
                "email": f"priv.{privileged_role.lower()}@university.example.edu",
                "student_id": f"PRIV-{privileged_role}",
                "password": "StrongPassword123!",
                "confirm_password": "StrongPassword123!",
                "role": privileged_role,
            },
        )
        assert attempt.status_code == 422

    # Valid registration assigns STUDENT role
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Neha Sharma",
            "email": "Neha.Sharma@University.Example.Edu",
            "student_id": "STU-2050",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
        },
    )
    assert reg_resp.status_code == 201
    user_data = reg_resp.json()
    assert user_data["role"] == "STUDENT"
    assert user_data["email"] == "neha.sharma@university.example.edu"
    assert user_data["university_id"] == "STU-2050"

    # Password must be stored as an Argon2 hash, never plaintext
    db_user = db_session.scalar(
        select(User).where(User.university_id == "STU-2050")
    )
    assert db_user is not None
    assert db_user.password_hash.startswith("$argon2")
    assert db_user.password_hash != "StrongPassword123!"

    # Duplicate email rejected (case-insensitive)
    dup_email = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Another Student",
            "email": "neha.sharma@university.example.edu",
            "student_id": "STU-9991",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
        },
    )
    assert dup_email.status_code == 409

    # Duplicate Student ID rejected (case-insensitive)
    dup_id = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Another Student",
            "email": "other.student@university.example.edu",
            "student_id": "stu-2050",
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
        },
    )
    assert dup_id.status_code == 409

    # Newly registered student logs in via Student portal, verifies /auth/me, logs out, and re-logs in
    login_resp = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "neha.sharma@university.example.edu",
            "password": "StrongPassword123!",
            "expected_role": "STUDENT",
        },
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == user_data["id"]

    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    relogin_resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "STU-2050", "password": "StrongPassword123!"},
    )
    assert relogin_resp.status_code == 200
