from datetime import datetime, timezone
import secrets
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.core.security import hash_password
from app.models.department import (
    Department,
    DepartmentMembership,
    DepartmentService,
    RoutingRule,
)
from app.models.enums import CaseStatus, UserRole
from app.models.support_case import CaseDepartmentLink, SupportCase
from app.models.user import User
from app.schemas.auth import (
    AdminStaffCreate,
    AdminStaffCreateResponse,
    AdminUserCreate,
    UserRead,
)
from app.schemas.department import (
    DepartmentCreate,
    DepartmentMembershipCreate,
    DepartmentServiceCreate,
    DepartmentUpdate,
    RoutingRuleCreate,
)
from app.schemas.support_case import AdminReportSummary
from app.services.audit_service import record_audit_event
from app.services.auth_service import build_user_read


def list_departments(db: Session, *, include_inactive: bool = True) -> list[Department]:
    stmt = select(Department).options(joinedload(Department.services))
    if not include_inactive:
        stmt = stmt.where(Department.is_active.is_(True))
    stmt = stmt.order_by(Department.code.asc())
    return list(db.scalars(stmt).unique().all())


def create_department(
    db: Session,
    *,
    actor: User,
    payload: DepartmentCreate,
) -> Department:
    code = payload.code.strip().upper()
    existing = db.scalar(select(Department).where(Department.code == code))
    if existing:
        raise ConflictError(f"Department with code '{code}' already exists.")

    dept = Department(
        code=code,
        name=payload.name.strip(),
        description=payload.description.strip(),
        is_active=payload.is_active,
        eligibility_info=payload.eligibility_info.strip(),
        estimated_waiting_time=payload.estimated_waiting_time.strip(),
        contact_email=payload.contact_email,
    )
    db.add(dept)
    db.flush()

    for svc in payload.services:
        db.add(
            DepartmentService(
                department_id=dept.id,
                name=svc.name.strip(),
                description=svc.description.strip(),
                eligibility_info=svc.eligibility_info,
                estimated_waiting_time=svc.estimated_waiting_time,
                is_active=svc.is_active,
            )
        )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_DEPARTMENT_CREATED",
        resource_type="department",
        resource_id=code,
    )
    db.commit()
    return db.scalar(
        select(Department)
        .options(joinedload(Department.services))
        .where(Department.id == dept.id)
    )  # type: ignore[return-value]


def update_department(
    db: Session,
    *,
    actor: User,
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
) -> Department:
    dept = db.scalar(
        select(Department)
        .options(joinedload(Department.services))
        .where(Department.id == department_id)
    )
    if not dept:
        raise NotFoundError("Department not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(dept, field, value)

    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_DEPARTMENT_UPDATED",
        resource_type="department",
        resource_id=dept.code,
        details={"updated_fields": list(update_data.keys())},
    )
    db.commit()
    db.refresh(dept)
    return dept


def add_department_service(
    db: Session,
    *,
    actor: User,
    department_id: uuid.UUID,
    payload: DepartmentServiceCreate,
) -> DepartmentService:
    dept = db.scalar(select(Department).where(Department.id == department_id))
    if not dept:
        raise NotFoundError("Department not found.")

    existing = db.scalar(
        select(DepartmentService).where(
            DepartmentService.department_id == department_id,
            func.lower(DepartmentService.name) == payload.name.strip().lower(),
        )
    )
    if existing:
        raise ConflictError("A service with this name already exists in this department.")

    svc = DepartmentService(
        department_id=department_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        eligibility_info=payload.eligibility_info,
        estimated_waiting_time=payload.estimated_waiting_time,
        is_active=payload.is_active,
    )
    db.add(svc)
    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_DEPARTMENT_SERVICE_ADDED",
        resource_type="department",
        resource_id=dept.code,
    )
    db.commit()
    db.refresh(svc)
    return svc


def add_department_membership(
    db: Session,
    *,
    actor: User,
    department_id: uuid.UUID,
    payload: DepartmentMembershipCreate,
) -> DepartmentMembership:
    dept = db.scalar(select(Department).where(Department.id == department_id))
    if not dept:
        raise NotFoundError("Department not found.")
    user = db.scalar(select(User).where(User.id == payload.user_id))
    if not user:
        raise NotFoundError("User not found.")

    existing = db.scalar(
        select(DepartmentMembership).where(
            DepartmentMembership.department_id == department_id,
            DepartmentMembership.user_id == payload.user_id,
        )
    )
    if existing:
        existing.is_active = payload.is_active
        existing.is_lead = payload.is_lead
        existing.title = payload.title
        membership = existing
    else:
        membership = DepartmentMembership(
            department_id=department_id,
            user_id=payload.user_id,
            title=payload.title,
            is_lead=payload.is_lead,
            is_active=payload.is_active,
        )
        db.add(membership)

    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_DEPARTMENT_MEMBERSHIP_UPDATED",
        resource_type="department",
        resource_id=dept.code,
        details={"member_user_id": str(payload.user_id)},
    )
    db.commit()
    db.refresh(membership)
    return membership


def list_routing_rules(db: Session) -> list[RoutingRule]:
    return list(
        db.scalars(
            select(RoutingRule).order_by(RoutingRule.priority.asc(), RoutingRule.created_at.asc())
        ).all()
    )


