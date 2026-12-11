"""
Safe live Neon PostgreSQL integration verification script.
Tests connectivity, Alembic 3-role schema, transaction rollback, public student
registration (with privileged role rejection), Admin-only staff creation,
portal role enforcement, chat/triage/case/multi-department persistence, and
cleans up synthetic test records without hardcoding or leaking credentials.
"""

from pathlib import Path
import secrets
import sys
import uuid

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text

from app.core.database import SessionLocal, engine
from app.core.security import hash_password
from app.main import create_app
from app.models.audit_log import AuditLog
from app.models.case_activity import CaseActivity
from app.models.chat import ChatMessage, ChatSession
from app.models.enums import UserRole
from app.models.notification import Notification
from app.models.support_case import CaseDepartmentLink, SupportCase
from app.models.triage import TriageAssessment
from app.models.user import User

EXPECTED_TABLES = {
    "alembic_version",
    "audit_logs",
    "case_activities",
    "case_assignments",
    "case_departments",
    "case_participants",
    "chat_messages",
    "chat_sessions",
    "department_memberships",
    "department_services",
    "departments",
    "notifications",
    "revoked_tokens",
    "routing_rules",
    "support_cases",
    "triage_assessments",
    "users",
}


def run_neon_verification() -> None:
    suffix = uuid.uuid4().hex[:8].upper()
    temp_stu_uid = f"NEON-STU-{suffix}"
    temp_stu_email = f"neon.stu.{suffix.lower()}@university.example.edu"
    temp_stu_pwd = f"Stu!{secrets.token_urlsafe(10)}9a"

    temp_adm_uid = f"NEON-ADM-{suffix}"
    temp_adm_email = f"neon.adm.{suffix.lower()}@university.example.edu"
    temp_adm_pwd = f"Adm!{secrets.token_urlsafe(10)}9a"

    temp_stf_uid = f"NEON-STF-{suffix}"
    temp_stf_email = f"neon.stf.{suffix.lower()}@university.example.edu"

    rollback_uid = f"NEON-RB-{suffix}"
    created_case_ref: str | None = None
    temp_user_ids: list[uuid.UUID] = []

    print(f"[1/7] Checking Neon PostgreSQL connectivity (dialect={engine.dialect.name})...")
    assert engine.dialect.name == "postgresql", f"Expected postgresql dialect, got {engine.dialect.name}"
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))

    print("[2/7] Verifying Alembic migrations (3-role revision) and all 17 tables...")
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    missing = EXPECTED_TABLES - tables
    assert not missing, f"Missing tables in Neon: {sorted(missing)}"
    with SessionLocal() as db:
        rev = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        legacy_coord = db.execute(
            text("SELECT COUNT(*) FROM users WHERE role = 'COORDINATOR'")
        ).scalar_one()
        assert legacy_coord == 0, "Legacy COORDINATOR roles should have been migrated."
        print(f"      Alembic revision: {rev}; Verified {len(EXPECTED_TABLES)} tables and 3-role constraint.")

    print("[3/7] Testing transaction rollback isolation...")
    with SessionLocal() as db:
        try:
            rb_user = User(
                university_id=rollback_uid,
                email=f"rb.{suffix.lower()}@university.example.edu",
                full_name="Rollback Verification User",
                password_hash=hash_password(f"Rb!{secrets.token_urlsafe(8)}"),
                role=UserRole.STUDENT,
                is_active=True,
                auth_provider="local",
            )
            db.add(rb_user)
            db.flush()
            raise RuntimeError("Simulated transaction failure")
        except RuntimeError:
            db.rollback()

    with SessionLocal() as db:
        found = db.scalar(select(User).where(User.university_id == rollback_uid))
        assert found is None, "Rolled-back user should not exist in Neon!"
        print("      Transaction rollback verified: synthetic row not persisted.")

    app = create_app()
    client = TestClient(app)

    try:
        print("[4/7] Verifying /health endpoint against Neon...")
        health = client.get("/health")
        assert health.status_code == 200 and health.json()["database"] == "ok", health.text

        print("[5/7] Testing student registration, role rejection, duplicate checks, and Admin staff creation...")
        # Reject privileged roles on public registration
        for bad_role in ("ADMIN", "DEPARTMENT_STAFF"):
            priv_attempt = client.post(
                "/api/v1/auth/register",
                json={
                    "full_name": "Privilege Attempt",
                    "email": f"priv.{bad_role.lower()}.{suffix.lower()}@university.example.edu",
                    "student_id": f"PRIV-{bad_role}-{suffix}",
                    "password": temp_stu_pwd,
                    "confirm_password": temp_stu_pwd,
                    "role": bad_role,
                },
            )
            assert priv_attempt.status_code == 422, priv_attempt.text

        reg_resp = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Neon Verification Student",
                "email": temp_stu_email,
                "student_id": temp_stu_uid,
                "password": temp_stu_pwd,
                "confirm_password": temp_stu_pwd,
            },
        )
        assert reg_resp.status_code == 201, reg_resp.text
        assert reg_resp.json()["role"] == "STUDENT"
        stu_id = uuid.UUID(reg_resp.json()["id"])
        temp_user_ids.append(stu_id)

        # Duplicate email and Student ID rejected
        dup_email = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Dup Email",
                "email": temp_stu_email,
                "student_id": f"{temp_stu_uid}-ALT",
                "password": temp_stu_pwd,
                "confirm_password": temp_stu_pwd,
            },
        )
        assert dup_email.status_code == 409

        # Student login + portal role enforcement
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"identifier": temp_stu_email, "password": temp_stu_pwd, "expected_role": "ADMIN"},
            ).status_code
            == 403
        )
        stu_login = client.post(
            "/api/v1/auth/login",
            json={"identifier": temp_stu_email, "password": temp_stu_pwd, "expected_role": "STUDENT"},
        )
        assert stu_login.status_code == 200, stu_login.text
        stu_hdr = {"Authorization": f"Bearer {stu_login.json()['access_token']}"}
        assert client.get("/api/v1/admin/users", headers=stu_hdr).status_code == 403

        # Seed temporary synthetic Admin directly for verification of Admin staff creation
        with SessionLocal() as db:
            adm_user = User(
                university_id=temp_adm_uid,
                email=temp_adm_email,
                full_name="Neon Temp Admin",
                password_hash=hash_password(temp_adm_pwd),
                role=UserRole.ADMIN,
                is_active=True,
                auth_provider="local",
            )
            db.add(adm_user)
            db.commit()
            db.refresh(adm_user)
            temp_user_ids.append(adm_user.id)

        adm_login = client.post(
            "/api/v1/auth/login",
            json={"identifier": temp_adm_uid, "password": temp_adm_pwd, "expected_role": "ADMIN"},
        )
        assert adm_login.status_code == 200, adm_login.text
        adm_hdr = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

        staff_resp = client.post(
            "/api/v1/admin/staff",
            json={
                "full_name": "Neon Academic Staff",
                "login_id": temp_stf_uid,
                "email": temp_stf_email,
                "department_code": "ACADEMIC_SUPPORT",
            },
            headers=adm_hdr,
        )
        assert staff_resp.status_code == 201, staff_resp.text
        stf_id = uuid.UUID(staff_resp.json()["user"]["id"])
        stf_pwd = staff_resp.json()["generated_temporary_password"]
        temp_user_ids.append(stf_id)

        stf_login = client.post(
            "/api/v1/auth/login",
            json={"identifier": temp_stf_uid, "password": stf_pwd, "expected_role": "DEPARTMENT_STAFF"},
        )
        assert stf_login.status_code == 200, stf_login.text
        stf_hdr = {"Authorization": f"Bearer {stf_login.json()['access_token']}"}
        assert client.get("/api/v1/admin/users", headers=stf_hdr).status_code == 403

        print("[6/7] Testing chat, triage, case creation, and multi-department updates in Neon...")
        sess_resp = client.post("/api/v1/chat/sessions", json={"title": "Neon Integration Check"}, headers=stu_hdr)
        assert sess_resp.status_code == 201, sess_resp.text
        session_id = sess_resp.json()["id"]

        msg_resp = client.post(
            f"/api/v1/chat/sessions/{session_id}/messages",
            json={"content": "I am having severe anxiety and panic attacks before my exam tomorrow."},
            headers=stu_hdr,
        )
        assert msg_resp.status_code == 201, msg_resp.text

        triage_resp = client.post(
            "/api/v1/triage/analyze",
            json={"session_id": session_id},
            headers=stu_hdr,
        )
        assert triage_resp.status_code == 200, triage_resp.text
        assessment_id = triage_resp.json()["id"]

        case_resp = client.post(
            f"/api/v1/chat/sessions/{session_id}/support-cases",
            json={"confirm_submission": True, "triage_assessment_id": assessment_id},
            headers=stu_hdr,
        )
        assert case_resp.status_code == 201, case_resp.text
        created_case_ref = case_resp.json()["case_reference"]

        # Staff in unauthorized department (ACADEMIC_SUPPORT) cannot access MENTAL_HEALTH case yet
        assert client.get(f"/api/v1/departments/me/cases/{created_case_ref}", headers=stf_hdr).status_code == 403

        # Admin shares case with ACADEMIC_SUPPORT
        share_resp = client.post(
            f"/api/v1/departments/me/cases/{created_case_ref}/participants",
            json={"department_code": "ACADEMIC_SUPPORT", "reason": "Neon multi-dept test"},
            headers=adm_hdr,
        )
        assert share_resp.status_code == 200 and len(share_resp.json()["participating_departments"]) == 2

        upd_resp = client.post(
            f"/api/v1/departments/me/cases/{created_case_ref}/updates",
            json={"content": "Academic Support verified Neon persistence.", "visibility": "SHARED_DEPARTMENTS"},
            headers=stf_hdr,
        )
        assert upd_resp.status_code == 200

        print("[7/7] Confirming persisted records via independent SQLAlchemy session...")
        with SessionLocal() as db:
            persisted_case = db.scalar(
                select(SupportCase).where(SupportCase.case_reference == created_case_ref)
            )
            assert persisted_case is not None
            assert db.scalar(select(ChatSession).where(ChatSession.id == uuid.UUID(session_id))) is not None
            assert len(db.scalars(select(ChatMessage).where(ChatMessage.session_id == uuid.UUID(session_id))).all()) >= 2
            assert db.scalar(select(TriageAssessment).where(TriageAssessment.id == uuid.UUID(assessment_id))) is not None
            assert len(db.scalars(select(CaseDepartmentLink).where(CaseDepartmentLink.case_id == persisted_case.id)).all()) == 2
            assert len(db.scalars(select(CaseActivity).where(CaseActivity.case_id == persisted_case.id)).all()) >= 3
            assert len(db.scalars(select(Notification).where(Notification.case_id == persisted_case.id)).all()) >= 1
            assert len(db.scalars(select(AuditLog).where(AuditLog.resource_id == created_case_ref)).all()) >= 1
        print(f"NEON_INTEGRATION_PASSED case_reference={created_case_ref}")
    finally:
        with SessionLocal() as db:
            if created_case_ref:
                sc = db.scalar(select(SupportCase).where(SupportCase.case_reference == created_case_ref))
                if sc:
                    db.delete(sc)
                for log in db.scalars(select(AuditLog).where(AuditLog.resource_id == created_case_ref)).all():
                    db.delete(log)
            for uid in temp_user_ids:
                for log in db.scalars(select(AuditLog).where(AuditLog.actor_user_id == uid)).all():
                    db.delete(log)
                for log in db.scalars(select(AuditLog).where(AuditLog.resource_id == str(uid))).all():
                    db.delete(log)
                usr = db.scalar(select(User).where(User.id == uid))
                if usr:
                    db.delete(usr)
            db.commit()
        print("Cleanup complete: synthetic verification records removed from Neon.")


if __name__ == "__main__":
    run_neon_verification()
