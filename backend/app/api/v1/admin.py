import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import (
    AdminStaffCreate,
    AdminStaffCreateResponse,
    AdminUserCreate,
    UserActivationUpdate,
    UserRead,
)
from app.schemas.department import (
    DepartmentCreate,
    DepartmentMembershipCreate,
    DepartmentMembershipRead,
    DepartmentRead,
    DepartmentServiceCreate,
    DepartmentServiceRead,
    DepartmentUpdate,
    RoutingRuleCreate,
    RoutingRuleRead,
)
from app.schemas.support_case import AdminReportSummary
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/departments", response_model=list[DepartmentRead])
def list_departments(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[DepartmentRead]:
    depts = admin_service.list_departments(db, include_inactive=True)
    return [DepartmentRead.model_validate(d) for d in depts]


@router.post("/departments", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> DepartmentRead:
    dept = admin_service.create_department(db, actor=admin, payload=payload)
    return DepartmentRead.model_validate(dept)


@router.patch("/departments/{department_id}", response_model=DepartmentRead)
def update_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> DepartmentRead:
    dept = admin_service.update_department(
        db,
        actor=admin,
        department_id=department_id,
        payload=payload,
    )
    return DepartmentRead.model_validate(dept)


@router.post(
    "/departments/{department_id}/services",
    response_model=DepartmentServiceRead,
    status_code=status.HTTP_201_CREATED,
)
def add_department_service(
    department_id: uuid.UUID,
    payload: DepartmentServiceCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> DepartmentServiceRead:
    svc = admin_service.add_department_service(
        db,
        actor=admin,
        department_id=department_id,
        payload=payload,
    )
    return DepartmentServiceRead.model_validate(svc)


@router.post(
    "/departments/{department_id}/memberships",
    response_model=DepartmentMembershipRead,
    status_code=status.HTTP_201_CREATED,
)
def add_department_membership(
    department_id: uuid.UUID,
    payload: DepartmentMembershipCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> DepartmentMembershipRead:
    membership = admin_service.add_department_membership(
        db,
        actor=admin,
        department_id=department_id,
        payload=payload,
    )
    return DepartmentMembershipRead.model_validate(membership)


@router.get("/routing-rules", response_model=list[RoutingRuleRead])
def list_routing_rules(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[RoutingRuleRead]:
    rules = admin_service.list_routing_rules(db)
    return [RoutingRuleRead.model_validate(r) for r in rules]


@router.post("/routing-rules", response_model=RoutingRuleRead, status_code=status.HTTP_201_CREATED)
def create_routing_rule(
    payload: RoutingRuleCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> RoutingRuleRead:
    rule = admin_service.create_routing_rule(db, actor=admin, payload=payload)
    return RoutingRuleRead.model_validate(rule)


@router.get("/users", response_model=list[UserRead])
def list_users(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[UserRead]:
    return admin_service.list_users(db)


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserRead:
    return admin_service.create_user(db, actor=admin, payload=payload)


@router.post("/staff", response_model=AdminStaffCreateResponse, status_code=status.HTTP_201_CREATED)
def create_department_staff(
    payload: AdminStaffCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminStaffCreateResponse:
    """Create a Department Staff account and assign them to an active department."""
    return admin_service.create_department_staff(db, actor=admin, payload=payload)


@router.patch("/users/{user_id}/activation", response_model=UserRead)
def update_user_activation(
    user_id: uuid.UUID,
    payload: UserActivationUpdate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserRead:
    return admin_service.update_user_activation(
        db,
        actor=admin,
        target_user_id=user_id,
        is_active=payload.is_active,
    )


@router.get("/reports/summary", response_model=AdminReportSummary)
def get_admin_reports(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminReportSummary:
    return admin_service.get_admin_report_summary(db)