def create_routing_rule(
    db: Session,
    *,
    actor: User,
    payload: RoutingRuleCreate,
) -> RoutingRule:
    dept = db.scalar(
        select(Department).where(Department.code == payload.target_department_code.strip().upper())
    )
    if not dept:
        raise ValidationAppError("Target department code does not exist.")

    rule = RoutingRule(
        name=payload.name.strip(),
        concern_category=payload.concern_category,
        min_urgency=payload.min_urgency,
        target_department_id=dept.id,
        secondary_department_codes=[c.strip().upper() for c in payload.secondary_department_codes],
        priority=payload.priority,
        force_human_review=payload.force_human_review,
        escalate_to_urgency=payload.escalate_to_urgency,
        keywords=[kw.strip().lower() for kw in payload.keywords if kw.strip()],
        is_active=payload.is_active,
    )
    db.add(rule)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_ROUTING_RULE_CREATED",
        resource_type="routing_rule",
        resource_id=str(rule.id),
    )
    db.commit()
    db.refresh(rule)
    return rule


def list_users(db: Session) -> list[UserRead]:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [build_user_read(db, u) for u in users]


def create_user(db: Session, *, actor: User, payload: AdminUserCreate) -> UserRead:
    existing_email = db.scalar(
        select(User).where(func.lower(User.email) == payload.email.strip().lower())
    )
    if existing_email:
        raise ConflictError("A user with this email already exists.")

    existing_uid = db.scalar(
        select(User).where(func.lower(User.university_id) == payload.university_id.strip().lower())
    )
    if existing_uid:
        raise ConflictError("A user with this university ID already exists.")

    user = User(
        university_id=payload.university_id.strip(),
        email=payload.email.strip().lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=payload.is_active,
        auth_provider="local",
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_USER_CREATED",
        resource_type="user",
        resource_id=str(user.id),
        details={"role": user.role.value},
    )
    db.commit()
    db.refresh(user)
    return build_user_read(db, user)


def _generate_temporary_password() -> str:
    """Generate a strong random temporary password meeting Argon2/complexity standards."""
    return f"Tmp!{secrets.token_urlsafe(12)}9a"


def create_department_staff(
    db: Session,
    *,
    actor: User,
    payload: AdminStaffCreate,
) -> AdminStaffCreateResponse:
    """
    Create a DEPARTMENT_STAFF account and assign their DepartmentMembership atomically.
    If no password is supplied, generates a cryptographically random temporary password
    returned once in the response; only the Argon2 hash is stored.
    """
    login_id = payload.login_id.strip()
    email = payload.email.strip().lower()
    dept_code = payload.department_code.strip().upper()

    dept = db.scalar(
        select(Department).where(
            Department.code == dept_code,
            Department.is_active.is_(True),
        )
    )
    if not dept:
        raise ValidationAppError(f"Active department '{dept_code}' does not exist.")

    existing_email = db.scalar(
        select(User.id).where(func.lower(User.email) == email)
    )
    if existing_email:
        raise ConflictError("A user with this email already exists.")

    existing_uid = db.scalar(
        select(User.id).where(func.lower(User.university_id) == login_id.lower())
    )
    if existing_uid:
        raise ConflictError("A user with this login ID already exists.")

    generated_temp: str | None = None
    raw_password = payload.password
    if not raw_password:
        generated_temp = _generate_temporary_password()
        raw_password = generated_temp

    try:
        staff_user = User(
            university_id=login_id,
            email=email,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(raw_password),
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
                title=payload.title.strip() if payload.title else None,
                is_lead=payload.is_lead,
                is_active=True,
            )
        )

        record_audit_event(
            db,
            actor_user_id=actor.id,
            action="ADMIN_STAFF_CREATED",
            resource_type="user",
            resource_id=str(staff_user.id),
            details={"department_code": dept.code},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(staff_user)
    return AdminStaffCreateResponse(
        user=build_user_read(db, staff_user),
        generated_temporary_password=generated_temp,
    )


def update_user_activation(
    db: Session,
    *,
    actor: User,
    target_user_id: uuid.UUID,
    is_active: bool,
) -> UserRead:
    user = db.scalar(select(User).where(User.id == target_user_id))
    if not user:
        raise NotFoundError("User not found.")
    if target_user_id == actor.id and not is_active:
        raise ValidationAppError("You cannot deactivate your own active administrator account.")
    user.is_active = is_active

    record_audit_event(
        db,
        actor_user_id=actor.id,
        action="ADMIN_USER_ACTIVATION_UPDATED",
        resource_type="user",
        resource_id=str(user.id),
        details={"is_active": is_active},
    )
    db.commit()
    db.refresh(user)
    return build_user_read(db, user)


def get_admin_report_summary(db: Session) -> AdminReportSummary:
    cases = db.scalars(
        select(SupportCase).options(
            joinedload(SupportCase.primary_department),
            joinedload(SupportCase.department_links),
        )
    ).unique().all()

    by_status: dict[str, int] = {}
    by_urgency: dict[str, int] = {}
    by_dept: dict[str, int] = {}
    overdue = 0
    multi_dept = 0
    now = datetime.now(timezone.utc)

    for case in cases:
        by_status[case.status.value] = by_status.get(case.status.value, 0) + 1
        by_urgency[case.urgency.value] = by_urgency.get(case.urgency.value, 0) + 1
        dept_code = case.primary_department.code if case.primary_department else "UNKNOWN"
        by_dept[dept_code] = by_dept.get(dept_code, 0) + 1

        if case.status not in (CaseStatus.RESOLVED, CaseStatus.CLOSED) and case.due_at:
            due = case.due_at if case.due_at.tzinfo else case.due_at.replace(tzinfo=timezone.utc)
            if now > due:
                overdue += 1
        if len(case.department_links) > 1:
            multi_dept += 1

    return AdminReportSummary(
        total_cases=len(cases),
        cases_by_status=by_status,
        cases_by_urgency=by_urgency,
        cases_by_primary_department=by_dept,
        overdue_cases=overdue,
        multi_department_cases=multi_dept,
    )
