"""
Secure account initialization script for PS-1 Student Triage & Routing.

- Idempotently initializes the initial ADMIN account using environment variables
  (INIT_ADMIN_ID, INIT_ADMIN_EMAIL, INIT_ADMIN_NAME, INIT_ADMIN_PASSWORD) or
  cryptographically random values generated via Python `secrets`.
- Optionally initializes one DEPARTMENT_STAFF account per active department when
  INIT_DEMO_STAFF=true (or --with-staff is passed), also with random temporary
  passwords generated at runtime.
- Never hardcodes passwords in source code and never logs credentials to database
  tables or files.
"""

import argparse
import os
from pathlib import Path
import secrets
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.department import Department, DepartmentMembership
from app.models.enums import UserRole
from app.models.user import User


def _generate_strong_password(prefix: str) -> str:
    return f"{prefix}!{secrets.token_urlsafe(12)}9z"


def initialize_admin_account(
    db: Session,
    *,
    force_new_id: bool = False,
) -> tuple[str, str, str] | None:
    """
    Create the initial ADMIN account idempotently.
    Returns (login_id, email, plaintext_initial_password) ONLY when newly created;
    returns None if an Admin account already exists (or INIT_ADMIN_ID already exists).
    """
    env_id = os.getenv("INIT_ADMIN_ID", "").strip()
    env_email = os.getenv("INIT_ADMIN_EMAIL", "").strip().lower()
    env_name = os.getenv("INIT_ADMIN_NAME", "System Administrator").strip()
    env_password = os.getenv("INIT_ADMIN_PASSWORD", "").strip()

    if env_id:
        existing_by_id = db.scalar(
            select(User).where(func.lower(User.university_id) == env_id.lower())
        )
        if existing_by_id:
            return None
    elif not force_new_id:
        existing_admin = db.scalar(select(User).where(User.role == UserRole.ADMIN))
        if existing_admin:
            return None

    suffix = secrets.token_hex(3).upper()
    login_id = env_id or f"ADM-{suffix}"
    email = env_email or f"admin.{suffix.lower()}@university.example.edu"
    plaintext_password = env_password or _generate_strong_password("Adm")

    existing_email = db.scalar(select(User).where(func.lower(User.email) == email))
    if existing_email:
        return None

    admin_user = User(
        university_id=login_id,
        email=email,
        full_name=env_name,
        password_hash=hash_password(plaintext_password),
        role=UserRole.ADMIN,
        is_active=True,
        auth_provider="local",
    )
    db.add(admin_user)
    db.commit()
    return (login_id, email, plaintext_password)


def initialize_department_staff_accounts(
    db: Session,
    *,
    force_new: bool = False,
) -> list[tuple[str, str, str, str]]:
    """
    Idempotently create one DEPARTMENT_STAFF account per active department that does
    not yet have an active staff member (or when force_new=True, create fresh
    generated staff accounts).
    Returns list of (department_code, login_id, email, temporary_password) for newly created accounts.
    """
    created: list[tuple[str, str, str, str]] = []
    departments = db.scalars(
        select(Department).where(Department.is_active.is_(True)).order_by(Department.code.asc())
    ).all()

    for dept in departments:
        if not force_new:
            existing_member = db.scalar(
                select(DepartmentMembership.id)
                .join(User, User.id == DepartmentMembership.user_id)
                .where(
                    DepartmentMembership.department_id == dept.id,
                    DepartmentMembership.is_active.is_(True),
                    User.role == UserRole.DEPARTMENT_STAFF,
                )
            )
            if existing_member:
                continue

        suffix = secrets.token_hex(2).upper()
        short_code = "".join(part[0] for part in dept.code.split("_"))[:4]
        login_id = f"STF-{short_code}-{suffix}"
        email = f"staff.{dept.code.lower()}.{suffix.lower()}@university.example.edu"
        temp_password = _generate_strong_password("Stf")

        staff_user = User(
            university_id=login_id,
            email=email,
            full_name=f"{dept.name} Staff",
            password_hash=hash_password(temp_password),
            role=UserRole.DEPARTMENT_STAFF,
            is_active=True,
            auth_provider="local",
        )
        db.add(staff_user)
        db.flush()

        db.add(
            DepartmentMembership(
                department_id=dept.id,
                user_id=staff_user.id,
                title=f"{dept.name} Advisor",
                is_lead=True,
                is_active=True,
            )
        )
        created.append((dept.code, login_id, email, temp_password))

    db.commit()
    return created


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Idempotently initialize Admin and optional Department Staff accounts."
    )
    parser.add_argument(
        "--with-staff",
        action="store_true",
        help="Also generate initial Department Staff accounts with random temporary passwords.",
    )
    parser.add_argument(
        "--force-new-admin",
        action="store_true",
        help="Create a new unique Admin account even if an Admin already exists.",
    )
    parser.add_argument(
        "--force-new-staff",
        action="store_true",
        help="Create new Department Staff accounts for each active department.",
    )
    args = parser.parse_args()

    include_staff = args.with_staff or os.getenv("INIT_DEMO_STAFF", "").lower() == "true"

    with SessionLocal() as db:
        admin_creds = initialize_admin_account(db, force_new_id=args.force_new_admin)
        if admin_creds:
            login_id, email, pwd = admin_creds
            print(f"[ADMIN CREATED] login_id={login_id} email={email} initial_password={pwd}")
        else:
            print("[ADMIN SKIPPED] Admin account already initialized.")

        if include_staff:
            staff_list = initialize_department_staff_accounts(
                db, force_new=args.force_new_staff
            )
            if staff_list:
                for dept_code, login_id, email, temp_pwd in staff_list:
                    print(
                        f"[STAFF CREATED] dept={dept_code} login_id={login_id} "
                        f"email={email} temp_password={temp_pwd}"
                    )
            else:
                print("[STAFF SKIPPED] Active staff already exist for all departments.")


if __name__ == "__main__":
    main()
