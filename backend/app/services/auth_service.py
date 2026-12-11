from datetime import datetime, timezone
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ConflictError, PermissionDeniedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.department import DepartmentMembership
from app.models.enums import UserRole
from app.models.user import RevokedToken, User
from app.schemas.auth import (
    LoginRequest,
    StudentRegisterRequest,
    TokenResponse,
    UserDepartmentSummary,
    UserRead,
)
from app.services.audit_service import record_audit_event


def build_user_read(db: Session, user: User) -> UserRead:
    """Build UserRead schema including active department memberships."""
    memberships = db.scalars(
        select(DepartmentMembership)
        .options(joinedload(DepartmentMembership.department))
        .where(
            DepartmentMembership.user_id == user.id,
            DepartmentMembership.is_active.is_(True),
        )
    ).all()

    dept_summaries = [
        UserDepartmentSummary(
            department_id=m.department.id,
            department_code=m.department.code,
            department_name=m.department.name,
            title=m.title,
            is_lead=m.is_lead,
        )
        for m in memberships
        if m.department and m.department.is_active
    ]

    return UserRead(
        id=user.id,
        university_id=user.university_id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        auth_provider=user.auth_provider,
        last_login_at=user.last_login_at,
        departments=dept_summaries,
    )


def register_student(
    db: Session,
    payload: StudentRegisterRequest,
    ip_address: str | None = None,
) -> UserRead:
    """
    Register a new student account in Neon PostgreSQL.
    Public registration always assigns UserRole.STUDENT and hashes the password with Argon2.
    """
    normalized_email = payload.email.strip().lower()
    normalized_student_id = payload.student_id.strip()
    normalized_full_name = payload.full_name.strip()

    existing_email = db.scalar(
        select(User.id).where(func.lower(User.email) == normalized_email)
    )
    if existing_email:
        raise ConflictError("An account with this email address already exists.")

    existing_student_id = db.scalar(
        select(User.id).where(func.lower(User.university_id) == normalized_student_id.lower())
    )
    if existing_student_id:
        raise ConflictError("An account with this Student ID already exists.")

    user = User(
        university_id=normalized_student_id,
        email=normalized_email,
        full_name=normalized_full_name,
        password_hash=hash_password(payload.password),
        role=UserRole.STUDENT,
        is_active=True,
        auth_provider="local",
    )
    db.add(user)

    try:
        db.flush()
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="AUTH_STUDENT_REGISTERED",
            resource_type="user",
            resource_id=str(user.id),
            status="SUCCESS",
            ip_address=ip_address,
            details={"role": UserRole.STUDENT.value},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "An account with this email address or Student ID already exists."
        ) from exc

    db.refresh(user)
    return build_user_read(db, user)


def authenticate_local_user(
    db: Session,
    payload: LoginRequest,
    ip_address: str | None = None,
) -> TokenResponse:
    """
    Local credential authentication for the hackathon prototype.
    Separated cleanly from future University SSO (auth_provider == 'sso').
    """
    settings = get_settings()
    identifier = payload.identifier.strip()
    identifier_lower = identifier.lower()

    user = db.scalar(
        select(User).where(
            or_(
                func.lower(User.email) == identifier_lower,
                func.lower(User.university_id) == identifier_lower,
            )
        )
    )

    if not user or user.auth_provider != "local":
        record_audit_event(
            db,
            actor_user_id=None,
            action="AUTH_LOGIN_FAILED",
            resource_type="user",
            resource_id=None,
            status="FAILURE",
            ip_address=ip_address,
            details={"reason": "unknown_or_non_local_account"},
        )
        db.commit()
        raise AuthenticationError("Invalid university ID/email or password.")

    if not user.is_active:
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="AUTH_LOGIN_BLOCKED_INACTIVE",
            resource_type="user",
            resource_id=str(user.id),
            status="FAILURE",
            ip_address=ip_address,
        )
        db.commit()
        raise AuthenticationError("Account is deactivated. Please contact an administrator.")

    if not verify_password(payload.password, user.password_hash):
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="AUTH_LOGIN_FAILED",
            resource_type="user",
            resource_id=str(user.id),
            status="FAILURE",
            ip_address=ip_address,
            details={"reason": "invalid_password"},
        )
        db.commit()
        raise AuthenticationError("Invalid university ID/email or password.")

    if payload.expected_role is not None and user.role != payload.expected_role:
        record_audit_event(
            db,
            actor_user_id=user.id,
            action="AUTH_LOGIN_ROLE_MISMATCH",
            resource_type="user",
            resource_id=str(user.id),
            status="FAILURE",
            ip_address=ip_address,
            details={
                "expected_role": payload.expected_role.value,
                "actual_role": user.role.value,
            },
        )
        db.commit()
        raise PermissionDeniedError(
            f"This login portal is restricted to {payload.expected_role.value} accounts."
        )

    user.last_login_at = datetime.now(timezone.utc)
    access_token, expires_at = create_access_token(user_id=user.id, role=user.role)

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="AUTH_LOGIN_SUCCESS",
        resource_type="user",
        resource_id=str(user.id),
        status="SUCCESS",
        ip_address=ip_address,
        details={"auth_mode": settings.AUTH_MODE},
    )
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_at=expires_at,
        auth_mode=settings.AUTH_MODE,
        user=build_user_read(db, user),
    )


def revoke_access_token(
    db: Session,
    *,
    jti: str,
    user_id: uuid.UUID,
    expires_at: datetime,
    ip_address: str | None = None,
) -> None:
    """Revoke a JWT token by persisting its JTI until expiration."""
    existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if not existing:
        db.add(
            RevokedToken(
                jti=jti,
                user_id=user_id,
                expires_at=expires_at,
            )
        )
    record_audit_event(
        db,
        actor_user_id=user_id,
        action="AUTH_LOGOUT",
        resource_type="token",
        resource_id=jti,
        status="SUCCESS",
        ip_address=ip_address,
    )
    db.commit()


def is_token_revoked(db: Session, jti: str) -> bool:
    """Check whether a JWT token has been explicitly revoked."""
    revoked = db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti))
    return revoked is not None
