from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.case_activity import CaseActivity
from app.models.department import DepartmentMembership
from app.models.enums import (
    ActivityUpdateType,
    ActivityVisibility,
    AssignmentStatus,
    CaseStatus,
    NotificationType,
    UserRole,
)
from app.models.support_case import CaseAssignment, CaseParticipant
from app.models.user import User
from app.schemas.support_case import CaseAssignRequest, SupportCaseStaffDetail
from app.services.audit_service import record_audit_event
from app.services.case_service import (
    _authorize_staff_or_admin,
    _load_case_full,
    _to_staff_detail,
)
from app.services.notification_service import create_notification


def assign_case_to_staff(
    db: Session,
    *,
    actor: User,
    case_reference: str,
    payload: CaseAssignRequest,
    ip_address: str | None = None,
) -> SupportCaseStaffDetail:
    """
    Assign a support case (or department task) to an authorized staff member
    atomically within a single database transaction.
    """
    case = _load_case_full(db, case_reference)
    actor_dept_ids = _authorize_staff_or_admin(db, actor, case)

    target_staff = db.scalar(select(User).where(User.id == payload.staff_user_id))
    if not target_staff or not target_staff.is_active:
        raise NotFoundError("Target staff user not found or inactive.")
    if target_staff.role != UserRole.DEPARTMENT_STAFF:
        raise ValidationAppError("Cases can only be assigned to department staff members.")

    linked_dept_ids = {link.department_id for link in case.department_links}
    staff_memberships = list(
        db.scalars(
            select(DepartmentMembership).where(
                DepartmentMembership.user_id == target_staff.id,
                DepartmentMembership.is_active.is_(True),
            )
        ).all()
    )
    staff_dept_ids = {m.department_id for m in staff_memberships}

    if payload.department_id:
        target_dept_id = payload.department_id
        if target_dept_id not in linked_dept_ids:
            raise ValidationAppError(
                "Target department is not linked to this case. Add it as a participant first."
            )
        if target_dept_id not in staff_dept_ids:
            raise ValidationAppError(
                "Target staff member does not belong to the specified department."
            )
    else:
        matching = sorted(staff_dept_ids & linked_dept_ids)
        if matching:
            target_dept_id = (
                case.primary_department_id
                if case.primary_department_id in matching
                else matching[0]
            )
        else:
            raise ValidationAppError(
                "Target staff member does not belong to any department linked to this case."
            )

    now = datetime.now(timezone.utc)

    try:
        # Mark prior active assignments in this department as reassigned
        existing_assignments = db.scalars(
            select(CaseAssignment).where(
                CaseAssignment.case_id == case.id,
                CaseAssignment.department_id == target_dept_id,
                CaseAssignment.status == AssignmentStatus.ACTIVE,
            )
        ).all()
        for existing in existing_assignments:
            existing.status = AssignmentStatus.REASSIGNED
            existing.completed_at = now

        assignment = CaseAssignment(
            case_id=case.id,
            department_id=target_dept_id,
            assigned_to_user_id=target_staff.id,
            assigned_by_user_id=actor.id,
            task_description=payload.task_description.strip() if payload.task_description else None,
            status=AssignmentStatus.ACTIVE,
            assigned_at=now,
        )
        db.add(assignment)

        # Ensure assigned staff is an active CaseParticipant
        participant = db.scalar(
            select(CaseParticipant).where(
                CaseParticipant.case_id == case.id,
                CaseParticipant.user_id == target_staff.id,
            )
        )
        if participant:
            participant.is_active = True
            participant.department_id = target_dept_id
        else:
            db.add(
                CaseParticipant(
                    case_id=case.id,
                    user_id=target_staff.id,
                    department_id=target_dept_id,
                    role_in_case="ASSIGNED_OWNER"
                    if target_dept_id == case.primary_department_id
                    else "DEPARTMENT_ASSIGNEE",
                    added_by_user_id=actor.id,
                    can_view_full_concern=True,
                    is_active=True,
                )
            )

        if target_dept_id == case.primary_department_id or case.assigned_staff_id is None:
            case.assigned_staff_id = target_staff.id

        previous_status = case.status
        new_status = previous_status
        if previous_status in (
            CaseStatus.NEW,
            CaseStatus.TRIAGED,
            CaseStatus.AWAITING_REVIEW,
        ):
            case.status = CaseStatus.ASSIGNED
            new_status = CaseStatus.ASSIGNED

        db.add(
            CaseActivity(
                case_id=case.id,
                department_id=target_dept_id,
                staff_user_id=actor.id,
                update_type=ActivityUpdateType.ASSIGNMENT,
                content=f"Case assigned to {target_staff.full_name}.",
                visibility=ActivityVisibility.SHARED_DEPARTMENTS,
                previous_status=previous_status if new_status != previous_status else None,
                new_status=new_status if new_status != previous_status else None,
            )
        )

        create_notification(
            db,
            recipient_user_id=target_staff.id,
            case_id=case.id,
            notification_type=NotificationType.CASE_ASSIGNED,
            title=f"Case assigned: {case.case_reference}",
            message=f"You have been assigned to support case {case.case_reference}.",
        )

        record_audit_event(
            db,
            actor_user_id=actor.id,
            action="SUPPORT_CASE_ASSIGNED",
            resource_type="support_case",
            resource_id=case.case_reference,
            ip_address=ip_address,
            details={
                "assigned_to_user_id": str(target_staff.id),
                "department_id": str(target_dept_id),
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    reloaded = _load_case_full(db, case.case_reference)
    return _to_staff_detail(reloaded, db=db, user=actor, user_dept_ids=actor_dept_ids)
